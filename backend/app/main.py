from collections.abc import AsyncIterator, Awaitable, Callable, Iterator
from contextlib import asynccontextmanager
from datetime import date
from time import perf_counter
from typing import Annotated, Any
from uuid import uuid4

import sentry_sdk
import structlog
from arq import create_pool
from arq.connections import RedisSettings
from fastapi import FastAPI, Form, HTTPException, Query, Request, Response, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import create_engine

from app import auth, review
from app.auth import Admin, ApiKeyTenant, AuthUser, Reviewer
from app.config import Settings
from app.domain import DecisionAction, InvoiceStatus
from app.extraction import get_extractor
from app.imports import ImportRejected, import_purchase_orders, import_receipts
from app.ingest import ingest_pdf
from app.observability import setup
from app.storage import DiskStorage

MAX_UPLOAD_BYTES = 10 * 1024 * 1024
log = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    app.state.queue = await create_pool(RedisSettings.from_dsn(app.state.settings.redis_url))
    yield
    await app.state.queue.aclose()


settings = Settings()
# Before the app exists, so Sentry can hook into it.
setup(settings)
app = FastAPI(title="Tumpak", lifespan=lifespan)
app.state.settings = settings
app.state.extractor = get_extractor(app.state.settings)
# Pre-ping replaces connections Neon dropped while its compute was suspended.
app.state.engine = create_engine(app.state.settings.database_url, pool_pre_ping=True)
app.state.storage = DiskStorage(app.state.settings.storage_dir)
if settings.cors_origin:
    # Bearer tokens, not cookies, so no credentials mode.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.cors_origin],
        allow_methods=["*"],
        allow_headers=["Authorization", "Content-Type"],
    )


@app.middleware("http")
async def request_log(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    """One JSON line per request, and the same id on the response, the logs and in Sentry."""
    request_id = uuid4().hex
    started = perf_counter()
    # The path only: query strings and bodies stay out of the logs.
    fields = {"method": request.method, "path": request.url.path}
    with structlog.contextvars.bound_contextvars(request_id=request_id):
        sentry_sdk.set_tag("request_id", request_id)
        try:
            response = await call_next(request)
        except Exception as error:
            log.error("request_failed", **fields, error=type(error).__name__)
            raise
        ms = round((perf_counter() - started) * 1000)
        log.info("request", **fields, status=response.status_code, ms=ms)
    response.headers["X-Request-ID"] = request_id
    return response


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


class Credentials(BaseModel):
    email: str
    password: str


@app.post("/auth/login")
def login(body: Credentials, request: Request) -> dict[str, str]:
    state = request.app.state
    token = auth.login(state.engine, state.settings, body.email, body.password)
    return {"access_token": token, "token_type": "bearer"}


@app.get("/me")
def me(user: Reviewer) -> AuthUser:
    return user


class ApiKeyRequest(BaseModel):
    name: str = Field(min_length=1)


@app.post("/admin/api-keys", status_code=201)
def create_api_key(body: ApiKeyRequest, user: Admin, request: Request) -> dict[str, int | str]:
    return auth.create_api_key(request.app.state.engine, user.tenant_id, body.name)


async def _ingest(
    file: UploadFile,
    request: Request,
    response: Response,
    tenant_id: int,
    source: str,
    sender: str | None = None,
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
        ingest_pdf, state.engine, state.storage, tenant_id, data, source, sender
    )
    if created:
        await state.queue.enqueue_job("extract_invoice", invoice_id)
    response.status_code = 202 if created else 200
    return {"invoice_id": invoice_id}


@app.post("/invoices/upload")
async def upload_invoice(
    file: UploadFile, user: Reviewer, request: Request, response: Response
) -> dict[str, int]:
    return await _ingest(file, request, response, user.tenant_id, "upload")


@app.post("/ingest/email")
async def ingest_email(
    file: UploadFile,
    sender: Annotated[str, Form()],
    tenant_id: ApiKeyTenant,
    request: Request,
    response: Response,
    # Accepted so the workflow can send it; not stored until a screen needs it.
    subject: Annotated[str | None, Form()] = None,
) -> dict[str, int]:
    return await _ingest(file, request, response, tenant_id, "email", sender)


@app.post("/admin/imports/purchase-orders")
async def import_purchase_orders_csv(
    file: UploadFile, user: Admin, request: Request
) -> dict[str, int]:
    data = await _read_csv(file)
    rows = await run_in_threadpool(
        import_purchase_orders, request.app.state.engine, user.tenant_id, data
    )
    return {"imported_rows": rows}


@app.post("/admin/imports/receipts")
async def import_receipts_csv(file: UploadFile, user: Admin, request: Request) -> dict[str, int]:
    data = await _read_csv(file)
    state = request.app.state
    rows, waiting = await run_in_threadpool(import_receipts, state.engine, user.tenant_id, data)
    # The import has committed, so each re-match sees the new receipts.
    for invoice_id in waiting:
        await state.queue.enqueue_job("rematch_invoice", invoice_id)
    return {"imported_rows": rows, "rematches_queued": len(waiting)}


class Approval(BaseModel):
    version: int
    note: str | None = None


class Rejection(Approval):
    reason: str = Field(min_length=1)


@app.get("/invoices")
def list_invoices(
    request: Request,
    user: Reviewer,
    status: InvoiceStatus | None = None,
    cursor: str | None = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> dict[str, Any]:
    return review.list_invoices(request.app.state.engine, user.tenant_id, status, cursor, limit)


# Before /invoices/{invoice_id}, which would otherwise take "counts" as an id.
@app.get("/invoices/counts")
def count_invoices(request: Request, user: Reviewer) -> dict[str, int]:
    return review.count_by_status(request.app.state.engine, user.tenant_id)


@app.get("/invoices/{invoice_id}")
def get_invoice(invoice_id: int, user: Reviewer, request: Request) -> dict[str, Any]:
    return review.invoice_detail(request.app.state.engine, user.tenant_id, invoice_id)


@app.get("/invoices/{invoice_id}/document")
def get_invoice_document(invoice_id: int, user: Reviewer, request: Request) -> Response:
    state = request.app.state
    return Response(
        review.invoice_document(state.engine, state.storage, user.tenant_id, invoice_id),
        media_type="application/pdf",
    )


@app.get("/invoices/{invoice_id}/audit")
def get_invoice_audit(invoice_id: int, user: Reviewer, request: Request) -> list[dict[str, Any]]:
    return review.audit_trail(request.app.state.engine, user.tenant_id, invoice_id)


@app.post("/invoices/{invoice_id}/approve")
def approve_invoice(
    invoice_id: int, body: Approval, user: Reviewer, request: Request
) -> dict[str, Any]:
    return review.decide(
        request.app.state.engine, user, invoice_id, DecisionAction.APPROVE, body.version, body.note
    )


@app.post("/invoices/{invoice_id}/reject")
def reject_invoice(
    invoice_id: int, body: Rejection, user: Reviewer, request: Request
) -> dict[str, Any]:
    return review.decide(
        request.app.state.engine,
        user,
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


@app.get("/exports/approved.csv")
def export_approved(
    request: Request, user: Reviewer, start: DateFrom, end: DateTo
) -> StreamingResponse:
    rows = review.export_approved(request.app.state.engine, user.tenant_id, start, end)
    return _csv(rows, "approved.csv")


@app.get("/exports/audit.csv")
def export_audit(
    request: Request, user: Reviewer, start: DateFrom, end: DateTo
) -> StreamingResponse:
    rows = review.export_audit(request.app.state.engine, user.tenant_id, start, end)
    return _csv(rows, "audit.csv")
