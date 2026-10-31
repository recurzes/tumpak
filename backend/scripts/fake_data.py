import json
import random
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from pydantic import BaseModel

from app.domain import (
    GoodsReceipt,
    GRNLine,
    Invoice,
    InvoiceLine,
    POLine,
    PurchaseOrder,
    ReasonCode,
)

DEFAULT_SEED = 42
DATA_DIR = Path(__file__).resolve().parents[2] / "data" / "fake"

CENTAVO = Decimal("0.01")
UNIT_PRICE_PLACES = Decimal("0.0001")
VAT_RATE = Decimal("0.12")
START_DATE = date(2026, 1, 5)
INVOICE_COUNT = 50

VENDOR_NAMES = [
    "Bagong Araw Trading",
    "Silangan Hardware Supply",
    "Tatlong Bituin Packaging",
    "Dagat Pacific Foods",
    "Kawayan Office Depot",
]
CATALOG = [
    ("SKU-1001", "Portland cement 40kg"),
    ("SKU-1002", "Deformed steel bar 10mm"),
    ("SKU-1003", "Coco lumber 2x3x10"),
    ("SKU-1004", "Marine plywood 1/4 in"),
    ("SKU-1005", "Common wire nail 2 in"),
    ("SKU-2001", "Corrugated carton medium"),
    ("SKU-2002", "Stretch film 500mm"),
    ("SKU-2003", "Packing tape 2 in"),
    ("SKU-2004", "Wooden pallet"),
    ("SKU-3001", "Cooking oil 17kg"),
    ("SKU-3002", "Refined sugar 50kg"),
    ("SKU-3003", "Well-milled rice 25kg"),
    ("SKU-3004", "Iodized salt 25kg"),
    ("SKU-4001", "Bond paper A4 ream"),
    ("SKU-4002", "Thermal receipt roll"),
    ("SKU-4003", "Ballpoint pen box"),
    ("SKU-4004", "Toner cartridge"),
    ("SKU-5001", "Safety gloves pair"),
    ("SKU-5002", "Hard hat"),
    ("SKU-5003", "Reflective vest"),
]


class PlantedLabel(BaseModel):
    invoice_number: str
    problem: str
    reason_code: ReasonCode


class FakeDataset(BaseModel):
    vendors: list[str]
    purchase_orders: list[PurchaseOrder]
    goods_receipts: list[GoodsReceipt]
    invoices: list[Invoice]
    planted_labels: list[PlantedLabel] = []


def _round_money(value: Decimal) -> Decimal:
    return value.quantize(CENTAVO, rounding=ROUND_HALF_UP)


def _invoice_totals(lines: list[InvoiceLine]) -> tuple[Decimal, Decimal, Decimal]:
    subtotal = sum((line.amount for line in lines), start=Decimal(0))
    tax = _round_money(subtotal * VAT_RATE)
    return subtotal, tax, subtotal + tax


def _generate_purchase_order(rng: random.Random, number: int) -> PurchaseOrder:
    items = rng.sample(CATALOG, k=rng.randint(1, 5))
    return PurchaseOrder(
        po_number=f"PO-2026-{number:04d}",
        vendor_name=rng.choice(VENDOR_NAMES),
        order_date=START_DATE + timedelta(days=rng.randint(0, 120)),
        lines=[
            POLine(
                line_number=line_number,
                sku=sku,
                description=description,
                quantity=Decimal(rng.randint(10, 200)),
                unit_price=Decimal(rng.randint(500_000, 5_000_000)).scaleb(-4),
            )
            for line_number, (sku, description) in enumerate(items, start=1)
        ],
    )


def _generate_receipts(rng: random.Random, po: PurchaseOrder, number: int) -> list[GoodsReceipt]:
    received_date = po.order_date + timedelta(days=rng.randint(2, 14))
    if rng.random() >= 0.2:
        full_lines = [GRNLine(sku=line.sku, quantity=line.quantity) for line in po.lines]
        return [
            GoodsReceipt(
                receipt_number=f"GRN-{number:04d}-1",
                po_number=po.po_number,
                received_date=received_date,
                lines=full_lines,
            )
        ]

    first_lines = []
    second_lines = []
    for line in po.lines:
        first_quantity = Decimal(rng.randint(1, int(line.quantity) - 1))
        first_lines.append(GRNLine(sku=line.sku, quantity=first_quantity))
        second_lines.append(GRNLine(sku=line.sku, quantity=line.quantity - first_quantity))
    return [
        GoodsReceipt(
            receipt_number=f"GRN-{number:04d}-1",
            po_number=po.po_number,
            received_date=received_date,
            lines=first_lines,
        ),
        GoodsReceipt(
            receipt_number=f"GRN-{number:04d}-2",
            po_number=po.po_number,
            received_date=received_date + timedelta(days=rng.randint(1, 7)),
            lines=second_lines,
        ),
    ]


def _generate_invoice(
    rng: random.Random, po: PurchaseOrder, last_received: date, number: int
) -> Invoice:
    lines = [
        InvoiceLine(
            sku=line.sku,
            description=line.description,
            quantity=line.quantity,
            unit_price=line.unit_price,
            amount=_round_money(line.quantity * line.unit_price),
        )
        for line in po.lines
    ]
    subtotal, tax, total = _invoice_totals(lines)
    return Invoice(
        invoice_number=f"INV-{number:04d}",
        vendor_name=po.vendor_name,
        po_number=po.po_number,
        invoice_date=last_received + timedelta(days=rng.randint(0, 7)),
        lines=lines,
        subtotal=subtotal,
        tax=tax,
        total=total,
    )


def generate_clean_dataset(seed: int = DEFAULT_SEED) -> FakeDataset:
    rng = random.Random(seed)
    purchase_orders = []
    goods_receipts = []
    invoices = []
    for number in range(1, INVOICE_COUNT + 1):
        po = _generate_purchase_order(rng, number)
        receipts = _generate_receipts(rng, po, number)
        purchase_orders.append(po)
        goods_receipts.extend(receipts)
        invoices.append(_generate_invoice(rng, po, receipts[-1].received_date, number))
    return FakeDataset(
        vendors=VENDOR_NAMES,
        purchase_orders=purchase_orders,
        goods_receipts=goods_receipts,
        invoices=invoices,
    )


def _raise_prices(invoice: Invoice, lines: list[InvoiceLine], percent: Decimal) -> None:
    for line in lines:
        line.unit_price = (line.unit_price * (1 + percent)).quantize(
            UNIT_PRICE_PLACES, rounding=ROUND_HALF_UP
        )
        line.amount = _round_money(line.quantity * line.unit_price)
    invoice.subtotal, invoice.tax, invoice.total = _invoice_totals(invoice.lines)


def _plant_price_over(dataset: FakeDataset, invoice: Invoice) -> None:
    # The cheapest of 4+ lines is at most 25% of the invoice, so 3% on it moves the total under 1%.
    cheapest = min(invoice.lines, key=lambda line: line.amount)
    _raise_prices(invoice, [cheapest], Decimal("0.03"))


def _plant_short_delivery(dataset: FakeDataset, invoice: Invoice) -> None:
    receipt = next(r for r in dataset.goods_receipts if r.po_number == invoice.po_number)
    largest = max(receipt.lines, key=lambda line: line.quantity)
    largest.quantity -= 1


def _plant_total_off(dataset: FakeDataset, invoice: Invoice) -> None:
    # 1.5% on every line stays inside the 2% price rule but pushes the total past 1%, and the
    # invoice still adds up, so it would also get through the extraction cross-check.
    _raise_prices(invoice, invoice.lines, Decimal("0.015"))


def _plant_missing_po(dataset: FakeDataset, invoice: Invoice) -> None:
    invoice.po_number = f"PO-9999-{invoice.invoice_number.removeprefix('INV-')}"


def _plant_missing_receipt(dataset: FakeDataset, invoice: Invoice) -> None:
    dataset.goods_receipts = [
        receipt for receipt in dataset.goods_receipts if receipt.po_number != invoice.po_number
    ]


def plant_errors(dataset: FakeDataset, seed: int = DEFAULT_SEED) -> FakeDataset:
    planted = dataset.model_copy(deep=True)
    rng = random.Random(seed)
    line_counts = {po.po_number: len(po.lines) for po in planted.purchase_orders}

    price_targets = rng.sample(
        [inv for inv in planted.invoices if line_counts[inv.po_number] >= 4], k=2
    )
    others = [inv for inv in planted.invoices if inv not in price_targets]
    other_targets = iter(rng.sample(others, k=6))

    plans = [
        (price_targets[0], _plant_price_over, "price over", ReasonCode.PRICE_OVER_TOLERANCE),
        (price_targets[1], _plant_price_over, "price over", ReasonCode.PRICE_OVER_TOLERANCE),
        (
            next(other_targets),
            _plant_short_delivery,
            "short delivery",
            ReasonCode.QTY_OVER_RECEIVED,
        ),
        (
            next(other_targets),
            _plant_short_delivery,
            "short delivery",
            ReasonCode.QTY_OVER_RECEIVED,
        ),
        (next(other_targets), _plant_total_off, "total off", ReasonCode.TOTAL_OVER_TOLERANCE),
        (next(other_targets), _plant_total_off, "total off", ReasonCode.TOTAL_OVER_TOLERANCE),
        (next(other_targets), _plant_missing_po, "missing PO", ReasonCode.PO_NOT_FOUND),
        (next(other_targets), _plant_missing_receipt, "missing receipt", ReasonCode.NO_RECEIPT),
    ]
    for invoice, plant, problem, reason_code in plans:
        plant(planted, invoice)
        planted.planted_labels.append(
            PlantedLabel(
                invoice_number=invoice.invoice_number, problem=problem, reason_code=reason_code
            )
        )
    return planted


def write_dataset(dataset: FakeDataset, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, rows in dataset.model_dump(mode="json").items():
        (out_dir / f"{name}.json").write_text(json.dumps(rows, indent=2) + "\n")


def read_dataset(out_dir: Path) -> FakeDataset:
    return FakeDataset.model_validate(
        {
            name: json.loads((out_dir / f"{name}.json").read_text())
            for name in FakeDataset.model_fields
        }
    )
