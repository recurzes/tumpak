# 63 · `test/failure-concurrent-approve`

| | |
|---|---|
| **Branch** | `test/failure-concurrent-approve` |
| **Type** | `test` (drills) |
| **Stage** | 11: Hardening (roadmap Phase J) |
| **Builds on** | [41 · `feat/api-approve-reject`](../stage-8/41-feat-api-approve-reject.md), [56 · `feat/auth-roles`](../stage-10/56-feat-auth-roles.md) |
| **Used by** | Nothing directly |

## Purpose

Stress the protection from branch 41 with real concurrency.

## Tasks

- [ ] Two reviewers approve the same invoice at once
- [ ] Assert one succeeds, one gets 409, one decision row exists

## Done when

the test passes repeatedly.

## Context

- "Repeatedly" means run it in a loop, since a race condition can pass by luck.

---

Previous: [62 · `test/failure-llm-timeout`](62-test-failure-llm-timeout.md) · Next: [64 · `feat/observability`](64-feat-observability.md)
