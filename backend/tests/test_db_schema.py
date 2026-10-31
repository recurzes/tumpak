from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import delete, inspect, select, update
from sqlalchemy.exc import DBAPIError, IntegrityError

from app.domain import InvoiceStatus
from app.models import (
    AuditLog,
    Decision,
    GoodsReceipt,
    GRNLine,
    InvoiceLine,
    MatchResult,
    POLine,
    PurchaseOrder,
    Tenant,
    User,
)
from tests.factories import make_invoice, make_tenant, make_vendor


def _make_po(session, tenant, vendor, po_number="PO-1"):
    po = PurchaseOrder(
        tenant_id=tenant.id, vendor_id=vendor.id, po_number=po_number, order_date=date(2026, 1, 5)
    )
    session.add(po)
    session.flush()
    return po


def test_user_role_must_be_known(session):
    tenant = make_tenant(session)
    session.add(
        User(tenant_id=tenant.id, email="a@example.com", password_hash="x", role="reviewer")
    )
    session.flush()

    with pytest.raises(IntegrityError), session.begin_nested():
        session.add(User(tenant_id=tenant.id, email="b@example.com", password_hash="x", role="cfo"))
        session.flush()


def test_insert_po_with_lines_and_a_receipt_keeps_exact_decimals(session):
    tenant = make_tenant(session)
    po = _make_po(session, tenant, make_vendor(session, tenant))
    line = POLine(
        purchase_order_id=po.id,
        line_number=1,
        sku="SKU-1001",
        description="Portland cement 40kg",
        quantity=Decimal("67.125"),
        unit_price=Decimal("167.0528"),
    )
    session.add(line)
    session.flush()
    receipt = GoodsReceipt(
        tenant_id=tenant.id,
        purchase_order_id=po.id,
        receipt_number="GRN-1",
        received_date=date(2026, 1, 9),
    )
    session.add(receipt)
    session.flush()
    session.add(GRNLine(goods_receipt_id=receipt.id, po_line_id=line.id, quantity=Decimal("12.5")))
    session.flush()
    session.expire_all()

    assert session.scalar(select(POLine.unit_price)) == Decimal("167.0528")
    assert session.scalar(select(POLine.quantity)) == Decimal("67.125")
    assert session.scalar(select(GRNLine.quantity)) == Decimal("12.500")


def test_po_number_is_unique_per_tenant(session):
    tenant = make_tenant(session)
    other_tenant = make_tenant(session, "Other")
    vendor = make_vendor(session, tenant)
    _make_po(session, tenant, vendor)

    _make_po(session, other_tenant, make_vendor(session, other_tenant))

    with pytest.raises(IntegrityError), session.begin_nested():
        _make_po(session, tenant, vendor)


def test_receipt_number_is_unique_per_tenant(session):
    tenant = make_tenant(session)
    po = _make_po(session, tenant, make_vendor(session, tenant))
    fields = {
        "tenant_id": tenant.id,
        "purchase_order_id": po.id,
        "receipt_number": "GRN-1",
        "received_date": date(2026, 1, 9),
    }
    session.add(GoodsReceipt(**fields))
    session.flush()

    with pytest.raises(IntegrityError), session.begin_nested():
        session.add(GoodsReceipt(**fields))
        session.flush()


def test_second_invoice_with_same_vendor_and_number_fails(session):
    tenant = make_tenant(session)
    vendor = make_vendor(session, tenant)
    make_invoice(session, tenant, "a", vendor_id=vendor.id, invoice_number="INV-1")

    with pytest.raises(IntegrityError), session.begin_nested():
        make_invoice(session, tenant, "b", vendor_id=vendor.id, invoice_number="INV-1")


def test_invoices_not_yet_read_do_not_clash(session):
    tenant = make_tenant(session)

    first = make_invoice(session, tenant, "a")
    second = make_invoice(session, tenant, "b")

    assert first.status == second.status == InvoiceStatus.QUEUED
    assert first.version == 1
    assert first.status_changed_at is not None


def test_duplicate_row_can_keep_vendor_and_number_and_point_at_the_original(session):
    tenant = make_tenant(session)
    vendor = make_vendor(session, tenant)
    fields = {"vendor_id": vendor.id, "invoice_number": "INV-1"}
    original = make_invoice(session, tenant, "a", **fields)

    duplicate = make_invoice(
        session,
        tenant,
        "b",
        status=InvoiceStatus.DUPLICATE,
        duplicate_of_id=original.id,
        **fields,
    )

    assert duplicate.duplicate_of_id == original.id


def test_same_file_hash_is_rejected_per_tenant_only(session):
    tenant = make_tenant(session)
    make_invoice(session, tenant, "a")

    make_invoice(session, make_tenant(session, "Other"), "a")

    with pytest.raises(IntegrityError), session.begin_nested():
        make_invoice(session, tenant, "a")


@pytest.mark.parametrize("status", list(InvoiceStatus))
def test_every_listed_status_is_allowed(session, status):
    tenant = make_tenant(session)

    assert make_invoice(session, tenant, "a", status=status).status == status


def test_unknown_status_is_rejected(session):
    tenant = make_tenant(session)

    with pytest.raises(IntegrityError), session.begin_nested():
        make_invoice(session, tenant, "a", status="paid")


def test_invoice_line_keeps_exact_decimals(session):
    tenant = make_tenant(session)
    invoice = make_invoice(session, tenant, "a")
    session.add(
        InvoiceLine(
            invoice_id=invoice.id,
            line_number=1,
            sku="SKU-1001",
            description="Portland cement 40kg",
            quantity=Decimal("67"),
            unit_price=Decimal("167.0528"),
            amount=Decimal("11192.54"),
        )
    )
    session.flush()
    session.expire_all()

    assert session.scalar(select(InvoiceLine.amount)) == Decimal("11192.54")


def test_match_result_stores_details_per_reason_and_rules(session):
    tenant = make_tenant(session)
    invoice = make_invoice(session, tenant, "a")
    details = [{"reason": "QTY_OVER_RECEIVED", "line": 1, "expected": "5", "actual": "6"}]
    session.add_all(
        [
            MatchResult(
                tenant_id=tenant.id,
                invoice_id=invoice.id,
                outcome="exception",
                reason_codes=["QTY_OVER_RECEIVED"],
                details=details,
                rules={"price": "0.02", "total": "0.01"},
            ),
            MatchResult(
                tenant_id=tenant.id, invoice_id=invoice.id, outcome="clean", rules={"price": "0.02"}
            ),
        ]
    )
    session.flush()
    session.expire_all()

    results = session.scalars(select(MatchResult).order_by(MatchResult.id)).all()
    assert results[0].details == details
    assert results[1].reason_codes == []


def test_decision_can_be_made_by_a_user_or_the_system(session):
    tenant = make_tenant(session)
    invoice = make_invoice(session, tenant, "a")
    user = User(tenant_id=tenant.id, email="a@example.com", password_hash="x", role="reviewer")
    session.add(user)
    session.flush()
    session.add_all(
        [
            Decision(tenant_id=tenant.id, invoice_id=invoice.id, action="approve"),
            Decision(
                tenant_id=tenant.id,
                invoice_id=invoice.id,
                decided_by_user_id=user.id,
                action="reject",
                note="Wrong price",
            ),
        ]
    )
    session.flush()

    with pytest.raises(IntegrityError), session.begin_nested():
        session.add(Decision(tenant_id=tenant.id, invoice_id=invoice.id, action="maybe"))
        session.flush()


def _make_audit_row(session, tenant):
    row = AuditLog(
        tenant_id=tenant.id,
        actor="system",
        action="seeded",
        entity_type="tenants",
        entity_id=tenant.id,
    )
    session.add(row)
    session.flush()
    return row


def test_audit_row_cannot_be_updated(session):
    row = _make_audit_row(session, make_tenant(session))

    with pytest.raises(DBAPIError, match="append-only"), session.begin_nested():
        session.execute(update(AuditLog).where(AuditLog.id == row.id).values(actor="someone"))

    session.expire_all()
    assert session.scalar(select(AuditLog.actor)) == "system"


def test_audit_row_cannot_be_deleted(session):
    row = _make_audit_row(session, make_tenant(session))

    with pytest.raises(DBAPIError, match="append-only"), session.begin_nested():
        session.execute(delete(AuditLog).where(AuditLog.id == row.id))

    assert session.scalar(select(AuditLog.id)) == row.id


def test_invoice_with_audit_history_cannot_be_deleted(session):
    tenant = make_tenant(session)
    invoice = make_invoice(session, tenant, "a")
    session.add(
        AuditLog(
            tenant_id=tenant.id,
            invoice_id=invoice.id,
            actor="system",
            action="created",
            entity_type="invoices",
            entity_id=invoice.id,
        )
    )
    session.flush()

    with pytest.raises(IntegrityError), session.begin_nested():
        session.delete(invoice)
        session.flush()


def test_query_indexes_exist(session):
    inspector = inspect(session.connection())

    exception_queue = next(
        index
        for index in inspector.get_indexes("invoices")
        if index["name"] == "ix_invoices_exception_queue"
    )
    assert "exception" in exception_queue["dialect_options"]["postgresql_where"]
    assert ["invoice_id"] in [index["column_names"] for index in inspector.get_indexes("audit_log")]


def test_tenant_name_is_unique(session):
    make_tenant(session)

    with pytest.raises(IntegrityError), session.begin_nested():
        session.add(Tenant(name="Acme"))
        session.flush()
