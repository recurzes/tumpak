# 33 · `feat/csv-import-receipts`

| | |
|---|---|
| **Branch** | `feat/csv-import-receipts` |
| **Type** | `feat` (new behaviour) |
| **Stage** | 6: Matching wired (roadmap Phase E) |
| **Builds on** | [13 · `feat/db-po-receipt-tables`](../stage-3/13-feat-db-po-receipt-tables.md), [32 · `feat/csv-import-purchase-orders`](32-feat-csv-import-purchase-orders.md) |
| **Used by** | [34 · `feat/match-job`](34-feat-match-job.md), [35 · `feat/awaiting-receipt-rematch`](35-feat-awaiting-receipt-rematch.md), [56 · `feat/auth-roles`](../stage-10/56-feat-auth-roles.md) |

## Purpose

Get goods receipts in, the same way as purchase orders.

## Tasks

- [ ] `POST /admin/imports/receipts`, same rules as 32
- [ ] A receipt for an unknown PO is a reported row error

## Done when

a receipt CSV attaches to the right PO lines.

## Context

- Late receipts are the client's real blocker: warehouses encode them 2 to 3 days late, sometimes a week. That's why `awaiting_receipt` exists.
- "Same rules as 32" includes the temporary localhost guard.

## Spec gaps

Not settled by the roadmap or architecture spec. Decide these before or during the branch.

- **Double counting:** "same rules" means upsert, but `goods_receipts` has no listed natural key. Without one, importing the same CSV twice would double received quantities, because branch 07 sums all receipts. That would let over-billed invoices pass, so add a receipt number with a unique constraint in branch 13.

---

Previous: [32 · `feat/csv-import-purchase-orders`](32-feat-csv-import-purchase-orders.md) · Next: [34 · `feat/match-job`](34-feat-match-job.md)
