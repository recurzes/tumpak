import asyncio
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.main import app
from app.match_job import run_match
from app.models import GoodsReceipt, GRNLine, Invoice, POLine, PurchaseOrder
from app.worker import rematch_invoice
from scripts.fake_data import generate_clean_dataset
from scripts.seed import seed
from tests.factories import auth_header, demo_tenant, make_user, make_vendor
from tests.test_ingest import FakeQueue
from tests.test_match_job import PLANTED

PO_HEADER = "po_number,vendor_name,order_date,line_number,sku,description,quantity,unit_price\n"
PO_CSV = PO_HEADER + (
    "PO-1,Bagong Araw Trading,2026-01-05,1,SKU-1,Cement,10,250.50\n"
    "PO-1,Bagong Araw Trading,2026-01-05,2,SKU-2,Nails,5.5,12.0000\n"
    "PO-2,bagong araw  trading,2026-01-06,1,SKU-1,Cement,3,250\n"
)
RECEIPT_HEADER = "receipt_number,po_number,received_date,sku,quantity\n"
RECEIPT_CSV = RECEIPT_HEADER + (
    "GRN-1,PO-1,2026-01-08,SKU-1,6\nGRN-1,PO-1,2026-01-08,SKU-2,5.5\nGRN-2,PO-1,2026-01-09,SKU-1,4\n"
)


@pytest.fixture
def queue(engine, monkeypatch) -> FakeQueue:
    queue = FakeQueue()
    # raising=False: monkeypatch's undo deletes State attributes, so a later test finds none.
    monkeypatch.setattr(app.state, "engine", engine, raising=False)
    monkeypatch.setattr(app.state, "queue", queue, raising=False)
    return queue


@pytest.fixture
def tenant(engine) -> None:
    with Session(engine) as session:
        make_vendor(session, demo_tenant(session))
        session.commit()


@pytest.fixture
def admin(engine) -> TestClient:
    with Session(engine) as session, session.begin():
        headers = auth_header(make_user(session, demo_tenant(session), "admin"))
    return TestClient(app, headers=headers)


def _post(client: TestClient, kind: str, text: str):
    return client.post(
        f"/admin/imports/{kind}", files={"file": (f"{kind}.csv", text.encode(), "text/csv")}
    )


def _count(engine, model) -> int:
    with Session(engine) as session:
        return session.scalar(select(func.count()).select_from(model))


def test_importing_po_csv_twice_leaves_one_copy_of_each(engine, tenant, queue, admin):
    assert _post(admin, "purchase-orders", PO_CSV).json() == {"imported_rows": 3}
    changed = PO_CSV.replace("Nails,5.5,12.0000", "Nails,8,11.5")
    assert _post(admin, "purchase-orders", changed).status_code == 200

    assert _count(engine, PurchaseOrder) == 2
    assert _count(engine, POLine) == 3
    with Session(engine) as session:
        nails = session.scalars(select(POLine).where(POLine.sku == "SKU-2")).one()
    assert (nails.quantity, nails.unit_price) == (Decimal("8.000"), Decimal("11.5000"))


def test_bad_rows_are_all_reported_by_row_and_nothing_is_written(engine, tenant, queue, admin):
    text = PO_HEADER + (
        "PO-1,Bagong Araw Trading,2026-01-05,1,SKU-1,Cement,10,250\n"
        "PO-1,Bagong Araw Trading,2026-01-05,2,SKU-2,Nails,-1,12\n"
        "PO-3,Nobody Inc,2026-13-01,1,SKU-1,Cement,1,1.23456\n"
        "PO-1,Bagong Araw Trading,2026-01-05,1,SKU-1,Cement,10,250\n"
    )

    response = _post(admin, "purchase-orders", text)

    assert response.status_code == 422
    rows = [error["row"] for error in response.json()["errors"]]
    assert rows == sorted(rows)
    assert set(rows) == {3, 4, 5}
    assert _count(engine, PurchaseOrder) == 0


def test_missing_columns_are_named(tenant, queue, admin):
    response = _post(admin, "purchase-orders", "po_number,sku\nPO-1,SKU-1\n")

    assert response.status_code == 422
    [error] = response.json()["errors"]
    assert "vendor_name" in error["error"] and "unit_price" in error["error"]


def test_receipts_attach_to_the_right_po_lines_and_never_double(engine, tenant, queue, admin):
    _post(admin, "purchase-orders", PO_CSV)

    assert _post(admin, "receipts", RECEIPT_CSV).json() == {
        "imported_rows": 3,
        "rematches_queued": 0,
    }
    assert _post(admin, "receipts", RECEIPT_CSV).status_code == 200

    with Session(engine) as session:
        received = session.execute(
            select(PurchaseOrder.po_number, POLine.sku, func.sum(GRNLine.quantity))
            .join(POLine, POLine.id == GRNLine.po_line_id)
            .join(PurchaseOrder, PurchaseOrder.id == POLine.purchase_order_id)
            .group_by(PurchaseOrder.po_number, POLine.sku)
        ).all()
    assert sorted(received) == [("PO-1", "SKU-1", Decimal("10")), ("PO-1", "SKU-2", Decimal("5.5"))]
    assert _count(engine, GoodsReceipt) == 2


def test_receipt_for_unknown_po_or_sku_is_a_row_error(engine, tenant, queue, admin):
    _post(admin, "purchase-orders", PO_CSV)
    text = RECEIPT_HEADER + (
        "GRN-1,PO-1,2026-01-08,SKU-1,6\nGRN-2,PO-404,2026-01-08,SKU-1,1\nGRN-3,PO-2,2026-01-08,SKU-2,1\n"
    )

    response = _post(admin, "receipts", text)

    assert response.status_code == 422
    assert [error["row"] for error in response.json()["errors"]] == [3, 4]
    assert _count(engine, GoodsReceipt) == 0


def test_waiting_invoice_is_approved_after_its_receipt_is_imported(engine, queue, admin):
    with Session(engine) as session, session.begin():
        seed(session, PLANTED)
    waiting = next(x for x in PLANTED.planted_labels if x.problem == "missing receipt")
    with Session(engine) as session:
        invoice = session.scalars(
            select(Invoice).where(Invoice.invoice_number == waiting.invoice_number)
        ).one()
    assert run_match(engine, invoice.id) == "awaiting_receipt"
    # The receipt planting removed, as the warehouse encodes it days later.
    receipts = [
        r for r in generate_clean_dataset().goods_receipts if r.po_number == invoice.po_number
    ]
    text = RECEIPT_HEADER + "".join(
        f"{r.receipt_number},{r.po_number},{r.received_date},{line.sku},{line.quantity}\n"
        for r in receipts
        for line in r.lines
    )

    response = _post(admin, "receipts", text)

    assert response.json()["rematches_queued"] == 1
    assert queue.jobs == [("rematch_invoice", invoice.id)]
    asyncio.run(rematch_invoice({"engine": engine}, invoice.id))
    with Session(engine) as session:
        assert session.get(Invoice, invoice.id).status == "approved"
