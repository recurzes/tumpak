import pymupdf
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import AuthUser, create_token
from app.ingest import DEMO_TENANT_NAME
from app.main import app
from app.models import Invoice, SourceDocument, Tenant, User, Vendor
from scripts.create_user import create_user

PASSWORD = "correct horse battery"


def make_tenant(session: Session, name: str = "Acme") -> Tenant:
    tenant = Tenant(name=name)
    session.add(tenant)
    session.flush()
    return tenant


def demo_tenant(session: Session) -> Tenant:
    """The tenant `seed` fills, created if missing, so fixtures and seed can run in any order."""
    tenant = session.scalar(select(Tenant).where(Tenant.name == DEMO_TENANT_NAME))
    return tenant or make_tenant(session, DEMO_TENANT_NAME)


def make_user(
    session: Session, tenant: Tenant, role: str = "reviewer", email: str | None = None
) -> User:
    email = email or f"{role}-{tenant.id}@example.com"
    return create_user(session, tenant.name, email, PASSWORD, role)


def auth_header(user: User) -> dict[str, str]:
    claims = AuthUser(id=user.id, email=user.email, role=user.role, tenant_id=user.tenant_id)
    return {"Authorization": f"Bearer {create_token(claims, app.state.settings)}"}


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
