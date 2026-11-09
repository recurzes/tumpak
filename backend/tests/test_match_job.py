import asyncio
from decimal import Decimal

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import match_job
from app.domain import ReasonCode
from app.extraction import FakeExtractor
from app.ingest import ingest_pdf
from app.match_job import run_match
from app.models import AuditLog, Decision, Invoice, MatchResult, Vendor
from app.storage import DiskStorage
from app.worker import extract_invoice
from scripts.fake_data import generate_clean_dataset, plant_errors
from scripts.seed import seed
from tests.factories import make_pdf
from tests.test_extraction_job import VENDOR_NAME, _make_tenant

PLANTED = plant_errors(generate_clean_dataset())
PLANTED_NUMBERS = {label.invoice_number for label in PLANTED.planted_labels}


@pytest.fixture
def invoice_ids(engine) -> dict[str, int]:
    """Seeds the planted batch of 50, all `extracted`, and returns ids by invoice number."""
    with Session(engine) as session, session.begin():
        seed(session, PLANTED)
        return dict(session.execute(select(Invoice.invoice_number, Invoice.id)).all())


def _results(engine, invoice_id: int) -> list[MatchResult]:
    with Session(engine) as session:
        return session.scalars(
            select(MatchResult).where(MatchResult.invoice_id == invoice_id).order_by(MatchResult.id)
        ).all()


def test_seeded_batch_ends_with_the_planted_outcomes(engine, invoice_ids):
    labels = {label.invoice_number: label.reason_code for label in PLANTED.planted_labels}

    statuses = {number: run_match(engine, invoice_id) for number, invoice_id in invoice_ids.items()}

    for number, invoice_id in invoice_ids.items():
        expected = [labels[number]] if number in labels else []
        assert _results(engine, invoice_id)[-1].reason_codes == expected, number
    assert {number for number, status in statuses.items() if status == "approved"} == (
        invoice_ids.keys() - labels.keys()
    )
    assert {number for number, status in statuses.items() if status == "awaiting_receipt"} == {
        number for number, code in labels.items() if code == ReasonCode.NO_RECEIPT
    }


def test_clean_invoice_gets_result_system_approval_and_audit_rows(engine, invoice_ids):
    clean = next(n for n in invoice_ids if n not in PLANTED_NUMBERS)
    invoice_id = invoice_ids[clean]

    assert run_match(engine, invoice_id) == "approved"

    with Session(engine) as session:
        decision = session.scalars(select(Decision).where(Decision.invoice_id == invoice_id)).one()
        assert decision.action == "approve"
        assert decision.decided_by_user_id is None
        actions = session.scalars(
            select(AuditLog.action).where(AuditLog.invoice_id == invoice_id).order_by(AuditLog.id)
        ).all()
    assert actions == ["matched", "status_changed", "decided"]
    assert _results(engine, invoice_id)[0].rules == {"price": "0.02", "total": "0.01"}


def test_exception_stores_line_expected_and_actual(engine, invoice_ids):
    short = next(x for x in PLANTED.planted_labels if x.problem == "short delivery")

    assert run_match(engine, invoice_ids[short.invoice_number]) == "exception"

    [detail] = _results(engine, invoice_ids[short.invoice_number])[0].details
    assert detail["reason_code"] == "QTY_OVER_RECEIVED"
    assert detail["sku"].startswith("SKU-")
    assert Decimal(detail["actual"]) - Decimal(detail["expected"]) == 1


def test_running_twice_adds_nothing_the_second_time(engine, invoice_ids):
    invoice_id = next(iter(invoice_ids.values()))

    first = run_match(engine, invoice_id)
    second = run_match(engine, invoice_id)

    assert first == second
    assert len(_results(engine, invoice_id)) == 1


def test_a_failure_part_way_leaves_nothing_behind(engine, invoice_ids, monkeypatch):
    clean = next(n for n in invoice_ids if n not in PLANTED_NUMBERS)
    real_write_audit = match_job.write_audit

    def fail_on_decision(session, actor, action, *args):
        if action == "decided":
            raise RuntimeError("database went away")
        return real_write_audit(session, actor, action, *args)

    monkeypatch.setattr(match_job, "write_audit", fail_on_decision)

    with pytest.raises(RuntimeError):
        run_match(engine, invoice_ids[clean])

    with Session(engine) as session:
        assert session.get(Invoice, invoice_ids[clean]).status == "extracted"
        assert session.scalar(select(func.count()).select_from(MatchResult)) == 0
        assert session.scalar(select(func.count()).select_from(AuditLog)) == 0


def test_worker_matches_right_after_extraction(engine, tmp_path):
    tenant_id = _make_tenant(engine, Vendor(name=VENDOR_NAME))
    storage = DiskStorage(tmp_path)
    pdf = make_pdf("Invoice from a vendor. " * 6)
    invoice_id = ingest_pdf(engine, storage, tenant_id, pdf, "upload")[0]
    ctx = {"engine": engine, "storage": storage, "extractor": FakeExtractor(), "job_try": 1}

    asyncio.run(extract_invoice(ctx, invoice_id))

    # The fake draft's PO isn't stored, so matching ran and found no PO.
    with Session(engine) as session:
        assert session.get(Invoice, invoice_id).status == "exception"
    assert _results(engine, invoice_id)[-1].reason_codes == ["PO_NOT_FOUND"]
