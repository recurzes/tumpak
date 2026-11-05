import hashlib

from sqlalchemy import Engine, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models import Invoice, SourceDocument, Tenant
from app.storage import Storage

# shortcut: every file belongs to the seeded tenant, until login exists in branch 55.
DEMO_TENANT_NAME = "Demo Tenant"


def demo_tenant_id(session: Session) -> int:
    tenant_id = session.scalar(select(Tenant.id).where(Tenant.name == DEMO_TENANT_NAME))
    if tenant_id is None:
        raise RuntimeError(f"No tenant named {DEMO_TENANT_NAME!r}; run `make seed` first")
    return tenant_id


def ingest_pdf(
    engine: Engine, storage: Storage, data: bytes, source: str, sender: str | None = None
) -> tuple[int, bool]:
    """Stores the file and creates a queued invoice, once per file.

    Returns the invoice id, and whether it is new.
    """
    file_hash = hashlib.sha256(data).hexdigest()
    with Session(engine) as session, session.begin():
        tenant_id = demo_tenant_id(session)

        # Saved first so an invoice never exists without its file. A repeat rewrites the same bytes.
        storage_key = storage.save(tenant_id, file_hash, data)
        # The unique hash decides, so two uploads of one file at the same moment make one invoice.
        document_id = session.scalar(
            insert(SourceDocument)
            .values(
                tenant_id=tenant_id,
                file_hash=file_hash,
                storage_key=storage_key,
                source=source,
                sender=sender,
            )
            .on_conflict_do_nothing(index_elements=["tenant_id", "file_hash"])
            .returning(SourceDocument.id)
        )
        if document_id is None:
            existing = session.scalar(
                select(Invoice.id)
                .join(SourceDocument)
                .where(SourceDocument.tenant_id == tenant_id, SourceDocument.file_hash == file_hash)
            )
            return existing, False

        invoice = Invoice(tenant_id=tenant_id, source_document_id=document_id)
        session.add(invoice)
        session.flush()
        return invoice.id, True
