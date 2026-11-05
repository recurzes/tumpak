from collections import defaultdict

from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from app import domain
from app.audit import write_audit
from app.domain import DecisionAction, InvoiceStatus, Outcome, Tolerances
from app.matching import match_invoice
from app.models import (
    Decision,
    GoodsReceipt,
    GRNLine,
    Invoice,
    InvoiceLine,
    MatchResult,
    POLine,
    PurchaseOrder,
    Vendor,
)
from app.status import transition

# Only these get matched: freshly read invoices, and waiting ones once a receipt comes in.
MATCHABLE = {InvoiceStatus.EXTRACTED, InvoiceStatus.AWAITING_RECEIPT}

STATUS_FOR = {
    Outcome.CLEAN: InvoiceStatus.APPROVED,
    Outcome.EXCEPTION: InvoiceStatus.EXCEPTION,
    Outcome.AWAITING_RECEIPT: InvoiceStatus.AWAITING_RECEIPT,
}


def _vendor_name(session: Session, vendor_id: int) -> str:
    return session.get(Vendor, vendor_id).name


def _load_invoice(session: Session, invoice: Invoice) -> domain.Invoice:
    lines = session.scalars(
        select(InvoiceLine)
        .where(InvoiceLine.invoice_id == invoice.id)
        .order_by(InvoiceLine.line_number)
    )
    return domain.Invoice(
        invoice_number=invoice.invoice_number,
        vendor_name=_vendor_name(session, invoice.vendor_id),
        po_number=invoice.po_number,
        invoice_date=invoice.invoice_date,
        subtotal=invoice.subtotal,
        tax=invoice.tax,
        total=invoice.total,
        lines=[domain.InvoiceLine.model_validate(line, from_attributes=True) for line in lines],
    )


def _load_po(
    session: Session, tenant_id: int, po_number: str | None
) -> tuple[domain.PurchaseOrder | None, list[domain.GoodsReceipt]]:
    po = po_number and session.scalar(
        select(PurchaseOrder).where(
            PurchaseOrder.tenant_id == tenant_id, PurchaseOrder.po_number == po_number
        )
    )
    if not po:
        return None, []

    lines = session.scalars(
        select(POLine).where(POLine.purchase_order_id == po.id).order_by(POLine.line_number)
    )
    purchase_order = domain.PurchaseOrder(
        po_number=po.po_number,
        vendor_name=_vendor_name(session, po.vendor_id),
        order_date=po.order_date,
        lines=[domain.POLine.model_validate(line, from_attributes=True) for line in lines],
    )

    receipts: dict[int, domain.GoodsReceipt] = {}
    received_lines = defaultdict(list)
    rows = session.execute(
        select(GoodsReceipt, POLine.sku, GRNLine.quantity)
        .join(GRNLine, GRNLine.goods_receipt_id == GoodsReceipt.id)
        .join(POLine, POLine.id == GRNLine.po_line_id)
        .where(GoodsReceipt.purchase_order_id == po.id)
        .order_by(GoodsReceipt.id)
    )
    for receipt, sku, quantity in rows:
        received_lines[receipt.id].append(domain.GRNLine(sku=sku, quantity=quantity))
        receipts[receipt.id] = receipt
    return purchase_order, [
        domain.GoodsReceipt(
            receipt_number=receipt.receipt_number,
            po_number=po.po_number,
            received_date=receipt.received_date,
            lines=received_lines[receipt_id],
        )
        for receipt_id, receipt in receipts.items()
    ]


def run_match(engine: Engine, invoice_id: int) -> str:
    """Matches one invoice and returns its status. Safe to run twice.

    The match result, status change, system approval and audit rows commit together.
    """
    with Session(engine) as session, session.begin():
        invoice = session.get(Invoice, invoice_id, with_for_update=True)
        if invoice.status not in MATCHABLE:
            return invoice.status

        po, receipts = _load_po(session, invoice.tenant_id, invoice.po_number)
        tolerances = Tolerances()
        result = match_invoice(_load_invoice(session, invoice), po, receipts, tolerances)

        # A new row per run; the latest one counts.
        match_result = MatchResult(
            tenant_id=invoice.tenant_id,
            invoice_id=invoice.id,
            outcome=result.outcome,
            reason_codes=result.reason_codes,
            details=[detail.model_dump(mode="json") for detail in result.details],
            rules=tolerances.model_dump(mode="json"),
        )
        session.add(match_result)
        write_audit(
            session,
            "system",
            "matched",
            match_result,
            None,
            {"outcome": result.outcome, "reason_codes": result.reason_codes},
        )

        status = STATUS_FOR[result.outcome]
        # A re-match that still finds no receipt leaves the invoice waiting, with no status change.
        if status != invoice.status:
            transition(
                invoice,
                status,
                match_result_id=match_result.id,
                reason_codes=result.reason_codes,
            )
        if result.outcome == Outcome.CLEAN:
            decision = Decision(
                tenant_id=invoice.tenant_id,
                invoice_id=invoice.id,
                decided_by_user_id=None,
                action=DecisionAction.APPROVE,
                note="Matched PO and receipts within tolerance",
            )
            session.add(decision)
            write_audit(session, "system", "decided", decision, None, {"action": decision.action})
        return invoice.status
