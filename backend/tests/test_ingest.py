from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.ingest import DEMO_TENANT_NAME, ingest_pdf
from app.main import MAX_UPLOAD_BYTES, app
from app.models import Invoice, SourceDocument
from app.storage import DiskStorage
from tests.factories import make_pdf, make_tenant

LOCALHOST = ("127.0.0.1", 50000)


class FakeQueue:
    def __init__(self) -> None:
        self.jobs: list[tuple] = []

    async def enqueue_job(self, name: str, *args) -> None:
        self.jobs.append((name, *args))


@pytest.fixture
def storage(engine, tmp_path) -> DiskStorage:
    with Session(engine) as session:
        make_tenant(session, DEMO_TENANT_NAME)
        session.commit()
    return DiskStorage(tmp_path)


@pytest.fixture
def queue(engine, storage, monkeypatch) -> FakeQueue:
    queue = FakeQueue()
    # raising=False: monkeypatch's undo deletes State attributes, so a later test finds none.
    monkeypatch.setattr(app.state, "engine", engine, raising=False)
    monkeypatch.setattr(app.state, "storage", storage, raising=False)
    monkeypatch.setattr(app.state, "queue", queue, raising=False)
    return queue


def _upload(data: bytes, client: tuple[str, int] = LOCALHOST, name: str = "invoice.pdf"):
    return TestClient(app, client=client).post(
        "/invoices/upload", files={"file": (name, data, "application/pdf")}
    )


def test_same_pdf_twice_creates_one_invoice_and_one_job(engine, storage, queue):
    pdf = make_pdf("Invoice INV-0001 " * 10)

    first = _upload(pdf)
    second = _upload(pdf, name="renamed.pdf")

    assert first.status_code == 202
    assert second.status_code == 200
    invoice_id = first.json()["invoice_id"]
    assert second.json() == {"invoice_id": invoice_id}
    assert queue.jobs == [("extract_invoice", invoice_id)]
    with Session(engine) as session:
        invoice = session.scalars(select(Invoice)).one()
        assert invoice.status == "queued"
        document = session.get(SourceDocument, invoice.source_document_id)
        assert document.source == "upload"
        assert storage.read(document.storage_key) == pdf


def test_simultaneous_uploads_of_one_file_create_one_invoice(engine, storage):
    pdf = make_pdf("Invoice INV-0002 " * 10)

    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(lambda _: ingest_pdf(engine, storage, pdf, "upload"), range(4)))

    assert len({invoice_id for invoice_id, _ in results}) == 1
    assert [created for _, created in results].count(True) == 1
    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(Invoice)) == 1


def test_a_file_that_only_claims_to_be_a_pdf_is_rejected():
    response = _upload(b"MZ\x90\x00 not a pdf at all")

    assert response.status_code == 415


def test_a_pdf_over_10_mb_is_rejected():
    response = _upload(b"%PDF-1.7\n" + b"0" * MAX_UPLOAD_BYTES)

    assert response.status_code == 413


def test_upload_is_refused_from_other_machines():
    response = _upload(make_pdf("Invoice " * 20), client=("203.0.113.5", 50000))

    assert response.status_code == 403


SECRET = "test-secret"


@pytest.fixture
def email_secret(monkeypatch) -> str:
    monkeypatch.setattr(app.state.settings, "ingest_email_secret", SECRET)
    return SECRET


def _email(data: bytes, headers: dict[str, str] | None = None):
    # Not from localhost, like n8n in a container: the secret is what lets it in.
    return TestClient(app, client=("172.17.0.2", 50000)).post(
        "/ingest/email",
        files={"file": ("invoice.pdf", data, "application/pdf")},
        data={"sender": "billing@supplier.example", "subject": "Invoice INV-0003"},
        headers=headers or {},
    )


def test_email_with_the_secret_creates_an_invoice_with_its_sender(engine, queue, email_secret):
    response = _email(make_pdf("Invoice INV-0003 " * 10), {"X-Ingest-Secret": email_secret})

    assert response.status_code == 202
    invoice_id = response.json()["invoice_id"]
    assert queue.jobs == [("extract_invoice", invoice_id)]
    with Session(engine) as session:
        document = session.get(SourceDocument, session.get(Invoice, invoice_id).source_document_id)
        assert (document.source, document.sender) == ("email", "billing@supplier.example")


@pytest.mark.parametrize("headers", [None, {"X-Ingest-Secret": "wrong"}])
def test_email_without_the_right_secret_is_refused(engine, queue, email_secret, headers):
    response = _email(make_pdf("Invoice " * 20), headers)

    assert response.status_code == 401
    assert queue.jobs == []


def test_email_is_refused_when_no_secret_is_configured(monkeypatch):
    monkeypatch.setattr(app.state.settings, "ingest_email_secret", None)

    assert _email(make_pdf("Invoice " * 20), {"X-Ingest-Secret": ""}).status_code == 401


def test_a_pdf_uploaded_then_emailed_is_one_invoice(engine, queue, email_secret):
    pdf = make_pdf("Invoice INV-0004 " * 10)

    uploaded = _upload(pdf)
    emailed = _email(pdf, {"X-Ingest-Secret": email_secret})

    assert (uploaded.status_code, emailed.status_code) == (202, 200)
    assert emailed.json() == uploaded.json()
    assert len(queue.jobs) == 1


def test_emailed_non_pdf_is_rejected(queue, email_secret):
    response = _email(b"MZ\x90\x00 not a pdf at all", {"X-Ingest-Secret": email_secret})

    assert response.status_code == 415
