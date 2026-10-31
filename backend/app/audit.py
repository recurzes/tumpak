from typing import Any

from pydantic import TypeAdapter
from sqlalchemy.orm import Session

from app.models import AuditLog, Base, Invoice

_JSON = TypeAdapter(Any)


def write_audit(
    session: Session,
    actor: str,
    action: str,
    entity: Base,
    before: Any,
    after: Any,
) -> AuditLog:
    """Add an audit row to the caller's transaction.

    Never commits, so the row commits or rolls back with the change it records.
    """
    session.flush()
    invoice_id = entity.id if isinstance(entity, Invoice) else getattr(entity, "invoice_id", None)
    row = AuditLog(
        tenant_id=entity.tenant_id,
        invoice_id=invoice_id,
        actor=actor,
        action=action,
        entity_type=entity.__tablename__,
        entity_id=entity.id,
        # Decimals become strings, so money is never turned into a float.
        before=_JSON.dump_python(before, mode="json"),
        after=_JSON.dump_python(after, mode="json"),
    )
    session.add(row)
    return row
