import asyncio
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import AuditLog, Invoice, Tenant
from app.sweeper import MAX_REQUEUES, sweep
from app.worker import sweep_invoices
from tests.factories import make_invoice, make_tenant
from tests.test_ingest import FakeQueue

# The fake clock: the sweeper only ever sees this time.
NOW = datetime(2026, 11, 5, 12, 0, tzinfo=UTC)


def _invoice(engine, status: str, changed: timedelta, file_hash: str = "a") -> int:
    with Session(engine) as session:
        tenant = session.scalars(select(Tenant)).first() or make_tenant(session)
        invoice = make_invoice(
            session, tenant, file_hash, status=status, status_changed_at=NOW - changed
        )
        session.commit()
        return invoice.id


def _status(engine, invoice_id: int) -> str:
    with Session(engine) as session:
        return session.get(Invoice, invoice_id).status


def test_invoice_stuck_in_processing_is_requeued(engine):
    stuck = _invoice(engine, "processing", timedelta(minutes=11), "stuck")
    busy = _invoice(engine, "processing", timedelta(minutes=9), "busy")

    assert sweep(engine, NOW) == [stuck]

    assert _status(engine, stuck) == "queued"
    assert _status(engine, busy) == "processing"


def test_invoice_that_keeps_getting_stuck_ends_failed(engine):
    invoice_id = _invoice(engine, "processing", timedelta(minutes=11))

    for _ in range(MAX_REQUEUES):
        assert sweep(engine, NOW) == [invoice_id]
        with Session(engine) as session, session.begin():
            invoice = session.get(Invoice, invoice_id)
            invoice.status, invoice.status_changed_at = "processing", NOW - timedelta(hours=1)

    assert sweep(engine, NOW) == []
    assert _status(engine, invoice_id) == "extraction_failed"


def test_invoice_waiting_over_5_days_moves_to_exception(engine):
    late = _invoice(engine, "awaiting_receipt", timedelta(days=5, minutes=1), "late")
    recent = _invoice(engine, "awaiting_receipt", timedelta(days=4), "recent")

    sweep(engine, NOW)

    assert _status(engine, late) == "exception"
    assert _status(engine, recent) == "awaiting_receipt"
    with Session(engine) as session:
        audit = session.scalars(select(AuditLog).where(AuditLog.invoice_id == late)).one()
    assert audit.after["reason_code"] == "NO_RECEIPT"


def test_worker_enqueues_what_the_sweep_requeued(engine):
    stuck = _invoice(engine, "processing", timedelta(days=1))
    queue = FakeQueue()

    asyncio.run(sweep_invoices({"engine": engine, "redis": queue}))

    assert queue.jobs == [("extract_invoice", stuck)]
