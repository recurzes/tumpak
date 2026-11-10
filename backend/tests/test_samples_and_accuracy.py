import json
from decimal import Decimal

import pymupdf
import pytest

from app.domain import Draft, Invoice
from app.extraction import FAKE_USAGE
from app.llm_extractor import ExtractionError
from scripts import accuracy_report
from scripts.accuracy_report import (
    AccuracyReport,
    add_invoice,
    build_report,
    main,
    read_invoice,
)
from scripts.fake_data import DATA_DIR, read_dataset
from scripts.render_samples import SAMPLES_DIR, write_samples


def sample_paths():
    return sorted(SAMPLES_DIR.glob("*.pdf"))


def truth_of(pdf) -> Invoice:
    return Invoice.model_validate(json.loads(pdf.with_suffix(".json").read_text()))


def test_30_pdfs_with_a_truth_file_next_to_each():
    pdfs = sample_paths()

    assert len(pdfs) == 30
    assert all(pdf.with_suffix(".json").exists() for pdf in pdfs)
    assert len(list(SAMPLES_DIR.glob("*.json"))) == 30


def test_10_of_them_are_scans_with_no_text_layer():
    with_no_text = [pdf for pdf in sample_paths() if not pymupdf.open(pdf)[0].get_text().strip()]

    assert len(with_no_text) == 10


def test_truth_files_equal_the_fake_data_and_digital_pdf_shows_it():
    invoices = {invoice.invoice_number: invoice for invoice in read_dataset(DATA_DIR).invoices}
    for pdf in sample_paths():
        assert truth_of(pdf) == invoices[pdf.stem]

    pdf = SAMPLES_DIR / "INV-0001.pdf"
    truth = truth_of(pdf)
    text = pymupdf.open(pdf)[0].get_text()
    assert truth.invoice_number in text
    assert f"{truth.total:,.2f}" in text


def test_rendering_twice_gives_identical_files(tmp_path):
    write_samples(tmp_path / "first", count=3)
    write_samples(tmp_path / "second", count=3)

    for file in (tmp_path / "first").iterdir():
        assert file.read_bytes() == (tmp_path / "second" / file.name).read_bytes()


class TruthExtractor:
    """Reads perfectly, and gets one chosen invoice wrong in a way that still adds up."""

    def __init__(self, misread: str | None = None) -> None:
        self.misread = misread

    def extract(self, text: str) -> Draft:
        truth = truth_of(SAMPLES_DIR / f"{text}.pdf")
        if text == self.misread:
            truth.vendor_name = "Someone Else"
        return Draft(text=truth.model_dump_json(), usage=FAKE_USAGE)


@pytest.fixture
def text_is_the_invoice_number(monkeypatch):
    """Skips the slow OCR for tests that are only about the scoring."""
    monkeypatch.setattr(accuracy_report, "read_pdf_text", lambda pdf: pdf.stem)


@pytest.mark.usefixtures("text_is_the_invoice_number")
def test_report_scores_a_perfect_reader_at_100_percent():
    report = build_report(TruthExtractor())

    assert report.invoice_count == 30
    assert report.rejected == 0
    assert report.passed_but_wrong == 0
    assert report.correct == report.checked
    assert report.checked["total"] == 30


@pytest.mark.usefixtures("text_is_the_invoice_number")
def test_report_counts_a_wrong_field_that_passed_validation():
    report = build_report(TruthExtractor(misread="INV-0001"))

    assert report.correct["vendor_name"] == 29
    assert report.correct["total"] == 30
    assert report.passed_but_wrong == 1


def test_report_prints_every_field_for_the_selected_extractor(monkeypatch, capsys):
    monkeypatch.setenv("EXTRACTOR", "fake")

    assert main() == 0

    output = capsys.readouterr().out
    assert "Extractor: fake" in output
    assert "Invoices: 30" in output
    for field in ["invoice_number", "total", "line.unit_price", "line.amount"]:
        assert field in output
    assert "total                     0/30      0.0%" in output


def test_rejected_invoice_counts_as_wrong_on_every_field():
    truth = truth_of(sample_paths()[0])
    report = AccuracyReport()

    add_invoice(report, truth, None)

    assert report.rejected == 1
    assert report.passed_but_wrong == 0
    assert sum(report.correct.values()) == 0
    assert report.checked["line.sku"] == len(truth.lines)


def test_missing_line_counts_as_wrong_and_amounts_compare_by_value():
    truth = truth_of(sample_paths()[0])
    read = truth.model_copy(deep=True)
    read.total = Decimal(f"{truth.total}0")
    read.lines = []
    report = AccuracyReport()

    add_invoice(report, truth, read)

    assert report.correct["total"] == 1
    assert report.correct["line.sku"] == 0
    assert report.passed_but_wrong == 1


def test_provider_failure_is_reported_as_rejected_rather_than_stopping_the_run():
    class Failing:
        def extract(self, text):
            raise ExtractionError("timed out")

    assert read_invoice(Failing(), sample_paths()[0]) is None
