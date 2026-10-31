from pathlib import Path

import pytest

from app import pdf_text
from app.pdf_text import MIN_TEXT_CHARS, read_pdf_text

FIXTURES = Path(__file__).parent / "fixtures" / "pdfs"


@pytest.mark.parametrize("name", ["digital", "scan", "messy"])
def test_reads_non_empty_text_from_every_spike_pdf(name):
    assert read_pdf_text(FIXTURES / f"{name}.pdf")


def test_digital_pdf_uses_the_text_layer_without_ocr(monkeypatch):
    def fail(page):
        raise AssertionError("OCR should not run on a digital PDF")

    monkeypatch.setattr(pdf_text, "_ocr_page", fail)

    assert "INV-0001" in read_pdf_text(FIXTURES / "digital.pdf")


def test_scan_with_no_text_layer_is_read_by_ocr():
    text = read_pdf_text(FIXTURES / "scan.pdf")

    assert "INV-0002" in text
    assert "36,624.75" in text


def test_scan_with_a_stray_footer_still_goes_to_ocr(monkeypatch):
    monkeypatch.setattr(pdf_text, "_ocr_page", lambda page: "read by ocr")

    assert read_pdf_text(FIXTURES / "messy.pdf") == "read by ocr"


def test_threshold_sits_between_a_footer_and_a_real_page():
    assert len("Scanned with MobileScan") < MIN_TEXT_CHARS
    assert len(read_pdf_text(FIXTURES / "digital.pdf")) > MIN_TEXT_CHARS
