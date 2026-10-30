# 39 · `feat/api-invoice-list`

| | |
|---|---|
| **Branch** | `feat/api-invoice-list` |
| **Type** | `feat` (new behaviour) |
| **Stage** | 8: Review API (roadmap Phase G) |
| **Builds on** | [15 · `feat/db-decision-audit-tables`](../stage-3/15-feat-db-decision-audit-tables.md), [34 · `feat/match-job`](../stage-6/34-feat-match-job.md) |
| **Used by** | [45 · `feat/ui-queue-list`](../stage-9/45-feat-ui-queue-list.md), [46 · `feat/ui-reason-labels`](../stage-9/46-feat-ui-reason-labels.md), [56 · `feat/auth-roles`](../stage-10/56-feat-auth-roles.md) |

## Purpose

Give the queue screen its data.

## Tasks

- [ ] `GET /invoices` with `status`, `cursor`, `limit`
- [ ] Newest first, keyset pagination, includes reason codes

## Done when

tests cover filtering and two pages of results.

## Context

- Keyset pagination needs a stable sort, so include `id` as a tiebreaker alongside the timestamp.
- Reason codes come from the latest match result only (35).

---

Previous: [38 · `feat/n8n-email-workflow`](../stage-7/38-feat-n8n-email-workflow.md) · Next: [40 · `feat/api-invoice-detail`](40-feat-api-invoice-detail.md)
