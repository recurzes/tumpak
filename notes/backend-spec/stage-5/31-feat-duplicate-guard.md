# 31 · `feat/duplicate-guard`

| | |
|---|---|
| **Branch** | `feat/duplicate-guard` |
| **Type** | `feat` (new behaviour) |
| **Stage** | 5: Ingestion (roadmap Phase D) |
| **Builds on** | [30 · `feat/extraction-job`](30-feat-extraction-job.md) |
| **Used by** | [34 · `feat/match-job`](../stage-6/34-feat-match-job.md), [61 · `test/failure-duplicate-email`](../stage-11/61-test-failure-duplicate-email.md) |

## Purpose

Catch the same invoice arriving in a different file, and tie invoices to known vendors.

## Tasks

- [ ] Resolve the vendor by name or alias; unknown means `VENDOR_UNKNOWN`
- [ ] If vendor and invoice number already exist, mark the new row `duplicate` pointing at the original
- [ ] Write a `DUPLICATE` audit event; duplicates stay out of the exception queue

## Done when

sending a different file with the same invoice number creates no second invoice.

## Context

- File hash dedupe (27) can't catch this. A re-scanned invoice has different bytes but the same vendor and number.
- Architecture spec rule: same vendor + invoice number never processed twice.
- Duplicates stay out of the exception queue, so reviewers aren't sent to work that's already done.

## Spec gaps

Not settled by the roadmap or architecture spec. Decide these before or during the branch.

- **Conflicting wording:** the task says to mark the new row `duplicate`, while "Done when" says "creates no second invoice". Read it as no second *active* invoice. See the index clash in branch 14.
- **Unknown vendors:** no status is named for `VENDOR_UNKNOWN` (`exception` is the obvious fit), and `match_results` doesn't exist as a write path until branch 34.
- **Adding vendors:** no branch adds vendors outside the seed script, neither a CSV import nor a screen. With real data, every invoice would be `VENDOR_UNKNOWN`.

---

Previous: [30 · `feat/extraction-job`](30-feat-extraction-job.md) · Next: [32 · `feat/csv-import-purchase-orders`](../stage-6/32-feat-csv-import-purchase-orders.md)
