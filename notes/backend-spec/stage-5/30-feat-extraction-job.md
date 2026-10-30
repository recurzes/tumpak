# 30 · `feat/extraction-job`

| | |
|---|---|
| **Branch** | `feat/extraction-job` |
| **Type** | `feat` (new behaviour) |
| **Stage** | 5: Ingestion (roadmap Phase D) |
| **Builds on** | [19 · `feat/pdf-text-extractor`](../stage-4/19-feat-pdf-text-extractor.md), [20 · `feat/extractor-interface`](../stage-4/20-feat-extractor-interface.md), [21 · `feat/pii-strip`](../stage-4/21-feat-pii-strip.md), [23 · `feat/extraction-validation`](../stage-4/23-feat-extraction-validation.md), [26 · `feat/storage-interface`](26-feat-storage-interface.md), [28 · `feat/arq-worker-skeleton`](28-feat-arq-worker-skeleton.md), [29 · `feat/status-machine`](29-feat-status-machine.md) |
| **Used by** | [31 · `feat/duplicate-guard`](31-feat-duplicate-guard.md), [34 · `feat/match-job`](../stage-6/34-feat-match-job.md), [36 · `feat/sweeper`](../stage-6/36-feat-sweeper.md), [60 · `test/failure-kill-worker`](../stage-11/60-test-failure-kill-worker.md), [62 · `test/failure-llm-timeout`](../stage-11/62-test-failure-llm-timeout.md), [66 · `feat/llm-cost-tracking`](../stage-12/66-feat-llm-cost-tracking.md) |

## Purpose

Wire the pieces together so an uploaded PDF gets read in the background.

## Tasks

- [ ] Job: load file, read text, strip PII, extract, validate, save fields and lines
- [ ] Success moves the invoice to `extracted`
- [ ] Failure retries 3 times with backoff, then `extraction_failed` plus audit row

## Done when

an uploaded fake PDF ends up with filled fields, and a broken one ends in `extraction_failed`.

## Context

- Order matters: PII is stripped before the text reaches the extractor.
- The job must be safe to run twice, because the sweeper (36) re-queues stuck invoices and drill 60 kills the worker mid-job.
- Every failure ends visibly, in `extraction_failed` with an audit row. It never ends in approval.

---

Previous: [29 · `feat/status-machine`](29-feat-status-machine.md) · Next: [31 · `feat/duplicate-guard`](31-feat-duplicate-guard.md)
