# 48 · `feat/ui-line-comparison`

| | |
|---|---|
| **Branch** | `feat/ui-line-comparison` |
| **Type** | `feat` (new behaviour) |
| **Stage** | 9: Review screen (roadmap Phase H) |
| **Builds on** | [34 · `feat/match-job`](../stage-6/34-feat-match-job.md), [47 · `feat/ui-detail-layout`](47-feat-ui-detail-layout.md) |
| **Used by** | Nothing directly |

## Purpose

Show the clerk exactly where the numbers disagree.

## Tasks

- [ ] Align invoice lines with PO lines
- [ ] Highlight the cells that are out of tolerance

## Done when

the highlighted cells match the reason shown.

## Context

- The highlights come from the match details, so that the screen can't disagree with the engine.

## Spec gaps

Not settled by the roadmap or architecture spec. Decide these before or during the branch.

- This depends on the invoice-to-PO line alignment that's undefined in branch 06.

---

Previous: [47 · `feat/ui-detail-layout`](47-feat-ui-detail-layout.md) · Next: [49 · `feat/ui-approve-reject`](49-feat-ui-approve-reject.md)
