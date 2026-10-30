# 11 · `feat/fake-data-planted-errors`

| | |
|---|---|
| **Branch** | `feat/fake-data-planted-errors` |
| **Type** | `feat` (new behaviour) |
| **Stage** | 2: The brain (roadmap Phase A) |
| **Builds on** | [10 · `feat/fake-data-generator`](10-feat-fake-data-generator.md) |
| **Used by** | [17 · `feat/db-seed-script`](../stage-3/17-feat-db-seed-script.md), [24 · `feat/sample-invoice-pdfs`](../stage-4/24-feat-sample-invoice-pdfs.md) |

## Purpose

Prove the engine catches what it should and flags nothing it shouldn't.

## Tasks

- [ ] Plant about 15% problems: price over, short delivery, total off, missing PO, missing receipt
- [ ] Label each planted invoice with the reason code it should get
- [ ] Test: every planted error gets exactly its expected code
- [ ] Script prints a match report for all 50

## Done when

the report shows every planted error caught and zero false flags on clean invoices.

## Context

- 15% of 50 is 7 or 8 planted invoices across 5 kinds of problem.
- Expected codes: price over → `PRICE_OVER_TOLERANCE`, short delivery → `QTY_OVER_RECEIVED`, total off → `TOTAL_OVER_TOLERANCE`, missing PO → `PO_NOT_FOUND`, missing receipt → `NO_RECEIPT`.
- Branch 10's test says all 50 clean invoices come back `clean`, so keep planting as a separate step that doesn't break that test.
- A price raised over 2% can also push the total over 1%, especially on a single-line PO, and that yields two codes rather than "exactly" one. Plant price errors on multi-line POs, on a line small enough to leave the total inside 1%.

---

Previous: [10 · `feat/fake-data-generator`](10-feat-fake-data-generator.md) · Next: [12 · `feat/db-core-tables`](../stage-3/12-feat-db-core-tables.md)
