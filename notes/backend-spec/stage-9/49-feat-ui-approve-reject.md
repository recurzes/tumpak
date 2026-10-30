# 49 · `feat/ui-approve-reject`

| | |
|---|---|
| **Branch** | `feat/ui-approve-reject` |
| **Type** | `feat` (new behaviour) |
| **Stage** | 9: Review screen (roadmap Phase H) |
| **Builds on** | [41 · `feat/api-approve-reject`](../stage-8/41-feat-api-approve-reject.md), [47 · `feat/ui-detail-layout`](47-feat-ui-detail-layout.md) |
| **Used by** | [50 · `feat/ui-conflict-handling`](50-feat-ui-conflict-handling.md) |

## Purpose

Let the clerk act on an exception from the screen.

## Tasks

- [ ] Approve and reject buttons with a note box; reject needs a reason
- [ ] Calls the API and returns to the queue

## Done when

approving an exception moves it to the Approved tab.

## Context

- The request has to send back the `version` from the detail response.

## Spec gaps

Not settled by the roadmap or architecture spec. Decide these before or during the branch.

- It isn't stated whether a rejection reason is free text or a fixed list.

---

Previous: [48 · `feat/ui-line-comparison`](48-feat-ui-line-comparison.md) · Next: [50 · `feat/ui-conflict-handling`](50-feat-ui-conflict-handling.md)
