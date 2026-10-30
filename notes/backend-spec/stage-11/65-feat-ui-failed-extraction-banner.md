# 65 · `feat/ui-failed-extraction-banner`

| | |
|---|---|
| **Branch** | `feat/ui-failed-extraction-banner` |
| **Type** | `feat` (new behaviour) |
| **Stage** | 11: Hardening (roadmap Phase J) |
| **Builds on** | [45 · `feat/ui-queue-list`](../stage-9/45-feat-ui-queue-list.md) |
| **Used by** | Nothing directly |
| **Cuttable** | Yes, number 6 of 6 in the roadmap's cut order |

## Purpose

Make failed extractions impossible to miss.

## Tasks

- [ ] Red count in the queue header for `extraction_failed`, linking to that tab

## Done when

a failed invoice raises the count.

## Context

- Last in the roadmap's cut order: the last one to drop if you're short on time.

## Spec gaps

Not settled by the roadmap or architecture spec. Decide these before or during the branch.

- `GET /invoices` (39) returns pages rather than a count, so this needs a count from somewhere.

---

Previous: [64 · `feat/observability`](64-feat-observability.md) · Next: [66 · `feat/llm-cost-tracking`](../stage-12/66-feat-llm-cost-tracking.md)
