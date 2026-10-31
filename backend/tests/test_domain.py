from datetime import date
from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.domain import (
    GoodsReceipt,
    GRNLine,
    Invoice,
    InvoiceLine,
    MatchResult,
    Outcome,
    POLine,
    PurchaseOrder,
    ReasonCode,
    Tolerances,
)


def test_builds_one_of_each_model():
    invoice = Invoice(
        invoice_number="INV-1",
        vendor_name="Vendor",
        po_number="PO-1",
        invoice_date=date(2026, 1, 10),
        lines=[
            InvoiceLine(
                sku="A",
                description="Item",
                quantity=Decimal("2"),
                unit_price=Decimal("10.5000"),
                amount=Decimal("21.00"),
            )
        ],
        subtotal=Decimal("21.00"),
        tax=Decimal("2.52"),
        total=Decimal("23.52"),
    )
    po = PurchaseOrder(
        po_number="PO-1",
        vendor_name="Vendor",
        order_date=date(2026, 1, 1),
        lines=[
            POLine(
                line_number=1,
                sku="A",
                description="Item",
                quantity=Decimal("2"),
                unit_price=Decimal("10.5000"),
            )
        ],
    )
    receipt = GoodsReceipt(
        receipt_number="GRN-1",
        po_number="PO-1",
        received_date=date(2026, 1, 5),
        lines=[GRNLine(sku="A", quantity=Decimal("2"))],
    )
    result = MatchResult(outcome=Outcome.CLEAN, reason_codes=[])

    assert invoice.po_number == po.po_number == receipt.po_number
    assert isinstance(invoice.lines[0].unit_price, Decimal)
    assert result.outcome == "clean"


def test_tolerance_defaults():
    assert Tolerances().price == Decimal("0.02")
    assert Tolerances().total == Decimal("0.01")


def test_enums_list_every_code_and_outcome():
    assert len(ReasonCode) == 8
    assert {outcome.value for outcome in Outcome} == {"clean", "exception", "awaiting_receipt"}


def test_po_rejects_repeated_sku():
    line = POLine(
        line_number=1, sku="A", description="Item", quantity=Decimal(1), unit_price=Decimal(1)
    )

    with pytest.raises(ValidationError):
        PurchaseOrder(
            po_number="PO-1",
            vendor_name="Vendor",
            order_date=date(2026, 1, 1),
            lines=[line, line],
        )
