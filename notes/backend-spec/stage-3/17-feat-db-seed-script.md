# 17 · `feat/db-seed-script`

| | |
|---|---|
| **Branch** | `feat/db-seed-script` |
| **Type** | `feat` (new behaviour) |
| **Stage** | 3: Database (roadmap Phase B) |
| **Builds on** | [11 · `feat/fake-data-planted-errors`](../stage-2/11-feat-fake-data-planted-errors.md), [13 · `feat/db-po-receipt-tables`](13-feat-db-po-receipt-tables.md), [14 · `feat/db-invoice-tables`](14-feat-db-invoice-tables.md), [15 · `feat/db-decision-audit-tables`](15-feat-db-decision-audit-tables.md) |
| **Used by** | Nothing directly |

## Purpose

Load the fake data into Postgres so that everything from here on has something to work with.

## Tasks

- [ ] `make seed` loads the fake data from branches 10 and 11 into Postgres
- [ ] Running it twice does not duplicate anything

## Done when

row counts match the JSON files after two runs.

## Context

- Idempotence comes from upserting on natural keys, such as `(tenant_id, po_number)`.
- It also needs to create a demo tenant, because every row has a `tenant_id`.

## Spec gaps

Not settled by the roadmap or architecture spec. Decide these before or during the branch.

- The milestone says all 13 entities "hold fake data", but match results and decisions aren't produced until branch 34. Read it as: the source data is seeded.

---

Previous: [16 · `feat/audit-writer`](16-feat-audit-writer.md) · Next: [18 · `spike/pdf-text-ocr`](../stage-4/18-spike-pdf-text-ocr.md)
