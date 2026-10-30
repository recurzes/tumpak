# 51 · `feat/ui-upload-button`

| | |
|---|---|
| **Branch** | `feat/ui-upload-button` |
| **Type** | `feat` (new behaviour) |
| **Stage** | 9: Review screen (roadmap Phase H) |
| **Builds on** | [27 · `feat/ingest-upload-endpoint`](../stage-5/27-feat-ingest-upload-endpoint.md), [45 · `feat/ui-queue-list`](45-feat-ui-queue-list.md) |
| **Used by** | Nothing directly |
| **Cuttable** | Yes, number 3 of 6 in the roadmap's cut order |

## Purpose

Let clerks add an invoice by hand from the queue.

## Tasks

- [ ] Upload a PDF from the queue page
- [ ] Show a "queued" notice and refresh the list

## Done when

an uploaded PDF appears in the queue.

## Context

- Email (38) stays the main entry point, which is why this one's cuttable.

## Spec gaps

Not settled by the roadmap or architecture spec. Decide these before or during the branch.

- "An uploaded PDF appears in the queue" conflicts with branch 45: a new invoice is `queued`, and no tab shows that status. It will only appear after processing, and only then if it lands in one of the four tabs.

---

Previous: [50 · `feat/ui-conflict-handling`](50-feat-ui-conflict-handling.md) · Next: [52 · `feat/ui-audit-panel`](52-feat-ui-audit-panel.md)
