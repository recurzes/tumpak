from datetime import UTC, datetime, timedelta
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.audit import write_audit
from app.domain import ReasonCode
from app.ingest import DEMO_TENANT_NAME
from app.match_job import run_match
from app.models import Decision, Invoice, LlmCall, SourceDocument
from scripts.fake_data import generate_clean_dataset, plant_errors
from scripts.metrics_report import format_table, read_before, read_metrics
from scripts.seed import seed
from tests.factories import make_invoice, make_tenant, make_user

RECEIVED = datetime(2026, 11, 2, 0, 0, tzinfo=UTC)


def _invoice(session, tenant, name: str, status: str) -> Invoice:
    invoice = make_invoice(session, tenant, name, status=status)
    session.get(SourceDocument, invoice.source_document_id).received_at = RECEIVED
    return invoice


def _decide(session, invoice, action: str, hours: int, user=None) -> None:
    session.add(
        Decision(
            tenant_id=invoice.tenant_id,
            invoice_id=invoice.id,
            decided_by_user_id=user and user.id,
            action=action,
            created_at=RECEIVED + timedelta(hours=hours),
        )
    )


def _went_to_exception(session, invoice) -> None:
    write_audit(
        session,
        "system",
        "status_changed",
        invoice,
        {"status": "extracted"},
        {"status": "exception"},
    )


def _spend(session, invoice, cost: str) -> None:
    session.add(
        LlmCall(
            tenant_id=invoice.tenant_id,
            invoice_id=invoice.id,
            model="test",
            input_tokens=0,
            output_tokens=0,
            cost_usd=Decimal(cost),
        )
    )


def test_view_matches_hand_calculated_numbers(engine):
    with Session(engine) as session, session.begin():
        acme = make_tenant(session, "Acme")
        clerk = make_user(session, acme)
        # 5 approved by the system, each 1 hour after the invoice arrived.
        for number in range(5):
            invoice = _invoice(session, acme, f"clean-{number}", "approved")
            _decide(session, invoice, "approve", hours=1)
            _spend(session, invoice, "0.04")
        # 1 exception a person approved after 7 hours, 1 exception a person rejected.
        approved = _invoice(session, acme, "exception-approved", "approved")
        _went_to_exception(session, approved)
        _decide(session, approved, "approve", hours=7, user=clerk)
        _spend(session, approved, "0.04")
        rejected = _invoice(session, acme, "exception-rejected", "rejected")
        _went_to_exception(session, rejected)
        _decide(session, rejected, "reject", hours=2, user=clerk)
        _spend(session, rejected, "0.04")
        # 1 failed after two billed attempts, 1 duplicate: excluded from counts, its spend isn't.
        failed = _invoice(session, acme, "failed", "extraction_failed")
        _spend(session, failed, "0.04")
        _spend(session, failed, "0.04")
        duplicate = _invoice(session, acme, "duplicate", "duplicate")
        _spend(session, duplicate, "0.04")
        # Another tenant's invoice must not leak into Acme's numbers.
        other = _invoice(session, make_tenant(session, "Other"), "other", "approved")
        _decide(session, other, "approve", hours=100)
        _spend(session, other, "9.99")

    with engine.connect() as connection:
        metrics = read_metrics(connection, "Acme")

    # By hand: 8 invoices count (9 less the duplicate).
    assert metrics["invoice_count"] == 8
    # 5 of 8 approved with no person deciding.
    assert metrics["straight_through_count"] == 5
    assert metrics["straight_through_rate"] == Decimal("0.625")
    # 2 of 8 reached the exception queue, whatever happened next.
    assert metrics["exception_count"] == 2
    assert metrics["exception_rate"] == Decimal("0.25")
    # 10 calls at $0.04 = $0.40, over 8 invoices.
    assert metrics["avg_cost_usd"] == Decimal("0.05")
    # Approvals took 1, 1, 1, 1, 1 and 7 hours: 12 / 6.
    assert metrics["avg_hours_to_approval"] == Decimal(2)


def test_report_prints_before_and_after_for_the_seeded_batch(engine):
    planted = plant_errors(generate_clean_dataset())
    with Session(engine) as session, session.begin():
        seed(session, planted)
    with Session(engine) as session:
        invoice_ids = session.scalars(select(Invoice.id)).all()
    for invoice_id in invoice_ids:
        run_match(engine, invoice_id)
    codes = [label.reason_code for label in planted.planted_labels]
    exceptions = sum(code != ReasonCode.NO_RECEIPT for code in codes)

    with engine.connect() as connection:
        metrics = read_metrics(connection, DEMO_TENANT_NAME)
    table = format_table(DEMO_TENANT_NAME, metrics, read_before())

    assert metrics["invoice_count"] == 50
    assert metrics["straight_through_count"] == 50 - len(codes)
    assert metrics["exception_count"] == exceptions
    assert "Before (estimate)" in table
    rows = {line[:32].strip(): line[32:].split() for line in table.splitlines()[3:7]}
    assert rows["Straight-through rate"] == ["0.0%", f"{(50 - len(codes)) / 50:.1%}"]
    assert rows["Exception rate"] == ["unknown", f"{exceptions / 50:.1%}"]
    # Seeded invoices skip extraction, so no LLM call was made.
    assert rows["Cost per invoice (USD)"] == ["$15.5000", "n/a"]
