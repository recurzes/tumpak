# 15 · `feat/db-decision-audit-tables`

| | |
|---|---|
| **Branch** | `feat/db-decision-audit-tables` |
| **Type** | `feat` (new behaviour) |
| **Stage** | 3: Database (roadmap Phase B) |
| **Builds on** | [14 · `feat/db-invoice-tables`](14-feat-db-invoice-tables.md) |
| **Used by** | [16 · `feat/audit-writer`](16-feat-audit-writer.md), [17 · `feat/db-seed-script`](17-feat-db-seed-script.md), [34 · `feat/match-job`](../stage-6/34-feat-match-job.md), [39 · `feat/api-invoice-list`](../stage-8/39-feat-api-invoice-list.md), [40 · `feat/api-invoice-detail`](../stage-8/40-feat-api-invoice-detail.md), [43 · `feat/api-csv-exports`](../stage-8/43-feat-api-csv-exports.md), [67 · `feat/metrics-view`](../stage-12/67-feat-metrics-view.md) |

## Purpose

Add the tables that make every decision explainable afterwards.

## Tasks

- [ ] `match_results` (outcome, reason codes, details per reason, rules used)
- [ ] `decisions` (decided by user or `system`, action, note)
- [ ] `audit_log`, append-only (a trigger blocks update and delete)
- [ ] Partial index on invoices where status is `exception`; index on `audit_log(invoice_id)`

## Done when

a test proves an audit row cannot be updated or deleted.

## Context

- Architecture spec requirement: every decision goes in the audit log, and it records who or what decided and why.
- `match_results` is one-to-many with invoices: each re-match adds a row and the latest counts (35).
- Per-reason details (line, expected, actual, from branch 34) later feed the plain-language labels (46) and cell highlights (48).
- The partial index on `exception` serves the queue query in branch 39.

---

Previous: [14 · `feat/db-invoice-tables`](14-feat-db-invoice-tables.md) · Next: [16 · `feat/audit-writer`](16-feat-audit-writer.md)
