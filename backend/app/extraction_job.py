from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from app import domain
from app.domain import InvoiceStatus, LlmUsage, ReasonCode
from app.extraction import Extractor
from app.extraction_validation import validate_extraction
from app.llm_extractor import ExtractionError
from app.models import Invoice, InvoiceLine, LlmCall, SourceDocument, Vendor
from app.pdf_text import read_pdf_text
from app.pii import strip_pii
from app.status import transition
from app.storage import Storage


def _normalise(name: str) -> str:
    return " ".join(name.casefold().split())


def resolve_vendor(session: Session, tenant_id: int, name: str) -> int | None:
    wanted = _normalise(name)
    # shortcut: loads every vendor of the tenant, fine for hundreds; use a SQL match past that.
    for vendor in session.scalars(select(Vendor).where(Vendor.tenant_id == tenant_id)):
        if wanted in {_normalise(known) for known in [vendor.name, *vendor.aliases]}:
            return vendor.id
    return None


def _save(session: Session, invoice: Invoice, read: domain.Invoice) -> None:
    transition(invoice, InvoiceStatus.EXTRACTED)
    vendor_id = resolve_vendor(session, invoice.tenant_id, read.vendor_name)
    original_id = vendor_id and session.scalar(
        select(Invoice.id).where(
            Invoice.tenant_id == invoice.tenant_id,
            Invoice.vendor_id == vendor_id,
            Invoice.invoice_number == read.invoice_number,
            Invoice.status != InvoiceStatus.DUPLICATE,
        )
    )
    if original_id:
        # Before the fields are set, so the row never collides with the original's unique index.
        invoice.duplicate_of_id = original_id
        transition(
            invoice,
            InvoiceStatus.DUPLICATE,
            reason_code=ReasonCode.DUPLICATE,
            duplicate_of_id=original_id,
        )

    invoice.vendor_id = vendor_id
    invoice.invoice_number = read.invoice_number
    invoice.po_number = read.po_number
    invoice.invoice_date = read.invoice_date
    invoice.subtotal = read.subtotal
    invoice.tax = read.tax
    invoice.total = read.total
    session.add_all(
        InvoiceLine(invoice_id=invoice.id, line_number=number, **line.model_dump())
        for number, line in enumerate(read.lines, start=1)
    )
    if vendor_id is None:
        # The read name has no column, so the audit row is the only place a reviewer can see it.
        transition(
            invoice,
            InvoiceStatus.EXCEPTION,
            reason_code=ReasonCode.VENDOR_UNKNOWN,
            vendor_name=read.vendor_name,
        )


def _record_call(engine: Engine, tenant_id: int, invoice_id: int, usage: LlmUsage) -> None:
    # Its own transaction: the money is spent even if everything after this fails.
    with Session(engine) as session, session.begin():
        session.add(LlmCall(tenant_id=tenant_id, invoice_id=invoice_id, **usage.model_dump()))


def run_extraction(engine: Engine, storage: Storage, extractor: Extractor, invoice_id: int) -> str:
    """Reads one invoice and returns its final status. Safe to run twice.

    Raises on errors worth retrying. A misreading isn't retried, since the same text usually
    gives the same misreading and each retry costs money.
    """
    with Session(engine) as session, session.begin():
        invoice = session.get(Invoice, invoice_id, with_for_update=True)
        if invoice.status == InvoiceStatus.QUEUED:
            transition(invoice, InvoiceStatus.PROCESSING)
        elif invoice.status != InvoiceStatus.PROCESSING:
            return invoice.status
        tenant_id = invoice.tenant_id
        storage_key = session.get(SourceDocument, invoice.source_document_id).storage_key

    # PII goes before the text reaches the extractor.
    text = strip_pii(read_pdf_text(storage.read(storage_key)))
    try:
        draft = extractor.extract(text)
    except ExtractionError as error:
        if error.usage:
            _record_call(engine, tenant_id, invoice_id, error.usage)
        raise
    _record_call(engine, tenant_id, invoice_id, draft.usage)
    result = validate_extraction(draft.text)

    with Session(engine) as session, session.begin():
        invoice = session.get(Invoice, invoice_id, with_for_update=True)
        if invoice.status != InvoiceStatus.PROCESSING:
            return invoice.status
        if result.invoice is None:
            transition(
                invoice,
                InvoiceStatus.EXTRACTION_FAILED,
                reason_code=result.reason_code,
                failures=result.failures,
            )
        else:
            _save(session, invoice, result.invoice)
        return invoice.status


def mark_failed(engine: Engine, invoice_id: int, error: str) -> str:
    """Ends an invoice whose retries ran out. `error` must not hold invoice content."""
    with Session(engine) as session, session.begin():
        invoice = session.get(Invoice, invoice_id, with_for_update=True)
        if invoice.status == InvoiceStatus.QUEUED:
            transition(invoice, InvoiceStatus.PROCESSING)
        if invoice.status == InvoiceStatus.PROCESSING:
            transition(invoice, InvoiceStatus.EXTRACTION_FAILED, error=error)
        return invoice.status
