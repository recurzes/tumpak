import json
import random
from decimal import Decimal
from pathlib import Path

import pymupdf

from app.domain import Invoice
from scripts.fake_data import DATA_DIR, read_dataset

SAMPLES_DIR = DATA_DIR.parent / "sample_invoices"
SAMPLE_COUNT = 30
SCAN_EVERY = 3

LEFT = 50
RIGHT = 545
COLUMNS = [(LEFT, "SKU"), (120, "Description"), (310, "Qty"), (370, "Unit price"), (470, "Amount")]


def _money(value: Decimal) -> str:
    return f"{value:,.2f}"


def _contact_details(vendor_name: str) -> tuple[str, str]:
    # A reserved domain and a made-up number, there so the samples exercise PII stripping.
    slug = vendor_name.split()[0].lower()
    return f"billing@{slug}.example", f"+63 917 555 {sum(map(ord, slug)) % 10000:04d}"


def render_digital(invoice: Invoice) -> pymupdf.Document:
    document = pymupdf.open()
    page = document.new_page(width=595, height=842)
    email, phone = _contact_details(invoice.vendor_name)

    page.insert_text((LEFT, 70), invoice.vendor_name, fontname="hebo", fontsize=18)
    page.insert_text((LEFT, 90), f"{email}   Tel: {phone}", fontsize=10)
    page.insert_text((LEFT, 130), "SALES INVOICE", fontname="hebo", fontsize=14)
    page.insert_text((LEFT, 155), f"Invoice No: {invoice.invoice_number}", fontsize=11)
    page.insert_text((LEFT, 172), f"Date: {invoice.invoice_date:%B %d, %Y}", fontsize=11)
    page.insert_text((LEFT, 189), f"PO No: {invoice.po_number}", fontsize=11)

    y = 225
    for x, heading in COLUMNS:
        page.insert_text((x, y), heading, fontname="hebo", fontsize=10)
    page.draw_line((LEFT, y + 5), (RIGHT, y + 5))
    for line in invoice.lines:
        y += 20
        cells = [
            line.sku,
            line.description,
            f"{line.quantity:,f}",
            f"{line.unit_price:,.4f}",
            _money(line.amount),
        ]
        for (x, _), cell in zip(COLUMNS, cells, strict=True):
            page.insert_text((x, y), cell, fontsize=10)

    y += 15
    page.draw_line((LEFT, y), (RIGHT, y))
    for label, value in [
        ("Subtotal", invoice.subtotal),
        ("VAT 12%", invoice.tax),
        ("Total", invoice.total),
    ]:
        y += 20
        page.insert_text((370, y), label, fontname="hebo", fontsize=11)
        page.insert_text((470, y), _money(value), fontsize=11)
    return document


def render_scan(
    source: pymupdf.Document, rng: random.Random, skew: float = 0.6, speckle: float = 0.004
) -> pymupdf.Document:
    """Replaces the page with a noisy, slightly skewed image, leaving no text layer."""
    skewed = pymupdf.open()
    skewed_page = skewed.new_page(width=source[0].rect.width, height=source[0].rect.height)
    skewed_page.show_pdf_page(skewed_page.rect, source, 0, rotate=skew)
    pixmap = skewed_page.get_pixmap(dpi=150, colorspace=pymupdf.csGRAY)

    samples = bytearray(pixmap.samples)
    for index in range(len(samples)):
        roll = rng.random()
        if roll < speckle:
            samples[index] = rng.randrange(256)
        elif roll < 0.25:
            samples[index] = max(samples[index] - rng.randrange(40), 0)
    noisy = pymupdf.Pixmap(pymupdf.csGRAY, pixmap.width, pixmap.height, bytes(samples), False)

    scan = pymupdf.open()
    page = scan.new_page(width=source[0].rect.width, height=source[0].rect.height)
    page.insert_image(page.rect, stream=noisy.tobytes("jpeg", jpg_quality=70))
    return scan


def save(document: pymupdf.Document, path: Path) -> None:
    # A fixed document id means re-rendering doesn't change the committed files.
    document.save(path, garbage=4, deflate=True, no_new_id=True)


def write_samples(out_dir: Path = SAMPLES_DIR, count: int = SAMPLE_COUNT) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    invoices = read_dataset(DATA_DIR).invoices[:count]
    for position, invoice in enumerate(invoices, start=1):
        document = render_digital(invoice)
        if position % SCAN_EVERY == 0:
            document = render_scan(document, random.Random(invoice.invoice_number))
        save(document, out_dir / f"{invoice.invoice_number}.pdf")
        truth = invoice.model_dump(mode="json")
        (out_dir / f"{invoice.invoice_number}.json").write_text(json.dumps(truth, indent=2) + "\n")


if __name__ == "__main__":
    write_samples()
