# 62 · `test/failure-llm-timeout`

| | |
|---|---|
| **Branch** | `test/failure-llm-timeout` |
| **Type** | `test` (drills) |
| **Stage** | 11: Hardening (roadmap Phase J) |
| **Builds on** | [20 · `feat/extractor-interface`](../stage-4/20-feat-extractor-interface.md), [22 · `feat/llm-extractor`](../stage-4/22-feat-llm-extractor.md), [30 · `feat/extraction-job`](../stage-5/30-feat-extraction-job.md), [45 · `feat/ui-queue-list`](../stage-9/45-feat-ui-queue-list.md) |
| **Used by** | Nothing directly |

## Purpose

Prove that when the reader fails, nothing gets approved.

## Tasks

- [ ] Fake provider that always times out
- [ ] Assert retries, then `extraction_failed`, never an approval

## Done when

the failed invoice is visible in the Failed tab.

## Context

- A fake provider that always times out can reuse the seam from branch 20.

---

Previous: [61 · `test/failure-duplicate-email`](61-test-failure-duplicate-email.md) · Next: [63 · `test/failure-concurrent-approve`](63-test-failure-concurrent-approve.md)
