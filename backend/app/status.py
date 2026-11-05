from typing import Any

from sqlalchemy import func
from sqlalchemy.orm import object_session

from app.audit import write_audit
from app.domain import InvoiceStatus as S
from app.models import Invoice

# The only legal status changes. A status missing on the left is a dead end.
# extraction_failed is a dead end until something lets a person retry it.
ALLOWED_TRANSITIONS: dict[S, set[S]] = {
    S.QUEUED: {S.PROCESSING},
    S.PROCESSING: {S.EXTRACTED, S.EXTRACTION_FAILED, S.QUEUED},
    S.EXTRACTED: {S.DUPLICATE, S.APPROVED, S.EXCEPTION, S.AWAITING_RECEIPT},
    S.AWAITING_RECEIPT: {S.APPROVED, S.EXCEPTION},
    S.EXCEPTION: {S.APPROVED, S.REJECTED},
}


class IllegalTransition(Exception):
    pass


def transition(invoice: Invoice, to: S, actor: str = "system", **detail: Any) -> None:
    """Changes the status and adds an audit row to the invoice's transaction.

    `detail` goes into the audit row, such as a reason code. Never commits.
    """
    if to not in ALLOWED_TRANSITIONS.get(invoice.status, set()):
        raise IllegalTransition(f"{invoice.status} -> {to}")
    before = invoice.status
    invoice.status = to
    invoice.status_changed_at = func.now()
    write_audit(
        object_session(invoice),
        actor,
        "status_changed",
        invoice,
        {"status": before},
        {"status": to, **detail},
    )
