import asyncio

import pytest
import sentry_sdk
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel
from sentry_sdk.transport import Transport
from sqlalchemy.orm import Session
from structlog.contextvars import merge_contextvars
from structlog.testing import capture_logs

from app.extraction import FakeExtractor
from app.main import app
from app.observability import SENTRY_OPTIONS, scrub
from app.worker import extract_invoice
from tests.factories import auth_header, demo_tenant, make_pdf, make_user
from tests.test_failure_drills import VENDOR_NAME, queue, storage, tenant_id  # noqa: F401

# What FakeExtractor reads: the vendor, the line amount and the total.
TOTAL = "1120.00"
CLIENT_DATA = [VENDOR_NAME, "1000.00", TOTAL]


def test_request_id_is_on_the_response_and_the_log_line():
    with capture_logs([merge_contextvars]) as logs:
        response = TestClient(app).get("/healthz")

    request_id = response.headers["X-Request-ID"]
    assert logs == [
        {
            "event": "request",
            "method": "GET",
            "path": "/healthz",
            "status": 200,
            "ms": logs[0]["ms"],
            "request_id": request_id,
            "log_level": "info",
        }
    ]


def test_logs_never_contain_amounts_or_vendor_names(engine, storage, tenant_id, queue):  # noqa: F811
    with Session(engine) as session, session.begin():
        client = TestClient(app, headers=auth_header(make_user(session, demo_tenant(session))))

    with capture_logs() as logs:
        upload = client.post(
            "/invoices/upload",
            files={"file": ("a.pdf", make_pdf("Invoice. " * 20), "application/pdf")},
        )
        invoice_id = upload.json()["invoice_id"]
        ctx = {"engine": engine, "storage": storage, "extractor": FakeExtractor(), "job_try": 1}
        asyncio.run(extract_invoice(ctx, invoice_id))
        detail = client.get(f"/invoices/{invoice_id}")
        client.get("/invoices")

    assert VENDOR_NAME in detail.text  # the data really went through
    assert len(logs) == 4
    assert not [value for value in CLIENT_DATA if value in str(logs)]


class CapturedTransport(Transport):
    def __init__(self, options=None) -> None:
        super().__init__(options)
        self.sent: list[bytes] = []

    def capture_envelope(self, envelope) -> None:
        self.sent.append(envelope.serialize())


@pytest.fixture
def sentry() -> CapturedTransport:
    transport = CapturedTransport()
    sentry_sdk.init(
        dsn="https://key@sentry.invalid/1", transport=transport, before_send=scrub, **SENTRY_OPTIONS
    )
    yield transport
    sentry_sdk.get_client().close()
    sentry_sdk.get_global_scope().set_client(None)


class Body(BaseModel):
    vendor: str
    total: str


def test_sentry_gets_the_error_but_no_body_locals_or_message(sentry):
    broken = FastAPI()

    @broken.post("/boom")
    def boom(body: Body) -> None:
        total = body.total  # a local variable Sentry would otherwise send
        raise ValueError(f"{body.vendor} billed {total}")

    response = TestClient(broken, raise_server_exceptions=False).post(
        "/boom", json={"vendor": VENDOR_NAME, "total": TOTAL}
    )
    sentry_sdk.flush()

    assert response.status_code == 500
    sent = b"".join(sentry.sent)
    assert b"ValueError" in sent
    # Source lines around each frame still go, so client data must never be in the code itself.
    assert not [value for value in CLIENT_DATA if value.encode() in sent]
