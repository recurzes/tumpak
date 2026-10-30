# 06 · `feat/match-price-check`

| | |
|---|---|
| **Branch** | `feat/match-price-check` |
| **Type** | `feat` (new behaviour) |
| **Stage** | 2: The brain (roadmap Phase A) |
| **Builds on** | [05 · `feat/domain-types`](05-feat-domain-types.md) |
| **Used by** | [09 · `feat/match-orchestrator`](09-feat-match-orchestrator.md) |

## Purpose

First match rule: is each billed unit price close enough to the PO price?

## Tasks

- [ ] `check_prices(invoice_lines, po_lines, tolerances)` returns reason codes
- [ ] Tests: exact price, inside 2%, just over 2%, price lower than PO, exactly 2% (passes)

## Done when

6 tests green.

## Context

- Architecture spec rule: unit price within 2% of the PO price.
- The exact 2% boundary passes. Use `Decimal` so the boundary test is exact.

## Spec gaps

Not settled by the roadmap or architecture spec. Decide these before or during the branch.

- **Test count mismatch:** "Done when" says 6 tests, but only 5 scenarios are listed.
- **Lower prices:** the expected result for "price lower than PO" isn't stated. The code name `PRICE_OVER_TOLERANCE` suggests only overcharges fail, while "within 2%" could be read as both directions.
- **Line alignment:** nothing says how an invoice line maps to a PO line (line number, SKU or description). Real invoices rarely share a line number with the PO. Branch 48 needs the same answer.

---

Previous: [05 · `feat/domain-types`](05-feat-domain-types.md) · Next: [07 · `feat/match-quantity-check`](07-feat-match-quantity-check.md)
