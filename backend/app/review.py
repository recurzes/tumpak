"""What the review screen and finance read and do: the queue, one invoice, decisions, exports."""

import csv
import json
from collections.abc import Iterator
from datetime import UTC, date, datetime, time, timedelta, timezone
from typing import Any

from fastapi import HTTPException
from pydantic import TypeAdapter
from sqlalchemy import Engine, Select, func, select, tuple_, update
from sqlalchemy.dialects.postgresql import distinct_on
from sqlalchemy.orm import Session

from app.audit import write_audit
from app.auth import AuthUser
from app.domain import DecisionAction, InvoiceStatus
from app.match_job import _load_po
from app.models import (
    AuditLog,
    Base,
    Decision,
    Invoice,
    InvoiceLine,
    MatchResult,
    SourceDocument,
    Vendor,
)
from app.status import transition
from app.storage import Storage

# Decimals become strings, so money is never turned into a float on the way out.
_JSON = TypeAdapter(Any)
_EPOCH = datetime(1970, 1, 1, tzinfo=UTC)
# The client is in the Philippines, which has no daylight saving.
MANILA = timezone(timedelta(hours=8))
STATUS_FOR = {
    DecisionAction.APPROVE: InvoiceStatus.APPROVED,
    DecisionAction.REJECT: InvoiceStatus.REJECTED,
}


def _row(obj: Base) -> dict[str, Any]:
    return {column.key: getattr(obj, column.key) for column in obj.__table__.columns}


def _get(session: Session, tenant_id: int, invoice_id: int) -> Invoice:
    invoice = session.get(Invoice, invoice_id)
    # Another tenant's invoice is "not found" too, so ids can't be probed.
    if invoice is None or invoice.tenant_id != tenant_id:
        raise HTTPException(404, "Invoice not found")
    return invoice


def _reason_codes(session: Session, invoice_ids: list[int]) -> dict[int, list[str]]:
    """The latest match result's codes; without one, the latest reason in the audit trail.

    The audit trail is the only place unknown-vendor, duplicate and unreadable invoices
    record their reason, since they never reach matching.
    """
    codes = dict(
        session.execute(
            select(MatchResult.invoice_id, MatchResult.reason_codes)
            .where(MatchResult.invoice_id.in_(invoice_ids))
            .order_by(MatchResult.invoice_id, MatchResult.id.desc())
            .ext(distinct_on(MatchResult.invoice_id))
        ).all()
    )
    unmatched = [invoice_id for invoice_id in invoice_ids if invoice_id not in codes]
    if unmatched:
        rows = session.execute(
            select(AuditLog.invoice_id, AuditLog.after["reason_code"].astext)
            .where(AuditLog.invoice_id.in_(unmatched), AuditLog.after.has_key("reason_code"))
            .order_by(AuditLog.invoice_id, AuditLog.id.desc())
            .ext(distinct_on(AuditLog.invoice_id))
        )
        codes.update({invoice_id: [code] for invoice_id, code in rows})
    return {invoice_id: codes.get(invoice_id, []) for invoice_id in invoice_ids}


def _summary(invoice: Invoice, vendor_name: str | None, reason_codes: list[str]) -> dict:
    return {**_row(invoice), "vendor_name": vendor_name, "reason_codes": reason_codes}


def _cursor(invoice: Invoice) -> str:
    # Whole microseconds, so the cursor survives a URL without encoding and loses no precision.
    return f"{(invoice.created_at - _EPOCH) // timedelta(microseconds=1)}_{invoice.id}"


def _parse_cursor(cursor: str) -> tuple[datetime, int]:
    try:
        micros, invoice_id = (int(part) for part in cursor.split("_"))
    except ValueError:
        raise HTTPException(422, "Bad cursor") from None
    return _EPOCH + timedelta(microseconds=micros), invoice_id


def list_invoices(
    engine: Engine, tenant_id: int, status: InvoiceStatus | None, cursor: str | None, limit: int
) -> dict[str, Any]:
    """Newest first. `next_cursor` is None on the last page."""
    query = (
        select(Invoice, Vendor.name)
        .outerjoin(Vendor, Vendor.id == Invoice.vendor_id)
        .where(Invoice.tenant_id == tenant_id)
        # Rows created in one transaction share created_at, so id breaks the tie.
        .order_by(Invoice.created_at.desc(), Invoice.id.desc())
        .limit(limit + 1)
    )
    if status:
        query = query.where(Invoice.status == status)
    if cursor:
        query = query.where(tuple_(Invoice.created_at, Invoice.id) < _parse_cursor(cursor))

    with Session(engine) as session:
        rows = session.execute(query).all()
        page = rows[:limit]
        codes = _reason_codes(session, [invoice.id for invoice, _ in page])
        return _JSON.dump_python(
            {
                "items": [_summary(invoice, name, codes[invoice.id]) for invoice, name in page],
                "next_cursor": _cursor(page[-1][0]) if len(rows) > limit else None,
            },
            mode="json",
        )


def count_by_status(engine: Engine, tenant_id: int) -> dict[str, int]:
    """Invoices per status; a status with none is left out."""
    with Session(engine) as session:
        rows = session.execute(
            select(Invoice.status, func.count())
            .where(Invoice.tenant_id == tenant_id)
            .group_by(Invoice.status)
        )
        return dict(rows.all())


def invoice_detail(engine: Engine, tenant_id: int, invoice_id: int) -> dict[str, Any]:
    """Everything the review screen needs for one invoice, including `version`."""
    with Session(engine) as session:
        invoice = _get(session, tenant_id, invoice_id)
        vendor = invoice.vendor_id and session.get(Vendor, invoice.vendor_id)
        lines = session.scalars(
            select(InvoiceLine)
            .where(InvoiceLine.invoice_id == invoice.id)
            .order_by(InvoiceLine.line_number)
        )
        purchase_order, receipts = _load_po(session, invoice.tenant_id, invoice.po_number)
        match_result = session.scalar(
            select(MatchResult)
            .where(MatchResult.invoice_id == invoice.id)
            .order_by(MatchResult.id.desc())
            .limit(1)
        )
        decision = session.scalar(
            select(Decision)
            .where(Decision.invoice_id == invoice.id)
            .order_by(Decision.id.desc())
            .limit(1)
        )
        return _JSON.dump_python(
            {
                **_summary(
                    invoice,
                    vendor and vendor.name,
                    _reason_codes(session, [invoice.id])[invoice.id],
                ),
                "lines": [_row(line) for line in lines],
                "purchase_order": purchase_order,
                "receipts": receipts,
                "match_result": match_result and _row(match_result),
                "decision": decision and _row(decision),
            },
            mode="json",
        )


def invoice_document(engine: Engine, storage: Storage, tenant_id: int, invoice_id: int) -> bytes:
    with Session(engine) as session:
        key = session.scalar(
            select(SourceDocument.storage_key)
            .join(Invoice, Invoice.source_document_id == SourceDocument.id)
            .where(Invoice.id == invoice_id, Invoice.tenant_id == tenant_id)
        )
    if key is None:
        raise HTTPException(404, "Invoice not found")
    return storage.read(key)


def decide(
    engine: Engine,
    user: AuthUser,
    invoice_id: int,
    action: DecisionAction,
    version: int,
    note: str | None,
    reason: str | None = None,
) -> dict[str, Any]:
    """Approves or rejects an `exception` invoice, once. 409 if it changed since it was read.

    The decision, status change and audit rows commit together.
    """
    with Session(engine) as session, session.begin():
        # One conditional UPDATE: of two people deciding at once, the second matches no row.
        invoice = session.scalar(
            update(Invoice)
            .where(
                Invoice.id == invoice_id,
                Invoice.tenant_id == user.tenant_id,
                Invoice.version == version,
                Invoice.status == InvoiceStatus.EXCEPTION,
            )
            .values(version=Invoice.version + 1)
            .returning(Invoice)
        )
        if invoice is None:
            _get(session, user.tenant_id, invoice_id)
            raise HTTPException(409, "Invoice was changed or decided by someone else; reload it")

        transition(invoice, STATUS_FOR[action], actor=user.email)
        decision = Decision(
            tenant_id=invoice.tenant_id,
            invoice_id=invoice.id,
            decided_by_user_id=user.id,
            action=action,
            note=note,
            reason=reason,
        )
        session.add(decision)
        after = {"action": action, "note": note, "reason": reason}
        write_audit(session, user.email, "decided", decision, None, after)
        return {"id": invoice.id, "status": invoice.status, "version": invoice.version}


def audit_trail(engine: Engine, tenant_id: int, invoice_id: int) -> list[dict[str, Any]]:
    """Every event for one invoice, oldest first."""
    with Session(engine) as session:
        _get(session, tenant_id, invoice_id)
        rows = session.scalars(
            select(AuditLog).where(AuditLog.invoice_id == invoice_id).order_by(AuditLog.id)
        )
        return _JSON.dump_python([_row(row) for row in rows], mode="json")


def _between(column: Any, start: date, end: date) -> list:
    """Manila calendar days, both ends included."""
    return [
        column >= datetime.combine(start, time.min, MANILA),
        column < datetime.combine(end + timedelta(days=1), time.min, MANILA),
    ]


def _cell(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, datetime):
        return value.astimezone(MANILA).strftime("%Y-%m-%d %H:%M:%S")
    if isinstance(value, dict | list):
        return json.dumps(value)
    # Text read from supplier documents could be a formula, so Excel must see it as text.
    if isinstance(value, str) and value.startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + value
    return str(value)


class _Echo:
    """csv.writer returns what `write` returns, so each row comes back as a string."""

    def write(self, line: str) -> str:
        return line


def _stream_csv(engine: Engine, query: Select, header: list[str]) -> Iterator[str]:
    writer = csv.writer(_Echo())
    # The BOM makes Excel read UTF-8, so names like "Peñaranda" survive.
    yield "﻿" + writer.writerow(header)
    with Session(engine) as session:
        for row in session.execute(query.execution_options(yield_per=500)):
            yield writer.writerow([_cell(value) for value in row])


APPROVED_HEADER = [
    "invoice_id",
    "vendor",
    "invoice_number",
    "invoice_date",
    "po_number",
    "subtotal",
    "tax",
    "total",
    "approved_at",
]
AUDIT_HEADER = [
    "id",
    "created_at",
    "invoice_id",
    "actor",
    "action",
    "entity_type",
    "entity_id",
    "before",
    "after",
]


def export_approved(engine: Engine, tenant_id: int, start: date, end: date) -> Iterator[str]:
    """Invoices approved in the range. `approved` is final, so its status time is the approval."""
    return _stream_csv(
        engine,
        select(
            Invoice.id,
            Vendor.name,
            Invoice.invoice_number,
            Invoice.invoice_date,
            Invoice.po_number,
            Invoice.subtotal,
            Invoice.tax,
            Invoice.total,
            Invoice.status_changed_at,
        )
        .outerjoin(Vendor, Vendor.id == Invoice.vendor_id)
        .where(
            Invoice.tenant_id == tenant_id,
            Invoice.status == InvoiceStatus.APPROVED,
            *_between(Invoice.status_changed_at, start, end),
        )
        .order_by(Invoice.status_changed_at, Invoice.id),
        APPROVED_HEADER,
    )


def export_audit(engine: Engine, tenant_id: int, start: date, end: date) -> Iterator[str]:
    return _stream_csv(
        engine,
        select(
            AuditLog.id,
            AuditLog.created_at,
            AuditLog.invoice_id,
            AuditLog.actor,
            AuditLog.action,
            AuditLog.entity_type,
            AuditLog.entity_id,
            AuditLog.before,
            AuditLog.after,
        )
        .where(AuditLog.tenant_id == tenant_id, *_between(AuditLog.created_at, start, end))
        .order_by(AuditLog.id),
        AUDIT_HEADER,
    )
