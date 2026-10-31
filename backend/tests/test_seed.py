from decimal import Decimal

from sqlalchemy import func, select

from app.domain import InvoiceStatus
from app.models import (
    GoodsReceipt,
    GRNLine,
    Invoice,
    InvoiceLine,
    POLine,
    PurchaseOrder,
    SourceDocument,
    Tenant,
    Vendor,
)
from scripts.fake_data import DATA_DIR, read_dataset
from scripts.seed import seed


def _count(session, model) -> int:
    return session.scalar(select(func.count()).select_from(model))


def test_row_counts_match_the_json_files_after_two_runs(session):
    dataset = read_dataset(DATA_DIR)

    seed(session, dataset)
    first_invoice_ids = session.scalars(select(Invoice.id).order_by(Invoice.id)).all()
    seed(session, dataset)

    assert _count(session, Tenant) == 1
    assert _count(session, Vendor) == len(dataset.vendors)
    assert _count(session, PurchaseOrder) == len(dataset.purchase_orders)
    assert _count(session, POLine) == sum(len(po.lines) for po in dataset.purchase_orders)
    assert _count(session, GoodsReceipt) == len(dataset.goods_receipts)
    assert _count(session, GRNLine) == sum(len(gr.lines) for gr in dataset.goods_receipts)
    assert _count(session, SourceDocument) == len(dataset.invoices)
    assert _count(session, Invoice) == len(dataset.invoices)
    assert _count(session, InvoiceLine) == sum(len(inv.lines) for inv in dataset.invoices)
    assert session.scalars(select(Invoice.id).order_by(Invoice.id)).all() == first_invoice_ids


def test_seeded_invoices_are_ready_to_match_and_keep_their_values(session):
    dataset = read_dataset(DATA_DIR)

    seed(session, dataset)

    expected = next(inv for inv in dataset.invoices if inv.invoice_number == "INV-0001")
    invoice = session.scalars(select(Invoice).where(Invoice.invoice_number == "INV-0001")).one()
    assert invoice.status == InvoiceStatus.EXTRACTED
    assert invoice.po_number == expected.po_number
    assert invoice.total == expected.total
    assert session.scalar(
        select(func.sum(InvoiceLine.amount)).where(InvoiceLine.invoice_id == invoice.id)
    ) == sum((line.amount for line in expected.lines), start=Decimal(0))


def test_invoice_with_an_unknown_po_is_kept_with_its_printed_number(session):
    seed(session, read_dataset(DATA_DIR))

    assert (
        session.scalar(select(Invoice.po_number).where(Invoice.invoice_number == "INV-0010"))
        == "PO-9999-0010"
    )


def test_receipt_lines_attach_to_the_right_po_lines(session):
    dataset = read_dataset(DATA_DIR)

    seed(session, dataset)

    rows = session.execute(
        select(GoodsReceipt.receipt_number, POLine.sku, GRNLine.quantity, PurchaseOrder.po_number)
        .join(GRNLine, GRNLine.goods_receipt_id == GoodsReceipt.id)
        .join(POLine, GRNLine.po_line_id == POLine.id)
        .join(PurchaseOrder, POLine.purchase_order_id == PurchaseOrder.id)
    ).all()
    assert {tuple(row) for row in rows} == {
        (receipt.receipt_number, line.sku, line.quantity, receipt.po_number)
        for receipt in dataset.goods_receipts
        for line in receipt.lines
    }


def test_reseeding_does_not_undo_a_status_change(session):
    dataset = read_dataset(DATA_DIR)
    seed(session, dataset)
    invoice = session.scalars(select(Invoice).where(Invoice.invoice_number == "INV-0001")).one()
    invoice.status = InvoiceStatus.APPROVED
    session.flush()

    seed(session, dataset)
    session.expire_all()

    assert invoice.status == InvoiceStatus.APPROVED
