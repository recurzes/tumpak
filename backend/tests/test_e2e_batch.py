from scripts.e2e_batch import check
from scripts.fake_data import DATA_DIR, read_dataset


def _as_planted() -> dict[str, dict]:
    dataset = read_dataset(DATA_DIR)
    labels = {label.invoice_number: label.reason_code for label in dataset.planted_labels}
    results = {}
    for invoice in dataset.invoices:
        reason = labels.get(invoice.invoice_number)
        if reason is None:
            status, codes = "approved", []
        elif reason == "NO_RECEIPT":
            status, codes = "awaiting_receipt", [reason]
        else:
            status, codes = "exception", [reason]
        results[invoice.invoice_number] = {"status": status, "reason_codes": codes}
    return results


def test_every_invoice_as_planted_passes() -> None:
    rows = check(read_dataset(DATA_DIR), _as_planted())
    assert len(rows) == 50
    assert all(ok for *_, ok in rows)


def test_wrong_reason_missing_invoice_and_misread_fail() -> None:
    dataset = read_dataset(DATA_DIR)
    results = _as_planted()
    planted = dataset.planted_labels[0].invoice_number
    results[planted]["reason_codes"] = ["TOTAL_OVER_TOLERANCE"]
    del results["INV-0001"]
    results["INV-0002"] = {"status": "extraction_failed", "reason_codes": []}

    failed = {number for number, *_, ok in check(dataset, results) if not ok}

    assert failed == {planted, "INV-0001", "INV-0002"}
