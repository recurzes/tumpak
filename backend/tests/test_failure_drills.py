"""Stage 11 failure drills: break things on purpose and check nothing is lost, doubled or approved.

Results are written up in docs/failure-drills.md.
"""

import asyncio
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta

import httpx2
import pytest
from arq import Retry
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import auth
from app.extraction import FakeExtractor
from app.ingest import ingest_pdf
from app.main import app
from app.models import AuditLog, Decision, Invoice, InvoiceLine, MatchResult, SourceDocument
from app.storage import DiskStorage
from app.sweeper import sweep
from app.worker import MAX_TRIES, extract_invoice
from tests.factories import auth_header, demo_tenant, make_invoice, make_pdf, make_user, make_vendor
from tests.test_extraction_job import VENDOR_NAME
from tests.test_ingest import FakeQueue
from tests.test_llm_extractor import make_openrouter


@pytest.fixture
def storage(tmp_path) -> DiskStorage:
    return DiskStorage(tmp_path)


@pytest.fixture
def tenant_id(engine) -> int:
    """The demo tenant, which knows the vendor FakeExtractor reads."""
    with Session(engine) as session, session.begin():
        tenant = demo_tenant(session)
        make_vendor(session, tenant, VENDOR_NAME)
        return tenant.id


@pytest.fixture
def queue(engine, storage, monkeypatch) -> FakeQueue:
    queue = FakeQueue()
    # raising=False: monkeypatch's undo deletes State attributes, so a later test finds none.
    monkeypatch.setattr(app.state, "engine", engine, raising=False)
    monkeypatch.setattr(app.state, "storage", storage, raising=False)
    monkeypatch.setattr(app.state, "queue", queue, raising=False)
    return queue


def _ctx(engine, storage, extractor, job_try: int = 1) -> dict:
    return {"engine": engine, "storage": storage, "extractor": extractor, "job_try": job_try}


def _count(engine, query) -> int:
    with Session(engine) as session:
        return session.scalar(query)


def _statuses(engine, invoice_id: int) -> list[str]:
    with Session(engine) as session:
        rows = session.scalars(
            select(AuditLog.after["status"].astext)
            .where(AuditLog.invoice_id == invoice_id)
            .order_by(AuditLog.id)
        )
        return list(rows)


# Drill 60: the worker dies mid-extraction.


class WorkerKilled(BaseException):
    """What a job sees of a kill: no `except Exception` runs and nothing more commits."""


class DyingExtractor:
    def extract(self, text: str) -> str:
        raise WorkerKilled


def test_drill_60_killed_worker_invoice_is_requeued_and_completes_once(engine, storage, tenant_id):
    invoice_id = ingest_pdf(engine, storage, tenant_id, make_pdf("Invoice. " * 20), "upload")[0]

    with pytest.raises(WorkerKilled):
        asyncio.run(extract_invoice(_ctx(engine, storage, DyingExtractor()), invoice_id))
    assert _statuses(engine, invoice_id) == ["processing"]

    # Eleven minutes later the sweeper finds it.
    assert sweep(engine, datetime.now(UTC) + timedelta(minutes=11)) == [invoice_id]
    asyncio.run(extract_invoice(_ctx(engine, storage, FakeExtractor()), invoice_id))
    # arq also re-runs the killed job once its worker is gone; that run must change nothing.
    asyncio.run(extract_invoice(_ctx(engine, storage, FakeExtractor(), job_try=2), invoice_id))

    assert _count(engine, select(func.count()).select_from(Invoice)) == 1
    assert _count(engine, select(func.count()).select_from(InvoiceLine)) == 1
    assert _count(engine, select(func.count()).select_from(MatchResult)) == 1
    statuses = _statuses(engine, invoice_id)
    assert statuses[:4] == ["processing", "queued", "processing", "extracted"]
    assert statuses.count("extracted") == 1
    assert statuses[-1] not in ("queued", "processing", "extracted")


# Drill 61: the same email twice, then the same invoice number in a different file.


def test_drill_61_resent_email_and_rescanned_invoice_leave_one_invoice(
    engine, storage, tenant_id, queue
):
    key = auth.create_api_key(engine, tenant_id, "n8n")["key"]
    client = TestClient(app, headers={"X-API-Key": key})

    def email(pdf: bytes):
        files = {"file": ("invoice.pdf", pdf, "application/pdf")}
        return client.post("/ingest/email", files=files, data={"sender": "ap@supplier.example"})

    def run_queued_jobs() -> None:
        for _, invoice_id in queue.jobs:
            asyncio.run(extract_invoice(_ctx(engine, storage, FakeExtractor()), invoice_id))
        queue.jobs.clear()

    attachment = make_pdf("Invoice INV-FAKE-0001, first email. " * 5)
    first = email(attachment)
    again = email(attachment)
    assert (first.status_code, again.status_code) == (202, 200)
    assert again.json() == first.json()
    assert len(queue.jobs) == 1
    run_queued_jobs()

    # A different PDF of the same invoice: new bytes, so only the invoice number can catch it.
    rescan = email(make_pdf("Invoice INV-FAKE-0001, scanned again. " * 5))
    assert rescan.status_code == 202
    run_queued_jobs()

    active = select(func.count()).where(Invoice.status != "duplicate")
    assert _count(engine, active) == 1
    assert _count(engine, select(func.count()).select_from(SourceDocument)) == 2
    with Session(engine) as session:
        duplicate = session.get(Invoice, rescan.json()["invoice_id"])
        assert duplicate.status == "duplicate"
        assert duplicate.duplicate_of_id == first.json()["invoice_id"]
        reasons = session.scalars(
            select(AuditLog.after["reason_code"].astext).where(AuditLog.invoice_id == duplicate.id)
        )
        assert "DUPLICATE" in list(reasons)


# Drill 62: the LLM provider times out on every call.


def test_drill_62_llm_timeouts_end_in_failed_tab_never_approved(engine, storage, tenant_id, queue):
    calls = []

    def always_times_out(request):
        calls.append(request)
        raise httpx2.ReadTimeout("timed out", request=request)

    extractor = make_openrouter(always_times_out)
    invoice_id = ingest_pdf(engine, storage, tenant_id, make_pdf("Invoice. " * 20), "upload")[0]

    for job_try in range(1, MAX_TRIES):
        with pytest.raises(Retry):
            asyncio.run(extract_invoice(_ctx(engine, storage, extractor, job_try), invoice_id))
    asyncio.run(extract_invoice(_ctx(engine, storage, extractor, MAX_TRIES), invoice_id))

    # Each job attempt is one call plus the SDK's one retry.
    assert len(calls) == MAX_TRIES * 2
    statuses = _statuses(engine, invoice_id)
    assert statuses[-1] == "extraction_failed"
    assert "approved" not in statuses
    assert _count(engine, select(func.count()).select_from(Decision)) == 0
    assert _count(engine, select(func.count()).select_from(MatchResult)) == 0

    with Session(engine) as session, session.begin():
        reviewer = auth_header(make_user(session, demo_tenant(session)))
    client = TestClient(app, headers=reviewer)
    failed_tab = client.get("/invoices", params={"status": "extraction_failed"}).json()
    assert [item["id"] for item in failed_tab["items"]] == [invoice_id]
    assert client.get("/invoices/counts").json() == {"extraction_failed": 1}


# Drill 63: two reviewers approve the same invoice at the same moment, many times over.

ROUNDS = 25


def _approve(client: TestClient, invoice_id: int, start: threading.Barrier) -> int:
    # Both threads wait here, so the two requests leave together rather than in turn.
    start.wait()
    return client.post(f"/invoices/{invoice_id}/approve", json={"version": 1}).status_code


def test_drill_63_concurrent_approvals_give_one_decision_every_time(engine, queue):
    with Session(engine) as session, session.begin():
        tenant = demo_tenant(session)
        clients = [
            TestClient(app, headers=auth_header(make_user(session, tenant, email=email)))
            for email in ("ana@example.com", "ben@example.com")
        ]
        invoice_ids = [
            make_invoice(session, tenant, f"hash-{n}", status="exception").id for n in range(ROUNDS)
        ]

    for invoice_id in invoice_ids:
        start = threading.Barrier(2)
        with ThreadPoolExecutor(2) as pool:
            codes = sorted(pool.map(_approve, clients, [invoice_id] * 2, [start] * 2))

        assert codes == [200, 409], f"invoice {invoice_id}"
        assert _count(engine, select(func.count()).where(Decision.invoice_id == invoice_id)) == 1
        assert _statuses(engine, invoice_id).count("approved") == 1
