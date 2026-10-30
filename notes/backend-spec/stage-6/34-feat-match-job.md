# 34 · `feat/match-job`

| | |
|---|---|
| **Branch** | `feat/match-job` |
| **Type** | `feat` (new behaviour) |
| **Stage** | 6: Matching wired (roadmap Phase E) |
| **Builds on** | [09 · `feat/match-orchestrator`](../stage-2/09-feat-match-orchestrator.md), [15 · `feat/db-decision-audit-tables`](../stage-3/15-feat-db-decision-audit-tables.md), [16 · `feat/audit-writer`](../stage-3/16-feat-audit-writer.md), [29 · `feat/status-machine`](../stage-5/29-feat-status-machine.md), [30 · `feat/extraction-job`](../stage-5/30-feat-extraction-job.md), [31 · `feat/duplicate-guard`](../stage-5/31-feat-duplicate-guard.md), [33 · `feat/csv-import-receipts`](33-feat-csv-import-receipts.md) |
| **Used by** | [35 · `feat/awaiting-receipt-rematch`](35-feat-awaiting-receipt-rematch.md), [39 · `feat/api-invoice-list`](../stage-8/39-feat-api-invoice-list.md), [40 · `feat/api-invoice-detail`](../stage-8/40-feat-api-invoice-detail.md), [48 · `feat/ui-line-comparison`](../stage-9/48-feat-ui-line-comparison.md), [67 · `feat/metrics-view`](../stage-12/67-feat-metrics-view.md), [72 · `test/e2e-50-batch`](../stage-13/72-test-e2e-50-batch.md) |

## Purpose

Connect the engine to real data. This is the moment the system starts making decisions.

## Tasks

- [ ] Runs after extraction succeeds
- [ ] Loads the PO and receipts, calls `match_invoice`
- [ ] In one transaction: match result with per-reason details (line, expected, actual), status change, a `system` approval decision if clean, audit row

## Done when

the seeded batch of 50 ends with outcomes that equal the planted labels.

## Context

- The single transaction is the guarantee: a decision can't exist without its audit row, or a status change without its match result.
- The per-reason details written here (line, expected, actual) feed the UI in branches 46 and 48.
- PO lookup uses the PO number printed on the invoice, within the tenant.

---

Previous: [33 · `feat/csv-import-receipts`](33-feat-csv-import-receipts.md) · Next: [35 · `feat/awaiting-receipt-rematch`](35-feat-awaiting-receipt-rematch.md)
