# 32 · `feat/csv-import-purchase-orders`

| | |
|---|---|
| **Branch** | `feat/csv-import-purchase-orders` |
| **Type** | `feat` (new behaviour) |
| **Stage** | 6: Matching wired (roadmap Phase E) |
| **Builds on** | [13 · `feat/db-po-receipt-tables`](../stage-3/13-feat-db-po-receipt-tables.md) |
| **Used by** | [33 · `feat/csv-import-receipts`](33-feat-csv-import-receipts.md), [56 · `feat/auth-roles`](../stage-10/56-feat-auth-roles.md) |

## Purpose

Get real purchase orders in, without an ERP integration.

## Tasks

- [ ] `POST /admin/imports/purchase-orders`
- [ ] Column format written in `docs/csv-formats.md`
- [ ] Upserts by `po_number`; all-or-nothing, and bad rows are reported by row number
- [ ] Temporary guard: localhost only

## Done when

importing a CSV twice leaves one copy of each PO.

## Context

- ERP integration and Excel PO import are parked. In the client scenario, one warehouse's POs are in Excel and the ERP's export ability is unknown, so CSV is the V1 common format.
- All-or-nothing means one transaction. Report every bad row by row number, rather than stopping at the first.
- The localhost guard is removed in branch 56.

## Spec gaps

Not settled by the roadmap or architecture spec. Decide these before or during the branch.

- The upsert behaviour for a PO's lines isn't defined: replace them, or merge them? It also isn't defined what happens if the PO already has matched invoices.

---

Previous: [31 · `feat/duplicate-guard`](../stage-5/31-feat-duplicate-guard.md) · Next: [33 · `feat/csv-import-receipts`](33-feat-csv-import-receipts.md)
