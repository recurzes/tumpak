import subprocess
from pathlib import Path

import pymupdf

# docs/spike-ocr.md: real invoice pages have 272+ characters, while a scan's stray footer has ~20.
MIN_TEXT_CHARS = 100
# docs/spike-ocr.md: 300 DPI upscales scan noise and read 36% of values, against 100% at 200.
OCR_DPI = 200
OCR_TIMEOUT_SECONDS = 60


def _ocr_page(page: pymupdf.Page) -> str:
    result = subprocess.run(
        ["tesseract", "stdin", "stdout", "--psm", "6"],
        input=page.get_pixmap(dpi=OCR_DPI).tobytes("png"),
        capture_output=True,
        check=True,
        timeout=OCR_TIMEOUT_SECONDS,
    )
    return result.stdout.decode()


def _read_page(page: pymupdf.Page) -> str:
    text = page.get_text(sort=True).strip()
    return text if len(text) >= MIN_TEXT_CHARS else _ocr_page(page).strip()


def read_pdf_text(source: Path | bytes) -> str:
    document = (
        pymupdf.open(stream=source, filetype="pdf")
        if isinstance(source, bytes)
        else pymupdf.open(source)
    )
    # Decided per page, because one scanned page can sit in an otherwise digital PDF.
    with document:
        return "\n\n".join(_read_page(page) for page in document)
