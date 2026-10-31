import json
from decimal import Decimal

from pydantic import BaseModel, ValidationError

from app.domain import Invoice, ReasonCode

# Invoices are often a centavo off from rounding each line, and more than that is a misreading.
SUM_TOLERANCE = Decimal("0.01")


class ExtractionResult(BaseModel):
    invoice: Invoice | None = None
    reason_code: ReasonCode | None = None
    # Field names and rule names only, so these are safe to log and store.
    failures: list[str] = []


def _cross_check(invoice: Invoice) -> list[str]:
    failures = []
    if not invoice.lines:
        failures.append("no_lines")
    if not invoice.invoice_number.strip() or not invoice.vendor_name.strip():
        failures.append("blank_identity")

    amounts = [invoice.subtotal, invoice.tax, invoice.total]
    for line in invoice.lines:
        amounts += [line.quantity, line.unit_price, line.amount]
    if any(amount < 0 for amount in amounts):
        failures.append("negative_value")

    lines_sum = sum((line.amount for line in invoice.lines), start=Decimal(0))
    if abs(lines_sum - invoice.subtotal) > SUM_TOLERANCE:
        failures.append("lines_do_not_sum_to_subtotal")
    if abs(invoice.subtotal + invoice.tax - invoice.total) > SUM_TOLERANCE:
        failures.append("subtotal_plus_tax_is_not_total")
    return failures


def _unreliable(failures: list[str]) -> ExtractionResult:
    return ExtractionResult(reason_code=ReasonCode.EXTRACTION_UNRELIABLE, failures=failures)


def validate_extraction(draft: str) -> ExtractionResult:
    try:
        # parse_float keeps a bare JSON number exact, because money is never a float.
        invoice = Invoice.model_validate(json.loads(draft, parse_float=Decimal))
    except json.JSONDecodeError:
        return _unreliable(["invalid_json"])
    except ValidationError as error:
        return _unreliable(
            [
                f"{'.'.join(map(str, detail['loc']))}: {detail['type']}"
                for detail in error.errors(include_input=False, include_url=False)
            ]
        )

    failures = _cross_check(invoice)
    return _unreliable(failures) if failures else ExtractionResult(invoice=invoice)
