# 09 · `feat/match-orchestrator`

| | |
|---|---|
| **Branch** | `feat/match-orchestrator` |
| **Type** | `feat` (new behaviour) |
| **Stage** | 2: The brain (roadmap Phase A) |
| **Builds on** | [06 · `feat/match-price-check`](06-feat-match-price-check.md), [07 · `feat/match-quantity-check`](07-feat-match-quantity-check.md), [08 · `feat/match-total-check`](08-feat-match-total-check.md) |
| **Used by** | [10 · `feat/fake-data-generator`](10-feat-fake-data-generator.md), [34 · `feat/match-job`](../stage-6/34-feat-match-job.md) |

## Purpose

Combine the three checks into the one function that decides every invoice's outcome.

## Tasks

- [ ] `match_invoice(invoice, po, receipts, tolerances)` returns outcome plus all reason codes
- [ ] No PO found: `exception` with `PO_NOT_FOUND`
- [ ] PO found but no receipt: `awaiting_receipt` with `NO_RECEIPT`
- [ ] Several failures are all reported, not just the first
- [ ] Function is pure: no database, no clock, no network

## Done when

20 tests across branches 06 to 09 are green.

## Context

- This function is the core design decision of the project: approval is plain, testable code and never the LLM.
- The `po` argument must be able to be empty (no PO found) and `receipts` must be able to be empty (no receipt yet).
- The 20-test target works out as 6 + 5 + 4 from the earlier branches, leaving about 5 here.

---

Previous: [08 · `feat/match-total-check`](08-feat-match-total-check.md) · Next: [10 · `feat/fake-data-generator`](10-feat-fake-data-generator.md)
