# 40 · `feat/api-invoice-detail`

| | |
|---|---|
| **Branch** | `feat/api-invoice-detail` |
| **Type** | `feat` (new behaviour) |
| **Stage** | 8: Review API (roadmap Phase G) |
| **Builds on** | [15 · `feat/db-decision-audit-tables`](../stage-3/15-feat-db-decision-audit-tables.md), [34 · `feat/match-job`](../stage-6/34-feat-match-job.md) |
| **Used by** | [41 · `feat/api-approve-reject`](41-feat-api-approve-reject.md), [46 · `feat/ui-reason-labels`](../stage-9/46-feat-ui-reason-labels.md), [47 · `feat/ui-detail-layout`](../stage-9/47-feat-ui-detail-layout.md), [56 · `feat/auth-roles`](../stage-10/56-feat-auth-roles.md) |

## Purpose

Give the review screen everything for one invoice in one call.

## Tasks

- [ ] `GET /invoices/{id}`: invoice, lines, PO, receipts, latest match result, decision
- [ ] 404 for an unknown id

## Done when

the response contains everything the review screen needs.

## Context

- The response must include `version`, because the approve and reject calls have to send it back (41).
- Only the *latest* match result is returned.

## Spec gaps

Not settled by the roadmap or architecture spec. Decide these before or during the branch.

- No branch serves the original PDF to the reviewer. The spec's review step is "invoice and PO side by side", and without the file a clerk can't check a suspected misread against the source. Given the client's OCR history, consider adding it.

---

Previous: [39 · `feat/api-invoice-list`](39-feat-api-invoice-list.md) · Next: [41 · `feat/api-approve-reject`](41-feat-api-approve-reject.md)
