"""Runs the 50-invoice batch against a live Tumpak and checks every outcome (branch 72).

The site must run a real extractor: the fake one reads every PDF as the same invoice. Setup on the
server and the full steps are in docs/deploy.md. From backend/:

E2E_PASSWORD=... uv run python -m scripts.e2e_batch https://tumpak.example.com/api e2e@example.com

Safe to re-run in the same tenant while nobody decides its invoices: re-uploads return the same ids.
"""

import argparse
import csv
import getpass
import io
import os
import sys
import tempfile
import time
from pathlib import Path

import httpx2

from app.domain import InvoiceStatus, ReasonCode
from scripts.fake_data import DATA_DIR, FakeDataset, read_dataset
from scripts.render_samples import write_samples

TIMEOUT_SECONDS = 20 * 60
POLL_SECONDS = 5
# Statuses the pipeline moves on from by itself.
IN_FLIGHT = {InvoiceStatus.QUEUED, InvoiceStatus.PROCESSING, InvoiceStatus.EXTRACTED}


def po_csv(dataset: FakeDataset) -> str:
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(
        ["po_number", "vendor_name", "order_date", "line_number", "sku", "description"]
        + ["quantity", "unit_price"]
    )
    for po in dataset.purchase_orders:
        for line in po.lines:
            writer.writerow(
                [po.po_number, po.vendor_name, po.order_date, line.line_number, line.sku]
                + [line.description, line.quantity, line.unit_price]
            )
    return out.getvalue()


def receipt_csv(dataset: FakeDataset) -> str:
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["receipt_number", "po_number", "received_date", "sku", "quantity"])
    for receipt in dataset.goods_receipts:
        for line in receipt.lines:
            writer.writerow(
                [receipt.receipt_number, receipt.po_number, receipt.received_date]
                + [line.sku, line.quantity]
            )
    return out.getvalue()


def check(dataset: FakeDataset, results: dict[str, dict]) -> list[tuple[str, str, str, bool]]:
    """One row per invoice: number, expected, actual, ok. `results` holds each invoice's detail."""
    labels = {label.invoice_number: label.reason_code for label in dataset.planted_labels}
    rows = []
    for invoice in dataset.invoices:
        result = results.get(invoice.invoice_number)
        status = result["status"] if result else "missing"
        codes = result["reason_codes"] if result else []
        reason = labels.get(invoice.invoice_number)
        if reason is None:
            expected = "approved"
            ok = status == InvoiceStatus.APPROVED and not codes
        elif reason == ReasonCode.NO_RECEIPT:
            # The sweeper turns a 5-day wait into an exception with the same reason.
            expected = f"awaiting_receipt {reason}"
            ok = status in {InvoiceStatus.AWAITING_RECEIPT, InvoiceStatus.EXCEPTION}
            ok = ok and reason in codes
        else:
            expected = f"exception {reason}"
            ok = status == InvoiceStatus.EXCEPTION and reason in codes
        actual = " ".join([status, *codes])
        rows.append((invoice.invoice_number, expected, actual, ok))
    return rows


def run(client: httpx2.Client, dataset: FakeDataset, pdf_dir: Path) -> dict[str, dict]:
    for path, body in [
        ("/admin/imports/purchase-orders", po_csv(dataset)),
        ("/admin/imports/receipts", receipt_csv(dataset)),
    ]:
        response = client.post(path, files={"file": ("import.csv", body, "text/csv")})
        response.raise_for_status()
        print(f"{path}: {response.json()}")

    ids = {}
    for pdf in sorted(pdf_dir.glob("*.pdf")):
        response = client.post(
            "/invoices/upload", files={"file": (pdf.name, pdf.read_bytes(), "application/pdf")}
        )
        response.raise_for_status()
        ids[pdf.stem] = response.json()["invoice_id"]
    print(f"Uploaded {len(ids)} PDFs, waiting for the pipeline...")

    results: dict[str, dict] = {}
    pending = dict(ids)
    deadline = time.monotonic() + TIMEOUT_SECONDS
    while pending and time.monotonic() < deadline:
        for number, invoice_id in list(pending.items()):
            response = client.get(f"/invoices/{invoice_id}")
            response.raise_for_status()
            results[number] = response.json()
            if results[number]["status"] not in IN_FLIGHT:
                del pending[number]
        if pending:
            print(f"  {len(pending)} still in flight")
            time.sleep(POLL_SECONDS)
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the 50-invoice batch against a live site.")
    parser.add_argument("api_url", help="the API base, e.g. https://tumpak.example.com/api")
    parser.add_argument("email", help="an admin in a tenant kept for this test")
    args = parser.parse_args()
    password = os.environ.get("E2E_PASSWORD") or getpass.getpass("Password: ")

    dataset = read_dataset(DATA_DIR)
    with httpx2.Client(base_url=args.api_url, timeout=60) as client:
        response = client.post("/auth/login", json={"email": args.email, "password": password})
        response.raise_for_status()
        client.headers["Authorization"] = f"Bearer {response.json()['access_token']}"
        with tempfile.TemporaryDirectory() as tmp:
            write_samples(Path(tmp), count=len(dataset.invoices))
            results = run(client, dataset, Path(tmp))

    rows = check(dataset, results)
    print(f"\n{'Invoice':<10} {'Expected':<38} {'Actual':<38} Result")
    for number, expected, actual, ok in rows:
        print(f"{number:<10} {expected:<38} {actual:<38} {'ok' if ok else 'WRONG'}")
    wrong = sum(not ok for *_, ok in rows)
    print(f"\n{len(rows) - wrong}/{len(rows)} invoices ended as planted.")
    if any(r.get("status") == InvoiceStatus.DUPLICATE for r in results.values()):
        print("Duplicates found: is the site on EXTRACTOR=fake?")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
