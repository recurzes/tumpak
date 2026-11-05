import pymupdf
from sqlalchemy.orm import Session

from app.models import Invoice, SourceDocument, Tenant, Vendor


def make_tenant(session: Session, name: str = "Acme") -> Tenant:
    tenant = Tenant(name=name)
    session.add(tenant)
    session.flush()
    return tenant


def make_vendor(session: Session, tenant: Tenant, name: str = "Bagong Araw Trading") -> Vendor:
    vendor = Vendor(tenant_id=tenant.id, name=name)
    session.add(vendor)
    session.flush()
    return vendor


def make_invoice(session: Session, tenant: Tenant, file_hash: str, **fields) -> Invoice:
    document = SourceDocument(
        tenant_id=tenant.id, file_hash=file_hash, storage_key=file_hash, source="upload"
    )
    session.add(document)
    session.flush()
    invoice = Invoice(tenant_id=tenant.id, source_document_id=document.id, **fields)
    session.add(invoice)
    session.flush()
    return invoice


def make_pdf(text: str) -> bytes:
    """A digital PDF holding `text`. Over 100 characters of text skips OCR."""
    with pymupdf.open() as document:
        page = document.new_page()
        page.insert_textbox(page.rect + (36, 36, -36, -36), text)
        return document.tobytes()
