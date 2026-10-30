# 16 · `feat/audit-writer`

| | |
|---|---|
| **Branch** | `feat/audit-writer` |
| **Type** | `feat` (new behaviour) |
| **Stage** | 3: Database (roadmap Phase B) |
| **Builds on** | [15 · `feat/db-decision-audit-tables`](15-feat-db-decision-audit-tables.md) |
| **Used by** | [29 · `feat/status-machine`](../stage-5/29-feat-status-machine.md), [34 · `feat/match-job`](../stage-6/34-feat-match-job.md), [41 · `feat/api-approve-reject`](../stage-8/41-feat-api-approve-reject.md), [42 · `feat/api-audit-endpoint`](../stage-8/42-feat-api-audit-endpoint.md) |

## Purpose

Make audit writes a one-liner that can't get out of step with the change it records.

## Tasks

- [ ] `write_audit(session, actor, action, entity, before, after)` helper
- [ ] Always runs inside the caller's transaction
- [ ] Tests: row written, rolled back with the transaction

## Done when

both tests green.

## Context

- The helper must never commit on its own. That is what makes "rolled back with the transaction" true.
- Used by the status machine (29), extraction job (30), duplicate guard (31), match job (34) and approve/reject (41).

## Spec gaps

Not settled by the roadmap or architecture spec. Decide these before or during the branch.

- The listed signature has `entity` but no `invoice_id`, while branch 15 indexes `audit_log(invoice_id)`. The helper has to fill that column from somewhere.

---

Previous: [15 · `feat/db-decision-audit-tables`](15-feat-db-decision-audit-tables.md) · Next: [17 · `feat/db-seed-script`](17-feat-db-seed-script.md)
