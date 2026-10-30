# 08 · `feat/match-total-check`

| | |
|---|---|
| **Branch** | `feat/match-total-check` |
| **Type** | `feat` (new behaviour) |
| **Stage** | 2: The brain (roadmap Phase A) |
| **Builds on** | [05 · `feat/domain-types`](05-feat-domain-types.md) |
| **Used by** | [09 · `feat/match-orchestrator`](09-feat-match-orchestrator.md) |

## Purpose

Third match rule: does the invoice total agree with what the matched lines add up to?

## Tasks

- [ ] `check_total`: invoice total within 1% of the matched total (billed quantities × PO unit prices)
- [ ] Tests: exact, inside 1%, over 1%, rounding edge case

## Done when

4 tests green.

## Context

- Architecture spec rule: invoice total within 1% of the matched total.
- Matched total is billed quantities × **PO** unit prices, not invoice prices. That way the check can catch a total that disagrees with the agreed prices.
- Rounding matters because unit prices have 4 decimals and amounts have 2 (branch 13).

## Spec gaps

Not settled by the roadmap or architecture spec. Decide these before or during the branch.

- **Tax:** the matched total is defined without tax, but branch 23 treats invoice total as subtotal + tax. If "invoice total" includes tax, any invoice with 12% VAT fails this check. Decide whether to compare the subtotal or add tax to the matched total.

---

Previous: [07 · `feat/match-quantity-check`](07-feat-match-quantity-check.md) · Next: [09 · `feat/match-orchestrator`](09-feat-match-orchestrator.md)
