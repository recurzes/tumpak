# 67 · `feat/metrics-view`

| | |
|---|---|
| **Branch** | `feat/metrics-view` |
| **Type** | `feat` (new behaviour) |
| **Stage** | 12: Metrics (roadmap Phase K) |
| **Builds on** | [15 · `feat/db-decision-audit-tables`](../stage-3/15-feat-db-decision-audit-tables.md), [34 · `feat/match-job`](../stage-6/34-feat-match-job.md), [66 · `feat/llm-cost-tracking`](66-feat-llm-cost-tracking.md) |
| **Used by** | [68 · `feat/metrics-report`](68-feat-metrics-report.md) |

## Purpose

Define the headline numbers in one place, and verify them by hand.

## Tasks

- [ ] SQL view with: straight-through rate, exception rate, average cost per invoice, average time from receipt to approval
- [ ] Test against seeded data where you know the answers

## Done when

the test matches your hand-calculated numbers.

## Context

- These four numbers are the spec's proof that the system worked. The client's real goal is closing the month by day 5 rather than day 12, so link the numbers to that when you present them.

## Spec gaps

Not settled by the roadmap or architecture spec. Decide these before or during the branch.

- Definitions aren't pinned down. Decide what the straight-through denominator is (do duplicates and failures count?), and whether "receipt" means receipt of the invoice or the goods receipt.

---

Previous: [66 · `feat/llm-cost-tracking`](66-feat-llm-cost-tracking.md) · Next: [68 · `feat/metrics-report`](68-feat-metrics-report.md)
