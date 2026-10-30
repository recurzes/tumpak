# 61 · `test/failure-duplicate-email`

| | |
|---|---|
| **Branch** | `test/failure-duplicate-email` |
| **Type** | `test` (drills) |
| **Stage** | 11: Hardening (roadmap Phase J) |
| **Builds on** | [31 · `feat/duplicate-guard`](../stage-5/31-feat-duplicate-guard.md), [38 · `feat/n8n-email-workflow`](../stage-7/38-feat-n8n-email-workflow.md), [58 · `feat/auth-service-api-key`](../stage-10/58-feat-auth-service-api-key.md) |
| **Used by** | Nothing directly |

## Purpose

Prove idempotent ingestion against the real entry point.

## Tasks

- [ ] Send the same email twice, then the same invoice number in a different file
- [ ] Assert one invoice and a `DUPLICATE` audit event

## Done when

the test passes.

## Context

- It covers both dedupe layers: the same file (27) and the same invoice number in a different file (31).
- It's one of the spec's own done criteria: re-sending the same invoice changes nothing.

---

Previous: [60 · `test/failure-kill-worker`](60-test-failure-kill-worker.md) · Next: [62 · `test/failure-llm-timeout`](62-test-failure-llm-timeout.md)
