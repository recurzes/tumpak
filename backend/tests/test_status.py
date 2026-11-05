import pytest
from sqlalchemy import select

from app.domain import InvoiceStatus as S
from app.models import AuditLog
from app.status import ALLOWED_TRANSITIONS, IllegalTransition, transition
from tests.factories import make_invoice, make_tenant

LEGAL_MOVES = [(start, to) for start, tos in ALLOWED_TRANSITIONS.items() for to in tos]
ILLEGAL_MOVES = [
    (S.QUEUED, S.APPROVED),
    (S.PROCESSING, S.APPROVED),
    (S.EXTRACTION_FAILED, S.QUEUED),
    (S.APPROVED, S.REJECTED),
    (S.REJECTED, S.APPROVED),
    (S.DUPLICATE, S.EXCEPTION),
    (S.EXCEPTION, S.DUPLICATE),
]


def test_moves_needed_by_later_branches_are_legal():
    for move in [(S.PROCESSING, S.QUEUED), (S.EXTRACTED, S.DUPLICATE), (S.EXCEPTION, S.REJECTED)]:
        assert move in LEGAL_MOVES


def test_finished_statuses_are_dead_ends():
    for status in [S.APPROVED, S.REJECTED, S.DUPLICATE, S.EXTRACTION_FAILED]:
        assert status not in ALLOWED_TRANSITIONS


# One database for every move, because each test creates a fresh one.
def test_every_legal_move_changes_status_and_writes_an_audit_row(session):
    tenant = make_tenant(session)
    for number, (start, to) in enumerate(LEGAL_MOVES):
        invoice = make_invoice(session, tenant, f"hash-{number}", status=start)

        transition(invoice, to, reason_code="TEST")
        session.flush()

        assert invoice.status == to
        row = session.scalars(select(AuditLog).where(AuditLog.invoice_id == invoice.id)).one()
        assert (row.actor, row.action) == ("system", "status_changed")
        assert row.before == {"status": start}
        assert row.after == {"status": to, "reason_code": "TEST"}


def test_illegal_moves_raise_and_write_nothing(session):
    tenant = make_tenant(session)
    for number, (start, to) in enumerate(ILLEGAL_MOVES):
        invoice = make_invoice(session, tenant, f"hash-{number}", status=start)

        with pytest.raises(IllegalTransition):
            transition(invoice, to)

        assert invoice.status == start
    session.flush()
    assert session.scalars(select(AuditLog)).all() == []
