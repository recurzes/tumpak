# 66 · `feat/llm-cost-tracking`

| | |
|---|---|
| **Branch** | `feat/llm-cost-tracking` |
| **Type** | `feat` (new behaviour) |
| **Stage** | 12: Metrics (roadmap Phase K) |
| **Builds on** | [22 · `feat/llm-extractor`](../stage-4/22-feat-llm-extractor.md), [30 · `feat/extraction-job`](../stage-5/30-feat-extraction-job.md) |
| **Used by** | [67 · `feat/metrics-view`](67-feat-metrics-view.md) |

## Purpose

Record what each extraction costs.

## Tasks

- [ ] Store token counts and estimated cost for each extraction

## Done when

processing an invoice records a cost.

## Context

- This feeds "average cost per invoice" in branch 67.
- Count every attempt, including retries. They're real spend.

## Spec gaps

Not settled by the roadmap or architecture spec. Decide these before or during the branch.

- No listed table has these fields, so this branch needs a migration.

---

Previous: [65 · `feat/ui-failed-extraction-banner`](../stage-11/65-feat-ui-failed-extraction-banner.md) · Next: [67 · `feat/metrics-view`](67-feat-metrics-view.md)
