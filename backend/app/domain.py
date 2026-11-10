from datetime import date
from decimal import Decimal
from enum import StrEnum

from pydantic import BaseModel, model_validator


class ReasonCode(StrEnum):
    PRICE_OVER_TOLERANCE = "PRICE_OVER_TOLERANCE"
    QTY_OVER_RECEIVED = "QTY_OVER_RECEIVED"
    TOTAL_OVER_TOLERANCE = "TOTAL_OVER_TOLERANCE"
    DUPLICATE = "DUPLICATE"
    PO_NOT_FOUND = "PO_NOT_FOUND"
    VENDOR_UNKNOWN = "VENDOR_UNKNOWN"
    EXTRACTION_UNRELIABLE = "EXTRACTION_UNRELIABLE"
    NO_RECEIPT = "NO_RECEIPT"


class Outcome(StrEnum):
    CLEAN = "clean"
    EXCEPTION = "exception"
    AWAITING_RECEIPT = "awaiting_receipt"


class InvoiceStatus(StrEnum):
    QUEUED = "queued"
    PROCESSING = "processing"
    EXTRACTED = "extracted"
    EXTRACTION_FAILED = "extraction_failed"
    AWAITING_RECEIPT = "awaiting_receipt"
    EXCEPTION = "exception"
    APPROVED = "approved"
    REJECTED = "rejected"
    DUPLICATE = "duplicate"


class UserRole(StrEnum):
    REVIEWER = "reviewer"
    ADMIN = "admin"


class DecisionAction(StrEnum):
    APPROVE = "approve"
    REJECT = "reject"


class LlmUsage(BaseModel):
    """What one LLM call used. `cost_usd` is None when no prices are configured."""

    model: str
    input_tokens: int
    output_tokens: int
    cost_usd: Decimal | None


class Draft(BaseModel):
    """An extractor's answer: JSON text not validated yet, and what it cost."""

    text: str
    usage: LlmUsage


class Tolerances(BaseModel):
    price: Decimal = Decimal("0.02")
    total: Decimal = Decimal("0.01")


class InvoiceLine(BaseModel):
    sku: str
    description: str
    quantity: Decimal
    unit_price: Decimal
    amount: Decimal


class Invoice(BaseModel):
    invoice_number: str
    vendor_name: str
    po_number: str | None
    invoice_date: date
    lines: list[InvoiceLine]
    subtotal: Decimal
    tax: Decimal
    total: Decimal


class POLine(BaseModel):
    line_number: int
    sku: str
    description: str
    quantity: Decimal
    unit_price: Decimal


class PurchaseOrder(BaseModel):
    po_number: str
    vendor_name: str
    order_date: date
    lines: list[POLine]

    @model_validator(mode="after")
    def skus_are_unique(self) -> "PurchaseOrder":
        skus = [line.sku for line in self.lines]
        if len(skus) != len(set(skus)):
            raise ValueError("a PO cannot list the same SKU twice")
        return self


class GRNLine(BaseModel):
    sku: str
    quantity: Decimal


class GoodsReceipt(BaseModel):
    receipt_number: str
    po_number: str
    received_date: date
    lines: list[GRNLine]


class MatchDetail(BaseModel):
    """What one failing check saw. `sku` is empty for invoice-wide checks."""

    reason_code: ReasonCode
    sku: str | None = None
    expected: Decimal | None = None
    actual: Decimal | None = None


class MatchResult(BaseModel):
    outcome: Outcome
    reason_codes: list[ReasonCode]
    details: list[MatchDetail] = []
