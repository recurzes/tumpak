from collections import defaultdict
from decimal import ROUND_HALF_UP, Decimal

from app.domain import (
    GoodsReceipt,
    Invoice,
    InvoiceLine,
    MatchResult,
    Outcome,
    POLine,
    PurchaseOrder,
    ReasonCode,
    Tolerances,
)

CENTAVO = Decimal("0.01")


def check_prices(
    invoice_lines: list[InvoiceLine], po_lines: list[POLine], tolerances: Tolerances
) -> list[ReasonCode]:
    po_prices = {line.sku: line.unit_price for line in po_lines}
    for line in invoice_lines:
        po_price = po_prices.get(line.sku)
        # A line that isn't on the PO has no agreed price, so it can't pass.
        if po_price is None or line.unit_price > po_price * (1 + tolerances.price):
            return [ReasonCode.PRICE_OVER_TOLERANCE]
    return []


def check_quantities(
    invoice_lines: list[InvoiceLine], receipts: list[GoodsReceipt]
) -> list[ReasonCode]:
    billed = defaultdict(Decimal)
    for line in invoice_lines:
        billed[line.sku] += line.quantity

    received = defaultdict(Decimal)
    for receipt in receipts:
        for line in receipt.lines:
            received[line.sku] += line.quantity

    if any(quantity > received[sku] for sku, quantity in billed.items()):
        return [ReasonCode.QTY_OVER_RECEIVED]
    return []


def check_total(
    invoice: Invoice, po_lines: list[POLine], tolerances: Tolerances
) -> list[ReasonCode]:
    po_prices = {line.sku: line.unit_price for line in po_lines}
    matched_total = sum(
        (line.quantity * po_prices[line.sku] for line in invoice.lines if line.sku in po_prices),
        start=Decimal(0),
    ).quantize(CENTAVO, rounding=ROUND_HALF_UP)

    # The matched total is before tax, so it is compared with the invoice's pre-tax subtotal.
    if abs(invoice.subtotal - matched_total) > matched_total * tolerances.total:
        return [ReasonCode.TOTAL_OVER_TOLERANCE]
    return []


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

    reason_codes = [
        *check_prices(invoice.lines, po.lines, tolerances),
        *check_quantities(invoice.lines, receipts),
        *check_total(invoice, po.lines, tolerances),
    ]
    outcome = Outcome.EXCEPTION if reason_codes else Outcome.CLEAN
    return MatchResult(outcome=outcome, reason_codes=reason_codes)
