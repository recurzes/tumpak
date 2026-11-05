"""CSV imports for purchase orders and goods receipts. Formats: docs/csv-formats.md."""

import csv
import io
from collections.abc import Collection, Sequence
from datetime import date
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy import ColumnElement, Engine, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.domain import InvoiceStatus
from app.extraction_job import resolve_vendor
from app.ingest import demo_tenant_id
from app.models import Base, GoodsReceipt, GRNLine, Invoice, POLine, PurchaseOrder


class ImportRejected(Exception):
    """Nothing was imported. Each error is {"row": spreadsheet row or None, "error": text}."""

    def __init__(self, errors: list[dict[str, Any]]) -> None:
        super().__init__(f"{len(errors)} errors")
        self.errors = errors


class _Row(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, str_min_length=1)


class PORow(_Row):
    po_number: str
    vendor_name: str
    order_date: date
    line_number: int = Field(gt=0)
    sku: str
    description: str
    # Places match the columns, so the database never rounds a value silently.
    quantity: Decimal = Field(gt=0, max_digits=14, decimal_places=3)
    unit_price: Decimal = Field(ge=0, max_digits=14, decimal_places=4)


class ReceiptRow(_Row):
    receipt_number: str
    po_number: str
    received_date: date
    sku: str
    quantity: Decimal = Field(gt=0, max_digits=14, decimal_places=3)


def upsert(
    session: Session,
    model: type[Base],
    rows: list[dict[str, Any]],
    keys: Sequence[str],
    keep: Collection[str] = (),
    index_where: ColumnElement[bool] | None = None,
) -> dict[tuple[Any, ...], int]:
    """Insert or update rows on their natural key and return their ids by that key.

    Columns in `keep` are only written on insert, so a re-run doesn't undo later work.
    """
    table = model.__table__
    statement = insert(model).values(rows)
    statement = statement.on_conflict_do_update(
        index_elements=list(keys),
        index_where=index_where,
        set_={column: statement.excluded[column] for column in rows[0] if column not in keep},
    ).returning(table.c.id, *(table.c[key] for key in keys))
    return {tuple(row[1:]): row[0] for row in session.execute(statement)}


def _parse[T: _Row](data: bytes, model: type[T]) -> tuple[list[tuple[int, T]], list[dict]]:
    try:
        # utf-8-sig drops the byte-order mark Excel puts at the start.
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ImportRejected([{"row": None, "error": "The file is not UTF-8 text"}]) from None

    reader = csv.DictReader(io.StringIO(text, newline=""))
    missing = sorted(set(model.model_fields) - set(reader.fieldnames or []))
    if missing:
        raise ImportRejected([{"row": 1, "error": f"Missing columns: {', '.join(missing)}"}])

    rows, errors = [], []
    # Row 1 is the header, so numbers match what a spreadsheet shows.
    for number, raw in enumerate(reader, start=2):
        try:
            rows.append((number, model.model_validate({k: raw[k] for k in model.model_fields})))
        except ValidationError as error:
            errors.extend(
                {"row": number, "error": f"{'.'.join(map(str, e['loc']))}: {e['msg']}"}
                for e in error.errors()
            )
    if not rows and not errors:
        raise ImportRejected([{"row": None, "error": "The file has no rows"}])
    return rows, errors


def _reject_if(errors: list[dict]) -> None:
    if errors:
        raise ImportRejected(sorted(errors, key=lambda error: error["row"]))


def import_purchase_orders(engine: Engine, data: bytes) -> int:
    """Upserts POs by number and their lines by line number, all or nothing.

    Lines missing from the file are kept, since receipts may point at them.
    Returns the number of rows imported.
    """
    rows, errors = _parse(data, PORow)
    try:
        with Session(engine) as session, session.begin():
            tenant_id = demo_tenant_id(session)
            first_rows: dict[str, PORow] = {}
            vendor_ids: dict[str, int | None] = {}
            seen: set[tuple] = set()
            for number, row in rows:
                first = first_rows.setdefault(row.po_number, row)
                if (first.vendor_name, first.order_date) != (row.vendor_name, row.order_date):
                    errors.append(
                        {"row": number, "error": "vendor_name and order_date differ within the PO"}
                    )
                if first is row:
                    vendor_ids[row.po_number] = resolve_vendor(session, tenant_id, row.vendor_name)
                    if vendor_ids[row.po_number] is None:
                        errors.append(
                            {"row": number, "error": f"Unknown vendor {row.vendor_name!r}"}
                        )
                for key, label in [(row.line_number, "line_number"), (row.sku, "sku")]:
                    if (row.po_number, label, key) in seen:
                        errors.append({"row": number, "error": f"{label} {key} repeats in the PO"})
                    seen.add((row.po_number, label, key))
            _reject_if(errors)

            po_ids = upsert(
                session,
                PurchaseOrder,
                [
                    {
                        "tenant_id": tenant_id,
                        "vendor_id": vendor_ids[po_number],
                        "po_number": po_number,
                        "order_date": row.order_date,
                    }
                    for po_number, row in first_rows.items()
                ],
                ["tenant_id", "po_number"],
            )
            upsert(
                session,
                POLine,
                [
                    {
                        "purchase_order_id": po_ids[(tenant_id, row.po_number)],
                        **row.model_dump(exclude={"po_number", "vendor_name", "order_date"}),
                    }
                    for _, row in rows
                ],
                ["purchase_order_id", "line_number"],
            )
    except IntegrityError:
        # The file is consistent on its own, so the clash is with a line already stored.
        raise ImportRejected(
            [{"row": None, "error": "A SKU is already on that PO under another line_number"}]
        ) from None
    return len(rows)


def import_receipts(engine: Engine, data: bytes) -> tuple[int, list[int]]:
    """Upserts receipts by number and their lines by SKU, all or nothing.

    Returns the number of rows imported, and the invoices waiting on those POs, which the
    caller re-matches once this has committed.
    """
    rows, errors = _parse(data, ReceiptRow)
    with Session(engine) as session, session.begin():
        tenant_id = demo_tenant_id(session)
        po_numbers = {row.po_number for _, row in rows}
        po_ids = dict(
            session.execute(
                select(PurchaseOrder.po_number, PurchaseOrder.id).where(
                    PurchaseOrder.tenant_id == tenant_id, PurchaseOrder.po_number.in_(po_numbers)
                )
            ).all()
        )
        po_line_ids = {
            (po_number, sku): line_id
            for po_number, sku, line_id in session.execute(
                select(PurchaseOrder.po_number, POLine.sku, POLine.id)
                .join(POLine, POLine.purchase_order_id == PurchaseOrder.id)
                .where(PurchaseOrder.id.in_(po_ids.values()))
            )
        }
        stored_po_ids = dict(
            session.execute(
                select(GoodsReceipt.receipt_number, GoodsReceipt.purchase_order_id).where(
                    GoodsReceipt.tenant_id == tenant_id,
                    GoodsReceipt.receipt_number.in_({row.receipt_number for _, row in rows}),
                )
            ).all()
        )

        first_rows: dict[str, ReceiptRow] = {}
        seen: set[tuple[str, str]] = set()
        for number, row in rows:
            first = first_rows.setdefault(row.receipt_number, row)
            if (first.po_number, first.received_date) != (row.po_number, row.received_date):
                error = "po_number and received_date differ within the receipt"
                errors.append({"row": number, "error": error})
            if row.po_number not in po_ids:
                errors.append({"row": number, "error": f"Unknown PO {row.po_number!r}"})
                continue
            if (row.po_number, row.sku) not in po_line_ids:
                errors.append({"row": number, "error": f"SKU {row.sku} is not on {row.po_number}"})
            if (row.receipt_number, row.sku) in seen:
                errors.append({"row": number, "error": f"sku {row.sku} repeats in the receipt"})
            seen.add((row.receipt_number, row.sku))
            stored = stored_po_ids.get(row.receipt_number)
            if stored is not None and stored != po_ids[row.po_number]:
                errors.append({"row": number, "error": "Receipt is already stored for another PO"})
        _reject_if(errors)

        receipt_ids = upsert(
            session,
            GoodsReceipt,
            [
                {
                    "tenant_id": tenant_id,
                    "purchase_order_id": po_ids[row.po_number],
                    "receipt_number": receipt_number,
                    "received_date": row.received_date,
                }
                for receipt_number, row in first_rows.items()
            ],
            ["tenant_id", "receipt_number"],
        )
        # Keyed on receipt and PO line, so importing the same file twice never doubles a quantity.
        upsert(
            session,
            GRNLine,
            [
                {
                    "goods_receipt_id": receipt_ids[(tenant_id, row.receipt_number)],
                    "po_line_id": po_line_ids[(row.po_number, row.sku)],
                    "quantity": row.quantity,
                }
                for _, row in rows
            ],
            ["goods_receipt_id", "po_line_id"],
        )
        waiting = session.scalars(
            select(Invoice.id).where(
                Invoice.tenant_id == tenant_id,
                Invoice.status == InvoiceStatus.AWAITING_RECEIPT,
                Invoice.po_number.in_(po_numbers),
            )
        ).all()
    return len(rows), list(waiting)
