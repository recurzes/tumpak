import hashlib

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.config import Settings
from app.domain import InvoiceStatus
from app.imports import upsert
from app.ingest import DEMO_TENANT_NAME
from app.models import (
    INVOICE_NUMBER_UNIQUE_WHERE,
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
from scripts.fake_data import DATA_DIR, FakeDataset, read_dataset

SEED_SOURCE = "seed"


def _seed_file_hash(invoice_number: str) -> str:
    # Fake invoices have no real file, so the hash comes from the invoice number.
    return hashlib.sha256(invoice_number.encode()).hexdigest()


def seed(session: Session, dataset: FakeDataset) -> None:
    """Load the fake data into the caller's transaction. Safe to run repeatedly."""
    tenant_key = (DEMO_TENANT_NAME,)
    tenant_id = upsert(session, Tenant, [{"name": DEMO_TENANT_NAME}], ["name"])[tenant_key]

    vendor_ids = upsert(
        session,
        Vendor,
        [{"tenant_id": tenant_id, "name": name} for name in dataset.vendors],
        ["tenant_id", "name"],
    )
    po_ids = upsert(
        session,
        PurchaseOrder,
        [
            {
                "tenant_id": tenant_id,
                "vendor_id": vendor_ids[(tenant_id, po.vendor_name)],
                "po_number": po.po_number,
                "order_date": po.order_date,
            }
            for po in dataset.purchase_orders
        ],
        ["tenant_id", "po_number"],
    )
    po_line_ids = upsert(
        session,
        POLine,
        [
            {
                "purchase_order_id": po_ids[(tenant_id, po.po_number)],
                "line_number": line.line_number,
                "sku": line.sku,
                "description": line.description,
                "quantity": line.quantity,
                "unit_price": line.unit_price,
            }
            for po in dataset.purchase_orders
            for line in po.lines
        ],
        ["purchase_order_id", "line_number"],
    )
    po_line_id_by_sku = {
        (po.po_number, line.sku): po_line_ids[(po_ids[(tenant_id, po.po_number)], line.line_number)]
        for po in dataset.purchase_orders
        for line in po.lines
    }

    receipt_ids = upsert(
        session,
        GoodsReceipt,
        [
            {
                "tenant_id": tenant_id,
                "purchase_order_id": po_ids[(tenant_id, receipt.po_number)],
                "receipt_number": receipt.receipt_number,
                "received_date": receipt.received_date,
            }
            for receipt in dataset.goods_receipts
        ],
        ["tenant_id", "receipt_number"],
    )
    upsert(
        session,
        GRNLine,
        [
            {
                "goods_receipt_id": receipt_ids[(tenant_id, receipt.receipt_number)],
                "po_line_id": po_line_id_by_sku[(receipt.po_number, line.sku)],
                "quantity": line.quantity,
            }
            for receipt in dataset.goods_receipts
            for line in receipt.lines
        ],
        ["goods_receipt_id", "po_line_id"],
    )

    document_ids = upsert(
        session,
        SourceDocument,
        [
            {
                "tenant_id": tenant_id,
                "file_hash": _seed_file_hash(invoice.invoice_number),
                "storage_key": f"{SEED_SOURCE}/{invoice.invoice_number}",
                "source": SEED_SOURCE,
            }
            for invoice in dataset.invoices
        ],
        ["tenant_id", "file_hash"],
    )
    invoice_ids = upsert(
        session,
        Invoice,
        [
            {
                "tenant_id": tenant_id,
                "source_document_id": document_ids[
                    (tenant_id, _seed_file_hash(invoice.invoice_number))
                ],
                "vendor_id": vendor_ids[(tenant_id, invoice.vendor_name)],
                "invoice_number": invoice.invoice_number,
                "po_number": invoice.po_number,
                "invoice_date": invoice.invoice_date,
                "subtotal": invoice.subtotal,
                "tax": invoice.tax,
                "total": invoice.total,
                "status": InvoiceStatus.EXTRACTED,
            }
            for invoice in dataset.invoices
        ],
        ["tenant_id", "vendor_id", "invoice_number"],
        keep=["status"],
        index_where=INVOICE_NUMBER_UNIQUE_WHERE,
    )
    upsert(
        session,
        InvoiceLine,
        [
            {
                "invoice_id": invoice_ids[
                    (
                        tenant_id,
                        vendor_ids[(tenant_id, invoice.vendor_name)],
                        invoice.invoice_number,
                    )
                ],
                "line_number": line_number,
                "sku": line.sku,
                "description": line.description,
                "quantity": line.quantity,
                "unit_price": line.unit_price,
                "amount": line.amount,
            }
            for invoice in dataset.invoices
            for line_number, line in enumerate(invoice.lines, start=1)
        ],
        ["invoice_id", "line_number"],
    )


def main() -> None:
    engine = create_engine(Settings().database_url)
    with Session(engine) as session, session.begin():
        seed(session, read_dataset(DATA_DIR))
    engine.dispose()


if __name__ == "__main__":
    main()
