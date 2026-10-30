# 41 · `feat/api-approve-reject`

| | |
|---|---|
| **Branch** | `feat/api-approve-reject` |
| **Type** | `feat` (new behaviour) |
| **Stage** | 8: Review API (roadmap Phase G) |
| **Builds on** | [16 · `feat/audit-writer`](../stage-3/16-feat-audit-writer.md), [29 · `feat/status-machine`](../stage-5/29-feat-status-machine.md), [40 · `feat/api-invoice-detail`](40-feat-api-invoice-detail.md) |
| **Used by** | [43 · `feat/api-csv-exports`](43-feat-api-csv-exports.md), [49 · `feat/ui-approve-reject`](../stage-9/49-feat-ui-approve-reject.md), [56 · `feat/auth-roles`](../stage-10/56-feat-auth-roles.md), [63 · `test/failure-concurrent-approve`](../stage-11/63-test-failure-concurrent-approve.md) |

## Purpose

Let people make decisions safely, even when two of them act at the same moment.

## Tasks

- [ ] `POST /invoices/{id}/approve` with `note` and `version`
- [ ] `POST /invoices/{id}/reject` with `note`, `reason`, `version`
- [ ] Update only where version and status match; otherwise 409
- [ ] Decision and audit row written in the same transaction

## Done when

a test with two parallel approvals gives one 200 and one 409.

## Context

- The conditional update is what prevents double decisions. Branch 63 stress-tests it and branch 50 shows the result to the user.
- The decision and the audit row must commit or fail together.

## Spec gaps

Not settled by the roadmap or architecture spec. Decide these before or during the branch.

- **Actor:** there's no logged-in user until branch 55, so the decision has nothing to record as `decided by`. Wire it up in branch 56.
- **Eligibility:** only `exception → approved | rejected` is clearly intended. It isn't stated whether a person can approve an `awaiting_receipt` invoice.

---

Previous: [40 · `feat/api-invoice-detail`](40-feat-api-invoice-detail.md) · Next: [42 · `feat/api-audit-endpoint`](42-feat-api-audit-endpoint.md)
