# 29 · `feat/status-machine`

| | |
|---|---|
| **Branch** | `feat/status-machine` |
| **Type** | `feat` (new behaviour) |
| **Stage** | 5: Ingestion (roadmap Phase D) |
| **Builds on** | [14 · `feat/db-invoice-tables`](../stage-3/14-feat-db-invoice-tables.md), [16 · `feat/audit-writer`](../stage-3/16-feat-audit-writer.md) |
| **Used by** | [30 · `feat/extraction-job`](30-feat-extraction-job.md), [34 · `feat/match-job`](../stage-6/34-feat-match-job.md), [36 · `feat/sweeper`](../stage-6/36-feat-sweeper.md), [41 · `feat/api-approve-reject`](../stage-8/41-feat-api-approve-reject.md) |

## Purpose

Have one place that decides which status changes are legal, and audit every one.

## Tasks

- [ ] One table of allowed status changes
- [ ] `transition(invoice, to)` raises on an illegal change and writes an audit row
- [ ] Tests for every legal and a few illegal moves

## Done when

tests green.

## Context

- Moves that later branches need (my reading, not listed in the roadmap): `queued → processing`, `processing → extracted`, `processing → extraction_failed`, `processing → queued` (36), `extracted → duplicate` (31), `extracted → approved | exception | awaiting_receipt` (34), `awaiting_receipt → approved | exception` (35), `exception → approved | rejected` (41).

## Spec gaps

Not settled by the roadmap or architecture spec. Decide these before or during the branch.

- Nothing says whether `extraction_failed` can be retried by a person, or is a dead end.

---

Previous: [28 · `feat/arq-worker-skeleton`](28-feat-arq-worker-skeleton.md) · Next: [30 · `feat/extraction-job`](30-feat-extraction-job.md)
