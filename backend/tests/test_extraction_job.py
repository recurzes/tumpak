import asyncio
import json
from decimal import Decimal

import pytest
from arq import Retry
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.domain import Draft
from app.extraction import FAKE_DRAFT, FakeExtractor
from app.extraction_job import run_extraction
from app.ingest import DEMO_TENANT_NAME, ingest_pdf
from app.llm_extractor import ExtractionError, usage
from app.models import AuditLog, Invoice, InvoiceLine, LlmCall, Vendor
from app.storage import DiskStorage
from app.worker import MAX_TRIES, extract_invoice
from tests.factories import demo_tenant, make_pdf, make_tenant

# FAKE_DRAFT reads this vendor and invoice number, whatever the PDF says.
VENDOR_NAME = json.loads(FAKE_DRAFT)["vendor_name"]
INVOICE_NUMBER = json.loads(FAKE_DRAFT)["invoice_number"]


class RecordingExtractor(FakeExtractor):
    def extract(self, text: str) -> Draft:
        self.text = text
        return super().extract(text)


PRICED = usage("claude-test", 2_000, 1_000, (Decimal(5), Decimal(25)))


class PricedExtractor(FakeExtractor):
    def extract(self, text: str) -> Draft:
        return Draft(text=self.draft, usage=PRICED)


class BilledButUnusableExtractor(FakeExtractor):
    """The provider answered and charged, then stopped early."""

    def extract(self, text: str) -> Draft:
        raise ExtractionError("stopped early: max_tokens", PRICED)


def _calls(engine, invoice_id: int) -> list[LlmCall]:
    with Session(engine) as session:
        return session.scalars(select(LlmCall).where(LlmCall.invoice_id == invoice_id)).all()


def _make_tenant(engine, vendor: Vendor | None = None) -> int:
    with Session(engine) as session:
        tenant = make_tenant(session, DEMO_TENANT_NAME)
        if vendor:
            vendor.tenant_id = tenant.id
            session.add(vendor)
        session.commit()
        return tenant.id


@pytest.fixture
def storage(tmp_path) -> DiskStorage:
    return DiskStorage(tmp_path)


@pytest.fixture
def known_vendor(engine) -> None:
    _make_tenant(engine, Vendor(name=VENDOR_NAME))


def _demo_tenant_id(engine) -> int:
    with Session(engine) as session:
        return demo_tenant(session).id


def _upload(engine, storage, text: str = "Invoice from a known vendor. " * 6) -> int:
    return ingest_pdf(engine, storage, _demo_tenant_id(engine), make_pdf(text), "upload")[0]


def _audit(engine, invoice_id: int) -> list[dict]:
    with Session(engine) as session:
        rows = session.scalars(
            select(AuditLog).where(AuditLog.invoice_id == invoice_id).order_by(AuditLog.id)
        )
        return [row.after for row in rows]


def test_uploaded_pdf_ends_extracted_with_fields_and_lines(engine, storage, known_vendor):
    invoice_id = _upload(engine, storage)

    status = run_extraction(engine, storage, FakeExtractor(), invoice_id)

    assert status == "extracted"
    with Session(engine) as session:
        invoice = session.get(Invoice, invoice_id)
        assert invoice.vendor_id is not None
        assert invoice.invoice_number == INVOICE_NUMBER
        assert invoice.po_number == "PO-2026-0001"
        assert invoice.total == Decimal("1120.00")
        line = session.scalars(select(InvoiceLine)).one()
        assert (line.line_number, line.sku, line.amount) == (1, "SKU-1001", Decimal("1000.00"))
    assert _audit(engine, invoice_id) == [{"status": "processing"}, {"status": "extracted"}]


def test_processing_an_invoice_records_its_tokens_and_cost(engine, storage, known_vendor):
    invoice_id = _upload(engine, storage)

    run_extraction(engine, storage, PricedExtractor(), invoice_id)

    [call] = _calls(engine, invoice_id)
    # 2,000 input tokens at $5 per million plus 1,000 output tokens at $25 per million.
    assert (call.model, call.input_tokens, call.output_tokens) == ("claude-test", 2_000, 1_000)
    assert call.cost_usd == Decimal("0.035")
    assert call.tenant_id == _demo_tenant_id(engine)


def test_every_billed_attempt_is_recorded_including_retries(engine, storage, known_vendor):
    invoice_id = _upload(engine, storage)
    ctx = {"engine": engine, "storage": storage, "extractor": BilledButUnusableExtractor()}

    for job_try in range(1, MAX_TRIES):
        with pytest.raises(Retry):
            asyncio.run(extract_invoice({**ctx, "job_try": job_try}, invoice_id))
    asyncio.run(extract_invoice({**ctx, "job_try": MAX_TRIES}, invoice_id))

    assert len(_calls(engine, invoice_id)) == MAX_TRIES
    with Session(engine) as session:
        assert session.get(Invoice, invoice_id).status == "extraction_failed"


def test_pii_is_stripped_before_the_text_reaches_the_extractor(engine, storage, known_vendor):
    invoice_id = _upload(engine, storage, "Invoice. Ask billing@supplier.ph for questions. " * 3)
    extractor = RecordingExtractor()

    run_extraction(engine, storage, extractor, invoice_id)

    assert "billing@supplier.ph" not in extractor.text
    assert "[EMAIL]" in extractor.text


def test_running_the_job_twice_changes_nothing_the_second_time(engine, storage, known_vendor):
    invoice_id = _upload(engine, storage)
    run_extraction(engine, storage, FakeExtractor(), invoice_id)

    status = run_extraction(engine, storage, FakeExtractor(), invoice_id)

    assert status == "extracted"
    assert len(_audit(engine, invoice_id)) == 2
    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(InvoiceLine)) == 1


def test_a_misreading_ends_in_extraction_failed_without_a_retry(engine, storage, known_vendor):
    invoice_id = _upload(engine, storage)

    status = run_extraction(engine, storage, FakeExtractor("not json"), invoice_id)

    assert status == "extraction_failed"
    assert _audit(engine, invoice_id)[-1] == {
        "status": "extraction_failed",
        "reason_code": "EXTRACTION_UNRELIABLE",
        "failures": ["invalid_json"],
    }


def test_a_broken_pdf_is_retried_then_ends_in_extraction_failed(engine, storage, known_vendor):
    invoice_id = ingest_pdf(
        engine, storage, _demo_tenant_id(engine), b"%PDF-1.7\nbroken", "upload"
    )[0]
    ctx = {"engine": engine, "storage": storage, "extractor": FakeExtractor()}

    for job_try in range(1, MAX_TRIES):
        with pytest.raises(Retry):
            asyncio.run(extract_invoice({**ctx, "job_try": job_try}, invoice_id))
    asyncio.run(extract_invoice({**ctx, "job_try": MAX_TRIES}, invoice_id))

    with Session(engine) as session:
        assert session.get(Invoice, invoice_id).status == "extraction_failed"
    last = _audit(engine, invoice_id)[-1]
    assert last["status"] == "extraction_failed"
    assert last["error"]


def test_same_invoice_in_a_different_file_is_marked_duplicate(engine, storage, known_vendor):
    original_id = _upload(engine, storage, "First scan of the invoice. " * 6)
    rescan_id = _upload(engine, storage, "Second scan, different bytes. " * 6)
    run_extraction(engine, storage, FakeExtractor(), original_id)

    status = run_extraction(engine, storage, FakeExtractor(), rescan_id)

    assert status == "duplicate"
    with Session(engine) as session:
        rescan = session.get(Invoice, rescan_id)
        assert rescan.duplicate_of_id == original_id
        assert rescan.invoice_number == INVOICE_NUMBER
        active = select(func.count()).where(Invoice.status != "duplicate")
        assert session.scalar(active) == 1
    assert _audit(engine, rescan_id)[-1] == {
        "status": "duplicate",
        "reason_code": "DUPLICATE",
        "duplicate_of_id": original_id,
    }


def test_vendor_is_resolved_by_alias_ignoring_case_and_spacing(engine, storage):
    tenant_id = _make_tenant(
        engine, Vendor(name="BAT Holdings Inc.", aliases=["  BAGONG araw   trading "])
    )
    invoice_id = _upload(engine, storage)

    status = run_extraction(engine, storage, FakeExtractor(), invoice_id)

    assert status == "extracted"
    with Session(engine) as session:
        vendor = session.get(Invoice, invoice_id).vendor_id
        assert vendor == session.scalar(select(Vendor.id).where(Vendor.tenant_id == tenant_id))


def test_unknown_vendor_goes_to_exception_with_vendor_unknown(engine, storage):
    _make_tenant(engine)
    invoice_id = _upload(engine, storage)

    status = run_extraction(engine, storage, FakeExtractor(), invoice_id)

    assert status == "exception"
    assert _audit(engine, invoice_id)[-1] == {
        "status": "exception",
        "reason_code": "VENDOR_UNKNOWN",
        "vendor_name": VENDOR_NAME,
    }
