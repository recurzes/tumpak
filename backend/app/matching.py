from collections import defaultdict
from decimal import ROUND_HALF_UP, Decimal

from app.domain import (
    GoodsReceipt,
    Invoice,
    InvoiceLine,
    MatchDetail,
    MatchResult,
    Outcome,
    POLine,
    PurchaseOrder,
    ReasonCode,
    Tolerances,
)

CENTAVO = Decimal("0.01")


def _codes(details: list[MatchDetail]) -> list[ReasonCode]:
    return [details[0].reason_code] if details else []


def price_details(
    invoice_lines: list[InvoiceLine], po_lines: list[POLine], tolerances: Tolerances
) -> list[MatchDetail]:
    po_prices = {line.sku: line.unit_price for line in po_lines}
    return [
        MatchDetail(
            reason_code=ReasonCode.PRICE_OVER_TOLERANCE,
            sku=line.sku,
            expected=po_prices.get(line.sku),
            actual=line.unit_price,
        )
        for line in invoice_lines
        # A line that isn't on the PO has no agreed price, so it can't pass.
        if line.sku not in po_prices
        or line.unit_price > po_prices[line.sku] * (1 + tolerances.price)
    ]


def check_prices(
    invoice_lines: list[InvoiceLine], po_lines: list[POLine], tolerances: Tolerances
) -> list[ReasonCode]:
    return _codes(price_details(invoice_lines, po_lines, tolerances))


def quantity_details(
    invoice_lines: list[InvoiceLine], receipts: list[GoodsReceipt]
) -> list[MatchDetail]:
    billed = defaultdict(Decimal)
    for line in invoice_lines:
        billed[line.sku] += line.quantity

    received = defaultdict(Decimal)
    for receipt in receipts:
        for line in receipt.lines:
            received[line.sku] += line.quantity

    return [
        MatchDetail(
            reason_code=ReasonCode.QTY_OVER_RECEIVED,
            sku=sku,
            expected=received[sku],
            actual=quantity,
        )
        for sku, quantity in billed.items()
        if quantity > received[sku]
    ]


def check_quantities(
    invoice_lines: list[InvoiceLine], receipts: list[GoodsReceipt]
) -> list[ReasonCode]:
    return _codes(quantity_details(invoice_lines, receipts))


def total_details(
    invoice: Invoice, po_lines: list[POLine], tolerances: Tolerances
) -> list[MatchDetail]:
    po_prices = {line.sku: line.unit_price for line in po_lines}
    matched_total = sum(
        (line.quantity * po_prices[line.sku] for line in invoice.lines if line.sku in po_prices),
        start=Decimal(0),
    ).quantize(CENTAVO, rounding=ROUND_HALF_UP)

    # The matched total is before tax, so it is compared with the invoice's pre-tax subtotal.
    if abs(invoice.subtotal - matched_total) > matched_total * tolerances.total:
        return [
            MatchDetail(
                reason_code=ReasonCode.TOTAL_OVER_TOLERANCE,
                expected=matched_total,
                actual=invoice.subtotal,
            )
        ]
    return []


def check_total(
    invoice: Invoice, po_lines: list[POLine], tolerances: Tolerances
) -> list[ReasonCode]:
    return _codes(total_details(invoice, po_lines, tolerances))


def match_invoice(
    invoice: Invoice,
    po: PurchaseOrder | None,
    receipts: list[GoodsReceipt],
    tolerances: Tolerances,
) -> MatchResult:
    if po is None:
        return MatchResult(outcome=Outcome.EXCEPTION, reason_codes=[ReasonCode.PO_NOT_FOUND])
    if not receipts:
        return MatchResult(outcome=Outcome.AWAITING_RECEIPT, reason_codes=[ReasonCode.NO_RECEIPT])

    details = [
        *price_details(invoice.lines, po.lines, tolerances),
        *quantity_details(invoice.lines, receipts),
        *total_details(invoice, po.lines, tolerances),
    ]
    # One code per failed check, in check order, however many lines failed it.
    reason_codes = list(dict.fromkeys(detail.reason_code for detail in details))
    outcome = Outcome.EXCEPTION if reason_codes else Outcome.CLEAN
    return MatchResult(outcome=outcome, reason_codes=reason_codes, details=details)
