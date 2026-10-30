# 13 · `feat/db-po-receipt-tables`

| | |
|---|---|
| **Branch** | `feat/db-po-receipt-tables` |
| **Type** | `feat` (new behaviour) |
| **Stage** | 3: Database (roadmap Phase B) |
| **Builds on** | [12 · `feat/db-core-tables`](12-feat-db-core-tables.md) |
| **Used by** | [14 · `feat/db-invoice-tables`](14-feat-db-invoice-tables.md), [17 · `feat/db-seed-script`](17-feat-db-seed-script.md), [32 · `feat/csv-import-purchase-orders`](../stage-6/32-feat-csv-import-purchase-orders.md), [33 · `feat/csv-import-receipts`](../stage-6/33-feat-csv-import-receipts.md) |

## Purpose

Store two of the three papers: what was ordered and what actually arrived.

## Tasks

- [ ] `purchase_orders`, `po_lines`, `goods_receipts`, `grn_lines`
- [ ] Types: amounts `NUMERIC(14,2)`, unit prices `NUMERIC(14,4)`, quantities `NUMERIC(14,3)`
- [ ] Unique `(tenant_id, po_number)`

## Done when

migration runs and a test inserts a PO with lines and a receipt.

## Context

- The numeric types mirror the `Decimal` rule: amounts have 2 decimals, unit prices 4, quantities 3.
- Unique `(tenant_id, po_number)` is what makes the CSV upsert in branch 32 possible.

## Spec gaps

Not settled by the roadmap or architecture spec. Decide these before or during the branch.

- No receipt number or other natural key is listed for `goods_receipts`. Branch 33 needs one. See its gaps.

---

Previous: [12 · `feat/db-core-tables`](12-feat-db-core-tables.md) · Next: [14 · `feat/db-invoice-tables`](14-feat-db-invoice-tables.md)
