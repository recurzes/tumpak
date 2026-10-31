from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.audit import write_audit
from app.models import AuditLog, MatchResult
from tests.factories import make_invoice, make_tenant, make_vendor


def _audit_count(session_or_connection) -> int:
    return session_or_connection.scalar(select(func.count()).select_from(AuditLog))


def test_row_is_written_with_the_invoice_id_for_an_invoice(session):
    tenant = make_tenant(session)
    invoice = make_invoice(session, tenant, "a")

    write_audit(
        session,
        "system",
        "status_changed",
        invoice,
        {"status": "queued"},
        {"status": "processing"},
    )
    session.flush()
    session.expire_all()

    row = session.scalars(select(AuditLog)).one()
    assert row.tenant_id == tenant.id
    assert row.invoice_id == invoice.id
    assert row.actor == "system"
    assert row.action == "status_changed"
    assert row.entity_type == "invoices"
    assert row.entity_id == invoice.id
    assert row.before == {"status": "queued"}
    assert row.after == {"status": "processing"}


def test_invoice_id_comes_from_a_related_entity(session):
    tenant = make_tenant(session)
    invoice = make_invoice(session, tenant, "a")
    result = MatchResult(tenant_id=tenant.id, invoice_id=invoice.id, outcome="clean", rules={})
    session.add(result)

    row = write_audit(session, "system", "matched", result, None, {"outcome": "clean"})

    assert row.invoice_id == invoice.id
    assert row.entity_type == "match_results"
    assert row.entity_id == result.id


def test_entity_without_an_invoice_leaves_invoice_id_empty(session):
    tenant = make_tenant(session)
    vendor = make_vendor(session, tenant)

    row = write_audit(session, "admin@example.com", "created", vendor, None, {"name": vendor.name})

    assert row.invoice_id is None


def test_missing_before_state_is_stored_as_sql_null(session):
    tenant = make_tenant(session)
    vendor = make_vendor(session, tenant)
    write_audit(session, "system", "created", vendor, None, {"name": vendor.name})
    session.flush()

    assert session.scalar(select(func.count()).where(AuditLog.before.is_(None))) == 1


def test_money_is_stored_as_an_exact_string(session):
    tenant = make_tenant(session)
    invoice = make_invoice(session, tenant, "a")

    row = write_audit(
        session,
        "system",
        "extracted",
        invoice,
        None,
        {"total": Decimal("12535.64")},
    )
    session.flush()
    session.expire_all()

    assert row.after == {"total": "12535.64"}


def test_row_is_rolled_back_with_the_transaction_and_never_commits_alone(engine):
    with Session(engine) as session:
        tenant = make_tenant(session)
        invoice = make_invoice(session, tenant, "a")

        write_audit(session, "system", "created", invoice, None, {"status": "queued"})
        session.flush()

        assert _audit_count(session) == 1
        with engine.connect() as other_connection:
            assert _audit_count(other_connection) == 0

        session.rollback()

        assert _audit_count(session) == 0
