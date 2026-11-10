"""Prints the four headline numbers beside the client's "before" estimates. Usage:

make metrics
uv run python -m scripts.metrics_report [--tenant "Demo Tenant"]

The numbers come from the `invoice_metrics` view; its migration (0008) holds the definitions.
"""

import argparse
import tomllib
from pathlib import Path
from typing import Any

from sqlalchemy import Connection, create_engine, text

from app.config import Settings
from app.ingest import DEMO_TENANT_NAME

BEFORE_FILE = Path(__file__).resolve().parents[1] / "metrics_before.toml"

# View column, label, and how to print a value.
METRICS = [
    ("straight_through_rate", "Straight-through rate", "{:.1%}"),
    ("exception_rate", "Exception rate", "{:.1%}"),
    ("avg_cost_usd", "Cost per invoice (USD)", "${:,.4f}"),
    ("avg_hours_to_approval", "Hours from receipt to approval", "{:,.1f}"),
]


def read_metrics(connection: Connection, tenant_name: str) -> dict[str, Any] | None:
    row = (
        connection.execute(
            text(
                "SELECT m.* FROM invoice_metrics m JOIN tenants t ON t.id = m.tenant_id"
                " WHERE t.name = :name"
            ),
            {"name": tenant_name},
        )
        .mappings()
        .first()
    )
    return dict(row) if row else None


def read_before(path: Path = BEFORE_FILE) -> dict[str, Any]:
    return tomllib.loads(path.read_text(encoding="utf-8"))


def format_table(tenant_name: str, after: dict[str, Any], before: dict[str, Any]) -> str:
    lines = [
        f"{tenant_name}: {after['invoice_count']} invoices (duplicates not counted)",
        "",
        f"{'Metric':<32}{'Before (estimate)':>19}{'After (measured)':>19}",
    ]
    for key, label, form in METRICS:
        old = before.get(key, {}).get("value")
        new = after[key]
        old_text = "unknown" if old is None else form.format(old)
        new_text = "n/a" if new is None else form.format(new)
        lines.append(f"{label:<32}{old_text:>19}{new_text:>19}")

    lines += ["", "Before: the client's estimates, not measurements."]
    lines += [
        f"  {label}: {before[key]['note']}"
        for key, label, _ in METRICS
        if before.get(key, {}).get("note")
    ]
    lines += [
        "After: cost is LLM spend only, not reviewer time; n/a means nothing was recorded",
        "  (for cost: no priced LLM call, see LLM_INPUT_USD_PER_MTOK in .env.example).",
    ]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Print Tumpak's before-and-after metrics.")
    parser.add_argument("--tenant", default=DEMO_TENANT_NAME)
    args = parser.parse_args()

    engine = create_engine(Settings().database_url)
    try:
        with engine.connect() as connection:
            after = read_metrics(connection, args.tenant)
    finally:
        engine.dispose()
    if after is None:
        raise SystemExit(f"No invoices for tenant {args.tenant!r} yet")
    print(format_table(args.tenant, after, read_before()))


if __name__ == "__main__":
    main()
