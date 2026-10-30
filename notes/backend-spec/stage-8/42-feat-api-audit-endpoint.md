# 42 · `feat/api-audit-endpoint`

| | |
|---|---|
| **Branch** | `feat/api-audit-endpoint` |
| **Type** | `feat` (new behaviour) |
| **Stage** | 8: Review API (roadmap Phase G) |
| **Builds on** | [16 · `feat/audit-writer`](../stage-3/16-feat-audit-writer.md) |
| **Used by** | [52 · `feat/ui-audit-panel`](../stage-9/52-feat-ui-audit-panel.md), [56 · `feat/auth-roles`](../stage-10/56-feat-auth-roles.md) |
| **Cuttable** | Yes, number 5 of 6 in the roadmap's cut order |

## Purpose

Expose the full history of one invoice.

## Tasks

- [ ] `GET /invoices/{id}/audit`, oldest first

## Done when

the endpoint lists every event for a processed invoice.

## Context

- This feeds the timeline in branch 52.

---

Previous: [41 · `feat/api-approve-reject`](41-feat-api-approve-reject.md) · Next: [43 · `feat/api-csv-exports`](43-feat-api-csv-exports.md)
