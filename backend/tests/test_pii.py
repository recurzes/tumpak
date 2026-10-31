import json

import pymupdf
import pytest

from app.pii import strip_pii
from scripts.render_samples import SAMPLES_DIR


@pytest.mark.parametrize(
    "email",
    ["juan@harana.example", "ap.team+invoices@mail.harana.com.ph", "Billing_01@x-y.co"],
)
def test_removes_emails(email):
    assert strip_pii(f"Send to {email} today") == "Send to [EMAIL] today"


@pytest.mark.parametrize(
    "phone",
    [
        "+63 917 123 4567",
        "+639171234567",
        "+63-917-123-4567",
        "+63 (917) 123 4567",
        "+63 2 8123 4567",
        "+63 82 221 1234",
        "0917 123 4567",
        "09171234567",
        "0917-123-4567",
        "(0917) 123 4567",
        "639171234567",
        "63 917 123 4567",
        "(02) 8123 4567",
        "(082) 221-1234",
    ],
)
def test_removes_phone_numbers(phone):
    assert strip_pii(f"Call {phone} now") == "Call [PHONE] now"


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Tel: 221-1234", "Tel: [PHONE]"),
        ("Mobile No. 9171234567", "Mobile No. [PHONE]"),
        ("Fax # 82 221 1234", "Fax # [PHONE]"),
        # What Tesseract really made of `+63 917 555 ...` on the sample scans.
        ("Tel: 463 917 555 0622", "Tel: [PHONE]"),
        ("Tel: +63.917 555 0761 y", "Tel: [PHONE] y"),
        ("Tel: #63917 5550622 ee", "Tel: #[PHONE] ee"),
    ],
)
def test_removes_labelled_phone_numbers_in_any_format(text, expected):
    assert strip_pii(text) == expected


def test_removes_every_contact_on_a_line():
    text = "a@b.example, 0917 123 4567, 0918-765-4321."

    assert strip_pii(text) == "[EMAIL], [PHONE], [PHONE]."


@pytest.mark.parametrize(
    "amount",
    [
        "9171234567.00",
        "09171234567.00",
        "0917 123 4567.50",
        "639171234567.25",
        "917,123,456.00",
        "63,917,123,456.78",
        "09,171,234,567",
        "1,234,567.89",
        "₱09171234567",
        "₱ 0917 123 4567",
        "$09171234567",
        "PHP 09171234567",
        "Total: 09171234567",
        "Amount Due: 0917-123-4567",
        "VAT 12%: 09171234567",
        "63917123.4567",
    ],
)
def test_keeps_amounts_that_look_like_phone_numbers(amount):
    assert strip_pii(amount) == amount


def test_phone_label_does_not_swallow_a_following_amount():
    assert strip_pii("Tel: 221-1234  12,500.00") == "Tel: [PHONE]  12,500.00"


def test_table_columns_do_not_join_into_a_phone_number():
    text = "0917\n123\n4567\n0917  123  4567\n0917\t123\t4567"

    assert strip_pii(text) == text


@pytest.mark.parametrize(
    "text",
    [
        "INV-0004",
        "PO-2026-0004",
        "SKU-1004",
        "INV-09171234567",
        "INV-0917-123-4567",
        "Invoice No: 09171234567",
        "Invoice No:\n09171234567",
        "PO # 0917-123-4567",
        "P.O. No. 09171234567",
        "Receipt: 0917 123 4567",
        "2026-09-17",
        "09-17-2026",
        "09/17/2026",
        "March 07, 2026",
        "20260917",
    ],
)
def test_keeps_invoice_numbers_and_dates(text):
    assert strip_pii(text) == text


def test_leaves_text_with_nothing_to_strip_alone():
    text = "Portland cement 40kg  69  473.9227  32,700.67\nVAT 12%  3,924.08"

    assert strip_pii(text) == text


def test_every_sample_invoice_keeps_all_its_values_and_loses_its_contacts():
    pdfs = [pdf for pdf in sorted(SAMPLES_DIR.glob("*.pdf")) if pymupdf.open(pdf)[0].get_text()]
    assert len(pdfs) == 20

    for pdf in pdfs:
        truth = json.loads(pdf.with_suffix(".json").read_text())
        original = pymupdf.open(pdf)[0].get_text(sort=True)
        stripped = strip_pii(original)

        assert "@" not in stripped
        assert "+63" not in stripped
        assert stripped.count("[EMAIL]") == 1
        assert stripped.count("[PHONE]") == 1
        for value in [truth["invoice_number"], truth["po_number"]]:
            assert value in stripped
        for field in ["subtotal", "tax", "total"]:
            assert f"{float(truth[field]):,.2f}" in stripped
