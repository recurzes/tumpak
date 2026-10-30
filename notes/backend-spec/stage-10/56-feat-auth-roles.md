# 56 · `feat/auth-roles`

| | |
|---|---|
| **Branch** | `feat/auth-roles` |
| **Type** | `feat` (new behaviour) |
| **Stage** | 10: Auth (roadmap Phase I) |
| **Builds on** | [27 · `feat/ingest-upload-endpoint`](../stage-5/27-feat-ingest-upload-endpoint.md), [32 · `feat/csv-import-purchase-orders`](../stage-6/32-feat-csv-import-purchase-orders.md), [33 · `feat/csv-import-receipts`](../stage-6/33-feat-csv-import-receipts.md), [39 · `feat/api-invoice-list`](../stage-8/39-feat-api-invoice-list.md), [40 · `feat/api-invoice-detail`](../stage-8/40-feat-api-invoice-detail.md), [41 · `feat/api-approve-reject`](../stage-8/41-feat-api-approve-reject.md), [42 · `feat/api-audit-endpoint`](../stage-8/42-feat-api-audit-endpoint.md), [43 · `feat/api-csv-exports`](../stage-8/43-feat-api-csv-exports.md), [55 · `feat/auth-login`](55-feat-auth-login.md) |
| **Used by** | [57 · `feat/auth-tenant-scoping`](57-feat-auth-tenant-scoping.md), [58 · `feat/auth-service-api-key`](58-feat-auth-service-api-key.md), [59 · `feat/ui-login`](59-feat-ui-login.md), [63 · `test/failure-concurrent-approve`](../stage-11/63-test-failure-concurrent-approve.md), [72 · `test/e2e-50-batch`](../stage-13/72-test-e2e-50-batch.md) |

## Purpose

Lock every route, and remove the temporary localhost guards.

## Tasks

- [ ] `require_reviewer` and `require_admin` dependencies
- [ ] Apply to every route per the spec's API table; remove the localhost guards
- [ ] A 401 and 403 test for each route group

## Done when

no route is reachable without the right role.

## Context

- Routes to cover: `/invoices/upload`, `/invoices`, `/invoices/{id}`, `/invoices/{id}/approve`, `/invoices/{id}/reject`, `/invoices/{id}/audit`, `/exports/*`, `/admin/imports/*`, `/me`.
- My reading of the roles: `/admin/*` needs admin and the rest need reviewer. `/healthz` and `/auth/login` stay public, and `/ingest/email` moves to its API key in branch 58.
- This is also where `decided by` on decisions gets the real user (see branch 41).

## Spec gaps

Not settled by the roadmap or architecture spec. Decide these before or during the branch.

- **Missing API table:** the task says "per the spec's API table", but `Tumpak Architecture Spec.md` has no such table. Confirm the role reading above, because this is security behaviour.

---

Previous: [55 · `feat/auth-login`](55-feat-auth-login.md) · Next: [57 · `feat/auth-tenant-scoping`](57-feat-auth-tenant-scoping.md)
