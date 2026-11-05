from datetime import date
from decimal import Decimal

from app.domain import (
    GoodsReceipt,
    GRNLine,
    Invoice,
    InvoiceLine,
    Outcome,
    POLine,
    PurchaseOrder,
    ReasonCode,
    Tolerances,
)
from app.matching import check_prices, check_quantities, check_total, match_invoice


def invoice_line(sku="A", quantity="10", unit_price="100.0000"):
    quantity = Decimal(quantity)
    unit_price = Decimal(unit_price)
    return InvoiceLine(
        sku=sku,
        description=sku,
        quantity=quantity,
        unit_price=unit_price,
        amount=(quantity * unit_price).quantize(Decimal("0.01")),
    )


def po_line(sku="A", quantity="10", unit_price="100.0000", line_number=1):
    return POLine(
        line_number=line_number,
        sku=sku,
        description=sku,
        quantity=Decimal(quantity),
        unit_price=Decimal(unit_price),
    )


def receipt(*quantities_by_sku, number="GRN-1"):
    return GoodsReceipt(
        receipt_number=number,
        po_number="PO-1",
        received_date=date(2026, 1, 5),
        lines=[GRNLine(sku=sku, quantity=Decimal(qty)) for sku, qty in quantities_by_sku],
    )


def invoice(lines, subtotal=None):
    subtotal = sum(line.amount for line in lines) if subtotal is None else Decimal(subtotal)
    tax = (subtotal * Decimal("0.12")).quantize(Decimal("0.01"))
    return Invoice(
        invoice_number="INV-1",
        vendor_name="Vendor",
        po_number="PO-1",
        invoice_date=date(2026, 1, 10),
        lines=lines,
        subtotal=subtotal,
        tax=tax,
        total=subtotal + tax,
    )


def purchase_order(lines):
    return PurchaseOrder(
        po_number="PO-1", vendor_name="Vendor", order_date=date(2026, 1, 1), lines=lines
    )


def prices_result(billed_price):
    return check_prices([invoice_line(unit_price=billed_price)], [po_line()], Tolerances())


def test_price_exact_passes():
    assert prices_result("100.0000") == []


def test_price_inside_tolerance_passes():
    assert prices_result("101.5000") == []


def test_price_exactly_at_tolerance_passes():
    assert prices_result("102.0000") == []


def test_price_just_over_tolerance_fails():
    assert prices_result("102.0001") == [ReasonCode.PRICE_OVER_TOLERANCE]


def test_price_lower_than_po_passes():
    assert prices_result("50.0000") == []


def test_price_for_line_not_on_po_fails():
    result = check_prices([invoice_line(sku="UNKNOWN")], [po_line()], Tolerances())

    assert result == [ReasonCode.PRICE_OVER_TOLERANCE]


def test_quantity_exact_passes():
    assert check_quantities([invoice_line(quantity="10")], [receipt(("A", "10"))]) == []


def test_quantity_short_delivery_fails():
    result = check_quantities([invoice_line(quantity="10")], [receipt(("A", "8"))])

    assert result == [ReasonCode.QTY_OVER_RECEIVED]


def test_quantity_two_partial_receipts_that_add_up_pass():
    receipts = [receipt(("A", "4"), number="GRN-1"), receipt(("A", "6"), number="GRN-2")]

    assert check_quantities([invoice_line(quantity="10")], receipts) == []


def test_quantity_over_billed_fails():
    result = check_quantities([invoice_line(quantity="12")], [receipt(("A", "10"))])

    assert result == [ReasonCode.QTY_OVER_RECEIVED]


def test_quantity_adds_up_lines_billing_the_same_sku():
    lines = [invoice_line(quantity="6"), invoice_line(quantity="6")]

    assert check_quantities(lines, [receipt(("A", "10"))]) == [ReasonCode.QTY_OVER_RECEIVED]


def total_result(subtotal, po_lines=None, lines=None):
    lines = lines or [invoice_line()]
    return check_total(invoice(lines, subtotal), po_lines or [po_line()], Tolerances())


def test_total_exact_passes():
    assert total_result("1000.00") == []


def test_total_inside_tolerance_passes():
    assert total_result("1010.00") == []


def test_total_over_tolerance_fails_in_both_directions():
    assert total_result("1010.01") == [ReasonCode.TOTAL_OVER_TOLERANCE]
    assert total_result("989.99") == [ReasonCode.TOTAL_OVER_TOLERANCE]


def test_total_rounds_matched_total_to_centavos_before_comparing():
    # 3 x 33.3333 is 99.9999, which rounds to 100.00, so exactly 1% over is 101.00.
    lines = [invoice_line(quantity="3", unit_price="33.3333")]
    po_lines = [po_line(quantity="3", unit_price="33.3333")]

    assert total_result("101.00", po_lines, lines) == []


def test_match_clean_invoice():
    result = match_invoice(
        invoice([invoice_line()]),
        purchase_order([po_line()]),
        [receipt(("A", "10"))],
        Tolerances(),
    )

    assert result.outcome == Outcome.CLEAN
    assert result.reason_codes == []


def test_match_no_po_is_exception():
    result = match_invoice(invoice([invoice_line()]), None, [], Tolerances())

    assert result.outcome == Outcome.EXCEPTION
    assert result.reason_codes == [ReasonCode.PO_NOT_FOUND]


def test_match_no_receipt_is_awaiting_receipt():
    result = match_invoice(invoice([invoice_line()]), purchase_order([po_line()]), [], Tolerances())

    assert result.outcome == Outcome.AWAITING_RECEIPT
    assert result.reason_codes == [ReasonCode.NO_RECEIPT]


def test_match_reports_every_failure_once():
    bad_lines = [
        invoice_line(sku="A", quantity="12", unit_price="150.0000"),
        invoice_line(sku="B", quantity="12", unit_price="150.0000"),
    ]
    po = purchase_order([po_line(sku="A"), po_line(sku="B", line_number=2)])

    result = match_invoice(
        invoice(bad_lines), po, [receipt(("A", "10"), ("B", "10"))], Tolerances()
    )

    assert result.outcome == Outcome.EXCEPTION
    assert result.reason_codes == [
        ReasonCode.PRICE_OVER_TOLERANCE,
        ReasonCode.QTY_OVER_RECEIVED,
        ReasonCode.TOTAL_OVER_TOLERANCE,
    ]


def test_match_details_name_the_line_and_what_was_expected():
    lines = [invoice_line(sku="A", quantity="12", unit_price="150.0000"), invoice_line(sku="B")]
    po = purchase_order([po_line(sku="A"), po_line(sku="B", line_number=2)])

    result = match_invoice(invoice(lines), po, [receipt(("A", "10"), ("B", "10"))], Tolerances())

    assert [(d.reason_code, d.sku, d.expected, d.actual) for d in result.details] == [
        (ReasonCode.PRICE_OVER_TOLERANCE, "A", Decimal("100.0000"), Decimal("150.0000")),
        (ReasonCode.QTY_OVER_RECEIVED, "A", Decimal("10"), Decimal("12")),
        (ReasonCode.TOTAL_OVER_TOLERANCE, None, Decimal("2200.00"), Decimal("2800.00")),
    ]


def test_match_line_not_on_po_never_comes_back_clean():
    lines = [invoice_line(), invoice_line(sku="UNKNOWN", quantity="1", unit_price="1.0000")]

    result = match_invoice(
        invoice(lines), purchase_order([po_line()]), [receipt(("A", "10"))], Tolerances()
    )

    assert result.outcome == Outcome.EXCEPTION
    assert ReasonCode.PRICE_OVER_TOLERANCE in result.reason_codes
    assert ReasonCode.QTY_OVER_RECEIVED in result.reason_codes
