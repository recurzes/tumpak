from datetime import datetime, timedelta

from sqlalchemy import Engine, func, select
from sqlalchemy.orm import Session

from app.domain import InvoiceStatus, ReasonCode
from app.models import AuditLog, Invoice
from app.status import transition

STUCK_AFTER = timedelta(minutes=10)
WAITING_TOO_LONG = timedelta(days=5)
# An invoice that keeps killing the worker stops here, instead of costing an LLM call forever.
MAX_REQUEUES = 3
STUCK = "stuck_in_processing"


def _requeue_count(session: Session, invoice_id: int) -> int:
    return session.scalar(
        select(func.count()).where(
            AuditLog.invoice_id == invoice_id, AuditLog.after["reason"].astext == STUCK
        )
    )


def sweep(engine: Engine, now: datetime) -> list[int]:
    """Re-queues stuck invoices and flags long waits. Returns the ids to enqueue.

    `now` is passed in so tests can fake the clock.
    """
    with Session(engine) as session, session.begin():
        # skip_locked leaves alone any invoice a job is saving at this moment.
        stuck = session.scalars(
            select(Invoice)
            .where(
                Invoice.status == InvoiceStatus.PROCESSING,
                Invoice.status_changed_at < now - STUCK_AFTER,
            )
            .with_for_update(skip_locked=True)
        ).all()
        requeued = []
        for invoice in stuck:
            if _requeue_count(session, invoice.id) >= MAX_REQUEUES:
                transition(invoice, InvoiceStatus.EXTRACTION_FAILED, error=STUCK)
            else:
                transition(invoice, InvoiceStatus.QUEUED, reason=STUCK)
                requeued.append(invoice.id)

        waiting = session.scalars(
            select(Invoice)
            .where(
                Invoice.status == InvoiceStatus.AWAITING_RECEIPT,
                Invoice.status_changed_at < now - WAITING_TOO_LONG,
            )
            .with_for_update(skip_locked=True)
        ).all()
        for invoice in waiting:
            # Into the reviewer queue, where a person can chase the warehouse.
            transition(
                invoice,
                InvoiceStatus.EXCEPTION,
                reason_code=ReasonCode.NO_RECEIPT,
                waiting_since=invoice.status_changed_at,
            )
    return requeued
