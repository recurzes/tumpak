# 45 · `feat/ui-queue-list`

| | |
|---|---|
| **Branch** | `feat/ui-queue-list` |
| **Type** | `feat` (new behaviour) |
| **Stage** | 9: Review screen (roadmap Phase H) |
| **Builds on** | [39 · `feat/api-invoice-list`](../stage-8/39-feat-api-invoice-list.md), [44 · `feat/ui-scaffold`](44-feat-ui-scaffold.md) |
| **Used by** | [46 · `feat/ui-reason-labels`](46-feat-ui-reason-labels.md), [47 · `feat/ui-detail-layout`](47-feat-ui-detail-layout.md), [51 · `feat/ui-upload-button`](51-feat-ui-upload-button.md), [53 · `feat/ui-export-buttons`](53-feat-ui-export-buttons.md), [54 · `feat/ui-empty-error-states`](54-feat-ui-empty-error-states.md), [62 · `test/failure-llm-timeout`](../stage-11/62-test-failure-llm-timeout.md), [65 · `feat/ui-failed-extraction-banner`](../stage-11/65-feat-ui-failed-extraction-banner.md) |

## Purpose

Build the screen a clerk starts on.

## Tasks

- [ ] Table of invoices with tabs: Exceptions, Awaiting receipt, Approved, Failed
- [ ] "Load more" pagination
- [ ] Row click opens the detail route

## Done when

each tab shows the right seeded invoices.

## Context

- Tab mapping (my reading): Exceptions → `exception`, Awaiting receipt → `awaiting_receipt`, Approved → `approved`, Failed → `extraction_failed`.

## Spec gaps

Not settled by the roadmap or architecture spec. Decide these before or during the branch.

- No tab covers `queued`, `processing`, `rejected` or `duplicate`. Rejected invoices disappear from the screen after branch 49, and branch 51 has a related problem.

---

Previous: [44 · `feat/ui-scaffold`](44-feat-ui-scaffold.md) · Next: [46 · `feat/ui-reason-labels`](46-feat-ui-reason-labels.md)
