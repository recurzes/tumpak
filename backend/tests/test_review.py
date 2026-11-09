import csv
import io
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.domain import InvoiceStatus, ReasonCode
from app.main import app
from app.match_job import run_match
from app.models import AuditLog, Decision, Invoice, MatchResult
from app.review import APPROVED_HEADER, AUDIT_HEADER, MANILA, _cell
from app.status import transition
from app.storage import DiskStorage
from scripts.seed import seed
from tests.factories import auth_header, demo_tenant, make_invoice, make_pdf, make_user
from tests.test_match_job import PLANTED


@pytest.fixture
def client(engine, tmp_path, monkeypatch) -> TestClient:
    # raising=False: monkeypatch's undo deletes State attributes, so a later test finds none.
    monkeypatch.setattr(app.state, "engine", engine, raising=False)
    monkeypatch.setattr(app.state, "storage", DiskStorage(tmp_path), raising=False)
    # The seeded tenant, so the reviewer sees what `matched` and `_invoices` create.
    with Session(engine) as session, session.begin():
        headers = auth_header(make_user(session, demo_tenant(session), email="clerk@example.com"))
    return TestClient(app, headers=headers)


@pytest.fixture
def matched(engine) -> dict[str, int]:
    """The planted batch of 50, matched. Returns invoice ids by status, one of each."""
    with Session(engine) as session, session.begin():
        seed(session, PLANTED)
        ids = session.scalars(select(Invoice.id)).all()
    for invoice_id in ids:
        run_match(engine, invoice_id)
    with Session(engine) as session:
        return dict(
            session.execute(
                select(Invoice.status, func.min(Invoice.id)).group_by(Invoice.status)
            ).all()
        )


def _invoices(engine, *statuses: str) -> list[int]:
    with Session(engine) as session, session.begin():
        tenant = demo_tenant(session)
        return [
            make_invoice(session, tenant, f"hash-{n}", status=status).id
            for n, status in enumerate(statuses)
        ]


def test_list_filters_by_status_and_pages_newest_first(engine, client):
    ids = _invoices(engine, "exception", "approved", "exception", "exception", "approved")
    exceptions = sorted((ids[0], ids[2], ids[3]), reverse=True)

    first = client.get("/invoices", params={"status": "exception", "limit": 2}).json()
    second = client.get(
        "/invoices", params={"status": "exception", "limit": 2, "cursor": first["next_cursor"]}
    ).json()

    # All rows share created_at (one transaction), so this also proves the id tiebreaker.
    assert [item["id"] for item in first["items"]] == exceptions[:2]
    assert [item["id"] for item in second["items"]] == exceptions[2:]
    assert second["next_cursor"] is None
    assert {item["status"] for item in first["items"] + second["items"]} == {"exception"}
    assert len(client.get("/invoices").json()["items"]) == 5


def test_list_rejects_a_bad_cursor_and_status(client):
    assert client.get("/invoices", params={"cursor": "nope"}).status_code == 422
    assert client.get("/invoices", params={"status": "lost"}).status_code == 422


def test_reason_codes_come_from_the_latest_match_or_the_audit_trail(engine, client):
    matched_id, unknown_vendor_id = _invoices(engine, "exception", "extracted")
    with Session(engine) as session, session.begin():
        tenant_id = session.get(Invoice, matched_id).tenant_id
        for codes in (["PRICE_OVER_TOLERANCE", "QTY_OVER_RECEIVED"], ["NO_RECEIPT"]):
            session.add(
                MatchResult(
                    tenant_id=tenant_id,
                    invoice_id=matched_id,
                    outcome="exception",
                    reason_codes=codes,
                    rules={},
                )
            )
        transition(
            session.get(Invoice, unknown_vendor_id),
            InvoiceStatus.EXCEPTION,
            reason_code=ReasonCode.VENDOR_UNKNOWN,
        )

    items = {item["id"]: item for item in client.get("/invoices").json()["items"]}

    assert items[matched_id]["reason_codes"] == ["NO_RECEIPT"]
    assert items[unknown_vendor_id]["reason_codes"] == ["VENDOR_UNKNOWN"]


def test_detail_has_everything_the_review_screen_needs(client, matched):
    detail = client.get(f"/invoices/{matched['exception']}").json()

    assert detail["version"] == 1
    assert detail["vendor_name"]
    assert detail["lines"] and detail["lines"][0]["sku"]
    assert detail["purchase_order"]["lines"]
    assert detail["receipts"]
    assert detail["match_result"]["outcome"] == "exception"
    assert detail["reason_codes"] == detail["match_result"]["reason_codes"]
    assert detail["decision"] is None
    # Money stays exact.
    assert isinstance(detail["total"], str)


def test_unknown_invoice_is_404_everywhere(client):
    for path in ("/invoices/999", "/invoices/999/audit", "/invoices/999/document"):
        assert client.get(path).status_code == 404
    assert client.post("/invoices/999/approve", json={"version": 1}).status_code == 404


def test_document_returns_the_stored_pdf(engine, client, tmp_path):
    pdf = make_pdf("Invoice INV-0001 " * 10)
    (tmp_path / "hash-0").write_bytes(pdf)
    [invoice_id] = _invoices(engine, "exception")

    response = client.get(f"/invoices/{invoice_id}/document")

    assert response.headers["content-type"] == "application/pdf"
    assert response.content == pdf


def test_approve_writes_decision_and_audit_and_bumps_version(engine, client, matched):
    invoice_id = matched["exception"]

    response = client.post(
        f"/invoices/{invoice_id}/approve", json={"version": 1, "note": "Supplier confirmed"}
    )

    assert response.status_code == 200
    assert response.json() == {"id": invoice_id, "status": "approved", "version": 2}
    with Session(engine) as session:
        decision = session.scalars(select(Decision).where(Decision.invoice_id == invoice_id)).one()
        assert (decision.action, decision.note) == ("approve", "Supplier confirmed")
        assert decision.decided_by_user_id is not None
        actions = session.scalars(
            select(AuditLog.action)
            .where(AuditLog.invoice_id == invoice_id, AuditLog.actor == "clerk@example.com")
            .order_by(AuditLog.id)
        ).all()
        assert actions == ["status_changed", "decided"]


def test_reject_needs_a_reason_and_stores_it(engine, client, matched):
    invoice_id = matched["exception"]
    path = f"/invoices/{invoice_id}/reject"

    assert client.post(path, json={"version": 1}).status_code == 422
    response = client.post(path, json={"version": 1, "reason": "Wrong price", "note": None})

    assert response.json()["status"] == "rejected"
    with Session(engine) as session:
        assert session.scalar(select(Decision.reason).where(Decision.invoice_id == invoice_id)) == (
            "Wrong price"
        )


def test_stale_version_or_wrong_status_is_409(client, matched):
    exception_id = matched["exception"]
    assert client.post(f"/invoices/{exception_id}/approve", json={"version": 7}).status_code == 409
    for status in ("approved", "awaiting_receipt"):
        response = client.post(f"/invoices/{matched[status]}/approve", json={"version": 1})
        assert response.status_code == 409


def test_two_parallel_approvals_give_one_200_and_one_409(engine, client, matched):
    invoice_id = matched["exception"]

    with ThreadPoolExecutor(2) as pool:
        codes = sorted(
            pool.map(
                lambda _: (
                    client.post(f"/invoices/{invoice_id}/approve", json={"version": 1}).status_code
                ),
                range(2),
            )
        )

    assert codes == [200, 409]
    with Session(engine) as session:
        assert session.scalar(select(func.count()).where(Decision.invoice_id == invoice_id)) == 1


def test_audit_lists_every_event_oldest_first(engine, client, matched):
    invoice_id = matched["exception"]
    client.post(f"/invoices/{invoice_id}/approve", json={"version": 1})

    events = client.get(f"/invoices/{invoice_id}/audit").json()

    with Session(engine) as session:
        count = session.scalar(select(func.count()).where(AuditLog.invoice_id == invoice_id))
    assert len(events) == count
    assert [event["id"] for event in events] == sorted(event["id"] for event in events)
    assert events[0]["action"] == "matched"
    assert events[-1]["action"] == "decided"


def _csv(response) -> list[list[str]]:
    assert response.headers["content-type"].startswith("text/csv")
    return list(csv.reader(io.StringIO(response.content.decode("utf-8-sig"))))


def test_approved_export_has_header_rows_in_range_and_escapes_formulas(engine, client):
    today = datetime.now(MANILA).date()
    ids = _invoices(engine, "approved", "approved", "exception")
    with Session(engine) as session, session.begin():
        session.get(Invoice, ids[0]).invoice_number = '=HYPERLINK("http://x")'

    rows = _csv(client.get("/exports/approved.csv", params={"from": today, "to": today}))
    past = _csv(
        client.get(
            "/exports/approved.csv",
            params={"from": today - timedelta(days=9), "to": today - timedelta(days=1)},
        )
    )

    assert rows[0] == APPROVED_HEADER
    assert len(rows) == 3
    assert rows[1][2] == '\'=HYPERLINK("http://x")'
    assert past == [APPROVED_HEADER]


def test_audit_export_has_header_and_one_row_per_event(engine, client, matched):
    today = datetime.now(MANILA).date()

    rows = _csv(client.get("/exports/audit.csv", params={"from": today, "to": today}))

    with Session(engine) as session:
        count = session.scalar(select(func.count()).select_from(AuditLog))
    assert rows[0] == AUDIT_HEADER
    assert len(rows) == count + 1


def test_export_needs_a_date_range(client):
    assert client.get("/exports/audit.csv").status_code == 422


def test_cell_escapes_only_text_that_starts_like_a_formula():
    cells = [_cell(v) for v in ("+63 2", "-x", "@sum", "ok", None)]
    assert cells == ["'+63 2", "'-x", "'@sum", "ok", ""]
    assert _cell(-5) == "-5"
