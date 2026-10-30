# 07 · `feat/match-quantity-check`

| | |
|---|---|
| **Branch** | `feat/match-quantity-check` |
| **Type** | `feat` (new behaviour) |
| **Stage** | 2: The brain (roadmap Phase A) |
| **Builds on** | [05 · `feat/domain-types`](05-feat-domain-types.md) |
| **Used by** | [09 · `feat/match-orchestrator`](09-feat-match-orchestrator.md) |

## Purpose

Second match rule: was the billed quantity actually received?

## Tasks

- [ ] `check_quantities` compares billed quantity with the **sum** of all receipts for that PO line
- [ ] Tests: exact, short delivery, two partial receipts that add up, over-billed

## Done when

5 tests green.

## Context

- Architecture spec rule: quantity billed ≤ quantity received.
- Summing all receipts matters because partial deliveries are normal. Two partial receipts that add up must pass.
- A short delivery is reported as `QTY_OVER_RECEIVED`.

## Spec gaps

Not settled by the roadmap or architecture spec. Decide these before or during the branch.

- **Test count mismatch:** "Done when" says 5 tests, but only 4 scenarios are listed.
- **Repeat billing:** the check compares one invoice with all receipts, so two invoices billing the same received goods would each pass the quantity check. Only the duplicate guard (31) stands in the way, and it only catches a repeated invoice number.

---

Previous: [06 · `feat/match-price-check`](06-feat-match-price-check.md) · Next: [08 · `feat/match-total-check`](08-feat-match-total-check.md)
