import sys
from collections import defaultdict
from pathlib import Path

from pydantic import BaseModel

from app.domain import Outcome, ReasonCode, Tolerances
from app.matching import match_invoice
from scripts.fake_data import (
    DATA_DIR,
    FakeDataset,
    generate_clean_dataset,
    plant_errors,
    read_dataset,
    write_dataset,
)


class ReportRow(BaseModel):
    invoice_number: str
    problem: str | None
    expected_codes: list[ReasonCode]
    outcome: Outcome
    reason_codes: list[ReasonCode]

    @property
    def correct(self) -> bool:
        return self.reason_codes == self.expected_codes


def match_all(dataset: FakeDataset) -> list[ReportRow]:
    purchase_orders = {po.po_number: po for po in dataset.purchase_orders}
    receipts_by_po = defaultdict(list)
    for receipt in dataset.goods_receipts:
        receipts_by_po[receipt.po_number].append(receipt)
    labels = {label.invoice_number: label for label in dataset.planted_labels}

    rows = []
    for invoice in dataset.invoices:
        result = match_invoice(
            invoice,
            purchase_orders.get(invoice.po_number),
            receipts_by_po[invoice.po_number],
            Tolerances(),
        )
        label = labels.get(invoice.invoice_number)
        rows.append(
            ReportRow(
                invoice_number=invoice.invoice_number,
                problem=label.problem if label else None,
                expected_codes=[label.reason_code] if label else [],
                outcome=result.outcome,
                reason_codes=result.reason_codes,
            )
        )
    return rows


def format_report(rows: list[ReportRow]) -> str:
    lines = [f"{'Invoice':<10} {'Planted':<16} {'Outcome':<17} {'Reason codes':<24} Result"]
    for row in rows:
        codes = ", ".join(row.reason_codes) or "-"
        result = "ok" if row.correct else "WRONG"
        lines.append(
            f"{row.invoice_number:<10} {row.problem or '-':<16} {row.outcome:<17} "
            f"{codes:<24} {result}"
        )

    planted = [row for row in rows if row.problem]
    clean = [row for row in rows if not row.problem]
    caught = sum(row.correct for row in planted)
    false_flags = sum(not row.correct for row in clean)
    lines.append("")
    lines.append(f"Planted errors caught: {caught}/{len(planted)}")
    lines.append(f"False flags on clean invoices: {false_flags}/{len(clean)}")
    return "\n".join(lines)


def main(out_dir: Path = DATA_DIR) -> int:
    write_dataset(plant_errors(generate_clean_dataset()), out_dir)
    rows = match_all(read_dataset(out_dir))
    print(format_report(rows))
    return 0 if all(row.correct for row in rows) else 1


if __name__ == "__main__":
    sys.exit(main())
