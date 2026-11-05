import secrets
from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager
from datetime import date
from typing import Annotated, Any

from arq import create_pool
from arq.connections import RedisSettings
from fastapi import (
    Depends,
    FastAPI,
    Form,
    Header,
    HTTPException,
    Query,
    Request,
    Response,
    UploadFile,
)
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import create_engine

from app import review
from app.config import Settings
from app.domain import DecisionAction, InvoiceStatus
from app.extraction import get_extractor
from app.imports import ImportRejected, import_purchase_orders, import_receipts
from app.ingest import ingest_pdf
from app.storage import DiskStorage

MAX_UPLOAD_BYTES = 10 * 1024 * 1024


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    app.state.queue = await create_pool(RedisSettings.from_dsn(app.state.settings.redis_url))
    yield
    await app.state.queue.aclose()


app = FastAPI(title="Tumpak", lifespan=lifespan)
app.state.settings = Settings()
app.state.extractor = get_extractor(app.state.settings)
app.state.engine = create_engine(app.state.settings.database_url)
app.state.storage = DiskStorage(app.state.settings.storage_dir)


def localhost_only(request: Request) -> None:
    # Temporary until branch 56. Only holds while nothing proxies to the API from this machine.
    if request.client is None or request.client.host not in {"127.0.0.1", "::1"}:
        raise HTTPException(403, "Only reachable from localhost")


def email_secret(request: Request, x_ingest_secret: Annotated[str, Header()] = "") -> None:
    # Temporary until branch 58 replaces it with an API key. Unset secret means nobody gets in.
    expected = request.app.state.settings.ingest_email_secret
    if not expected or not secrets.compare_digest(x_ingest_secret.encode(), expected.encode()):
        raise HTTPException(401, "Missing or wrong X-Ingest-Secret header")


@app.exception_handler(ImportRejected)
async def import_rejected(request: Request, error: ImportRejected) -> JSONResponse:
    return JSONResponse({"errors": error.errors}, status_code=422)


async def _read_csv(file: UploadFile) -> bytes:
    data = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "CSV is larger than 10 MB")
    return data


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok"}


async def _ingest(
    file: UploadFile, request: Request, response: Response, source: str, sender: str | None = None
) -> dict[str, int]:
    """Shared by upload and email, so both check and dedupe a PDF the same way."""
    data = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "PDF is larger than 10 MB")
    # The bytes decide, never the filename or content type the client sent.
    if not data.startswith(b"%PDF-"):
        raise HTTPException(415, "Only PDF files are accepted")

    state = request.app.state
    invoice_id, created = await run_in_threadpool(
        ingest_pdf, state.engine, state.storage, data, source, sender
    )
    if created:
        await state.queue.enqueue_job("extract_invoice", invoice_id)
    response.status_code = 202 if created else 200
    return {"invoice_id": invoice_id}


@app.post("/invoices/upload", dependencies=[Depends(localhost_only)])
async def upload_invoice(file: UploadFile, request: Request, response: Response) -> dict[str, int]:
    return await _ingest(file, request, response, "upload")


@app.post("/ingest/email", dependencies=[Depends(email_secret)])
async def ingest_email(
    file: UploadFile,
    sender: Annotated[str, Form()],
    request: Request,
    response: Response,
    # Accepted so the workflow can send it; not stored until a screen needs it.
    subject: Annotated[str | None, Form()] = None,
) -> dict[str, int]:
    return await _ingest(file, request, response, "email", sender)


@app.post("/admin/imports/purchase-orders", dependencies=[Depends(localhost_only)])
async def import_purchase_orders_csv(file: UploadFile, request: Request) -> dict[str, int]:
    data = await _read_csv(file)
    rows = await run_in_threadpool(import_purchase_orders, request.app.state.engine, data)
    return {"imported_rows": rows}


@app.post("/admin/imports/receipts", dependencies=[Depends(localhost_only)])
async def import_receipts_csv(file: UploadFile, request: Request) -> dict[str, int]:
    data = await _read_csv(file)
    state = request.app.state
    rows, waiting = await run_in_threadpool(import_receipts, state.engine, data)
    # The import has committed, so each re-match sees the new receipts.
    for invoice_id in waiting:
        await state.queue.enqueue_job("rematch_invoice", invoice_id)
    return {"imported_rows": rows, "rematches_queued": len(waiting)}


class Approval(BaseModel):
    version: int
    note: str | None = None


class Rejection(Approval):
    reason: str = Field(min_length=1)


@app.get("/invoices", dependencies=[Depends(localhost_only)])
def list_invoices(
    request: Request,
    status: InvoiceStatus | None = None,
    cursor: str | None = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> dict[str, Any]:
    return review.list_invoices(request.app.state.engine, status, cursor, limit)


@app.get("/invoices/{invoice_id}", dependencies=[Depends(localhost_only)])
def get_invoice(invoice_id: int, request: Request) -> dict[str, Any]:
    return review.invoice_detail(request.app.state.engine, invoice_id)


@app.get("/invoices/{invoice_id}/document", dependencies=[Depends(localhost_only)])
def get_invoice_document(invoice_id: int, request: Request) -> Response:
    state = request.app.state
    return Response(
        review.invoice_document(state.engine, state.storage, invoice_id),
        media_type="application/pdf",
    )


@app.get("/invoices/{invoice_id}/audit", dependencies=[Depends(localhost_only)])
def get_invoice_audit(invoice_id: int, request: Request) -> list[dict[str, Any]]:
    return review.audit_trail(request.app.state.engine, invoice_id)


@app.post("/invoices/{invoice_id}/approve", dependencies=[Depends(localhost_only)])
def approve_invoice(invoice_id: int, body: Approval, request: Request) -> dict[str, Any]:
    return review.decide(
        request.app.state.engine, invoice_id, DecisionAction.APPROVE, body.version, body.note
    )


@app.post("/invoices/{invoice_id}/reject", dependencies=[Depends(localhost_only)])
def reject_invoice(invoice_id: int, body: Rejection, request: Request) -> dict[str, Any]:
    return review.decide(
        request.app.state.engine,
        invoice_id,
        DecisionAction.REJECT,
        body.version,
        body.note,
        body.reason,
    )


def _csv(rows: Iterator[str], filename: str) -> StreamingResponse:
    return StreamingResponse(
        rows,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


DateFrom = Annotated[date, Query(alias="from")]
DateTo = Annotated[date, Query(alias="to")]


@app.get("/exports/approved.csv", dependencies=[Depends(localhost_only)])
def export_approved(request: Request, start: DateFrom, end: DateTo) -> StreamingResponse:
    return _csv(review.export_approved(request.app.state.engine, start, end), "approved.csv")


@app.get("/exports/audit.csv", dependencies=[Depends(localhost_only)])
def export_audit(request: Request, start: DateFrom, end: DateTo) -> StreamingResponse:
    return _csv(review.export_audit(request.app.state.engine, start, end), "audit.csv")
