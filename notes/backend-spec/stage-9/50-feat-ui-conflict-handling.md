# 50 · `feat/ui-conflict-handling`

| | |
|---|---|
| **Branch** | `feat/ui-conflict-handling` |
| **Type** | `feat` (new behaviour) |
| **Stage** | 9: Review screen (roadmap Phase H) |
| **Builds on** | [49 · `feat/ui-approve-reject`](49-feat-ui-approve-reject.md) |
| **Used by** | Nothing directly |

## Purpose

Make a lost race obvious rather than silent.

## Tasks

- [ ] On 409, show "Someone already decided this" and reload the invoice
- [ ] Test by approving from two browser tabs

## Done when

the second tab shows the message instead of failing silently.

## Context

- This is the user-facing half of the protection built in branch 41.

---

Previous: [49 · `feat/ui-approve-reject`](49-feat-ui-approve-reject.md) · Next: [51 · `feat/ui-upload-button`](51-feat-ui-upload-button.md)
