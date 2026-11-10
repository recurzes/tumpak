import json
import sys
from collections import Counter
from pathlib import Path

from pydantic import BaseModel

from app.config import Settings
from app.domain import Invoice
from app.extraction import Extractor, get_extractor
from app.extraction_validation import validate_extraction
from app.llm_extractor import ExtractionError
from app.pdf_text import read_pdf_text
from scripts.render_samples import SAMPLES_DIR

HEADER_FIELDS = [
    "invoice_number",
    "vendor_name",
    "po_number",
    "invoice_date",
    "subtotal",
    "tax",
    "total",
]
LINE_FIELDS = ["sku", "description", "quantity", "unit_price", "amount"]


class AccuracyReport(BaseModel):
    invoice_count: int = 0
    # Invoices that failed to come back, or that validation stopped.
    rejected: int = 0
    # The dangerous case: every check passed and a field is still wrong.
    passed_but_wrong: int = 0
    correct: Counter[str] = Counter()
    checked: Counter[str] = Counter()


def add_invoice(report: AccuracyReport, truth: Invoice, read: Invoice | None) -> None:
    report.invoice_count += 1
    report.rejected += read is None
    wrong = 0

    for field in HEADER_FIELDS:
        matches = read is not None and getattr(read, field) == getattr(truth, field)
        report.checked[field] += 1
        report.correct[field] += matches
        wrong += not matches

    read_lines = read.lines if read is not None else []
    # Lines are compared by position, so a missing line counts against every line field.
    for index, truth_line in enumerate(truth.lines):
        read_line = read_lines[index] if index < len(read_lines) else None
        for field in LINE_FIELDS:
            matches = read_line is not None and getattr(read_line, field) == getattr(
                truth_line, field
            )
            report.checked[f"line.{field}"] += 1
            report.correct[f"line.{field}"] += matches
            wrong += not matches

    if read is not None and (wrong or len(read_lines) != len(truth.lines)):
        report.passed_but_wrong += 1


def read_invoice(extractor: Extractor, pdf: Path) -> Invoice | None:
    try:
        draft = extractor.extract(read_pdf_text(pdf))
    except ExtractionError:
        return None
    return validate_extraction(draft.text).invoice


def build_report(extractor: Extractor, samples_dir: Path = SAMPLES_DIR) -> AccuracyReport:
    report = AccuracyReport()
    for pdf in sorted(samples_dir.glob("*.pdf")):
        truth = Invoice.model_validate(json.loads(pdf.with_suffix(".json").read_text()))
        add_invoice(report, truth, read_invoice(extractor, pdf))
    return report


def format_report(report: AccuracyReport, extractor_name: str) -> str:
    lines = [
        f"Extractor: {extractor_name}",
        f"Invoices: {report.invoice_count}",
        "",
        f"{'Field':<20} {'Correct':>9} {'Accuracy':>9}",
    ]
    for field in [*HEADER_FIELDS, *(f"line.{name}" for name in LINE_FIELDS)]:
        correct, checked = report.correct[field], report.checked[field]
        accuracy = correct / checked if checked else 0
        lines.append(f"{field:<20} {f'{correct}/{checked}':>9} {accuracy:>9.1%}")
    lines.append("")
    lines.append(f"Rejected (counted wrong above): {report.rejected}")
    lines.append(f"Passed validation but wrong: {report.passed_but_wrong}")
    return "\n".join(lines)


def main() -> int:
    settings = Settings()
    print(format_report(build_report(get_extractor(settings)), settings.extractor))
    return 0


if __name__ == "__main__":
    sys.exit(main())
