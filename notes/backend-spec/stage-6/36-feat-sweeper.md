# 36 · `feat/sweeper`

| | |
|---|---|
| **Branch** | `feat/sweeper` |
| **Type** | `feat` (new behaviour) |
| **Stage** | 6: Matching wired (roadmap Phase E) |
| **Builds on** | [29 · `feat/status-machine`](../stage-5/29-feat-status-machine.md), [30 · `feat/extraction-job`](../stage-5/30-feat-extraction-job.md) |
| **Used by** | [60 · `test/failure-kill-worker`](../stage-11/60-test-failure-kill-worker.md) |

## Purpose

Make sure nothing gets stuck silently.

## Tasks

- [ ] Scheduled job every 5 minutes
- [ ] Re-queues invoices stuck in `processing` for more than 10 minutes
- [ ] Flags invoices waiting for a receipt longer than 5 days
- [ ] Tests with a fake clock

## Done when

a manually stuck invoice gets re-queued.

## Context

- It's the safety net that drill 60 tests by killing the worker.
- A fake clock keeps it testable, in the same spirit as the pure match function.

## Spec gaps

Not settled by the roadmap or architecture spec. Decide these before or during the branch.

- **Time in status:** detecting "processing for more than 10 minutes" needs a timestamp, and branch 14 doesn't list one.
- **Flagging:** "flags" isn't defined. No column, status or screen is named for invoices waiting more than 5 days.
- **Retry limit:** no cap is set, so an invoice that always crashes the worker gets re-queued forever.

---

Previous: [35 · `feat/awaiting-receipt-rematch`](35-feat-awaiting-receipt-rematch.md) · Next: [37 · `feat/ingest-email-endpoint`](../stage-7/37-feat-ingest-email-endpoint.md)
