import json
from decimal import Decimal

import pytest

from app.domain import ReasonCode
from app.extraction_validation import validate_extraction


def good_draft() -> dict:
    return {
        "invoice_number": "INV-0001",
        "vendor_name": "Bagong Araw Trading",
        "po_number": "PO-2026-0001",
        "invoice_date": "2026-02-24",
        "lines": [
            {
                "sku": "SKU-1001",
                "description": "Portland cement 40kg",
                "quantity": "100",
                "unit_price": "500.0000",
                "amount": "50000.00",
            },
            {
                "sku": "SKU-1002",
                "description": "Deformed steel bar 10mm",
                "quantity": "60",
                "unit_price": "500.0000",
                "amount": "30000.00",
            },
        ],
        "subtotal": "80000.00",
        "tax": "9600.00",
        "total": "89600.00",
    }


def assert_unreliable(draft: dict | str) -> list[str]:
    raw = draft if isinstance(draft, str) else json.dumps(draft)
    result = validate_extraction(raw)
    assert result.invoice is None
    assert result.reason_code == ReasonCode.EXTRACTION_UNRELIABLE
    assert result.failures
    return result.failures


def test_good_draft_passes():
    result = validate_extraction(json.dumps(good_draft()))

    assert result.reason_code is None
    assert result.failures == []
    assert result.invoice.total == Decimal("89600.00")


def test_no_po_number_is_allowed_because_matching_reports_it():
    draft = good_draft() | {"po_number": None}

    assert validate_extraction(json.dumps(draft)).invoice is not None


@pytest.mark.parametrize("field", ["subtotal", "total"])
def test_eight_read_as_b_is_rejected(field):
    """The client's real complaint: their last OCR tool put a total as `BO,000`."""
    failures = assert_unreliable(good_draft() | {field: "BO,000"})

    assert failures == [f"{field}: decimal_parsing"]


def test_eight_read_as_b_in_a_line_amount_is_rejected():
    draft = good_draft()
    draft["lines"][0]["amount"] = "B0000.00"

    assert assert_unreliable(draft) == ["lines.0.amount: decimal_parsing"]


def test_failures_do_not_repeat_the_misread_value():
    failures = assert_unreliable(good_draft() | {"total": "BO,000"})

    assert "BO,000" not in " ".join(failures)


def test_lines_that_do_not_sum_to_the_subtotal_are_rejected():
    draft = good_draft()
    draft["lines"][0]["amount"] = "60000.00"

    assert assert_unreliable(draft) == ["lines_do_not_sum_to_subtotal"]


def test_subtotal_plus_tax_not_equal_to_total_is_rejected():
    assert assert_unreliable(good_draft() | {"total": "99600.00"}) == [
        "subtotal_plus_tax_is_not_total"
    ]


def test_misread_digit_that_still_parses_is_caught_by_the_sums():
    # 8 read as 3: a perfectly valid number, and only the arithmetic can tell.
    assert assert_unreliable(good_draft() | {"subtotal": "30000.00"}) == [
        "lines_do_not_sum_to_subtotal",
        "subtotal_plus_tax_is_not_total",
    ]


@pytest.mark.parametrize(
    ("change", "passes"),
    [("0.01", True), ("-0.01", True), ("0.02", False), ("-0.02", False)],
)
def test_sums_allow_one_centavo_of_rounding(change, passes):
    total = Decimal("89600.00") + Decimal(change)
    result = validate_extraction(json.dumps(good_draft() | {"total": str(total)}))

    assert (result.invoice is not None) is passes


@pytest.mark.parametrize(
    "draft",
    [
        "",
        "not json",
        "Sure! Here is the invoice:",
        "[]",
        "null",
        '{"invoice_number": "INV-0001"}',
    ],
)
def test_malformed_output_is_rejected(draft):
    assert_unreliable(draft)


@pytest.mark.parametrize(
    "change",
    [
        {"total": "80,000.00"},
        {"total": "NaN"},
        {"total": "Infinity"},
        {"total": ""},
        {"total": None},
        {"invoice_date": "2026-13-45"},
        {"invoice_number": "  "},
        {"vendor_name": ""},
        {"lines": []},
    ],
)
def test_bad_values_are_rejected(change):
    assert_unreliable(good_draft() | change)


def test_negative_values_are_rejected():
    draft = good_draft()
    draft["lines"][0]["quantity"] = "-100"

    assert assert_unreliable(draft) == ["negative_value"]


def test_bare_json_numbers_stay_exact():
    draft = good_draft()
    raw = json.dumps(draft).replace('"89600.00"', "89600.10").replace('"9600.00"', "9600.10")

    assert validate_extraction(raw).invoice.total == Decimal("89600.10")
