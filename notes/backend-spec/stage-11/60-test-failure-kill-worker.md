# 60 · `test/failure-kill-worker`

| | |
|---|---|
| **Branch** | `test/failure-kill-worker` |
| **Type** | `test` (drills) |
| **Stage** | 11: Hardening (roadmap Phase J) |
| **Builds on** | [30 · `feat/extraction-job`](../stage-5/30-feat-extraction-job.md), [36 · `feat/sweeper`](../stage-6/36-feat-sweeper.md) |
| **Used by** | Nothing directly |

## Purpose

Prove the system survives a crash mid-job.

## Tasks

- [ ] Kill the worker mid-extraction
- [ ] Confirm the sweeper re-queues and the invoice completes
- [ ] Write the result in `docs/failure-drills.md`

## Done when

no invoice is lost or duplicated.

## Context

- Start `docs/failure-drills.md` here.

---

Previous: [59 · `feat/ui-login`](../stage-10/59-feat-ui-login.md) · Next: [61 · `test/failure-duplicate-email`](61-test-failure-duplicate-email.md)
