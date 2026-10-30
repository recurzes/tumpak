# 43 · `feat/api-csv-exports`

| | |
|---|---|
| **Branch** | `feat/api-csv-exports` |
| **Type** | `feat` (new behaviour) |
| **Stage** | 8: Review API (roadmap Phase G) |
| **Builds on** | [15 · `feat/db-decision-audit-tables`](../stage-3/15-feat-db-decision-audit-tables.md), [41 · `feat/api-approve-reject`](41-feat-api-approve-reject.md) |
| **Used by** | [53 · `feat/ui-export-buttons`](../stage-9/53-feat-ui-export-buttons.md), [56 · `feat/auth-roles`](../stage-10/56-feat-auth-roles.md) |
| **Cuttable** | Yes, number 4 of 6 in the roadmap's cut order |

## Purpose

Let finance take approved invoices and the audit trail away as files.

## Tasks

- [ ] `GET /exports/approved.csv` and `GET /exports/audit.csv` with a date range
- [ ] Streamed response

## Done when

tests check headers and row counts.

## Context

- Streaming avoids loading the whole export into memory.
- These files get opened in Excel and contain text read from supplier documents, so escape cells starting with `=`, `+`, `-` or `@`.
- Parked: ERP integration and payment scheduling. CSV is the only way out in V1.

---

Previous: [42 · `feat/api-audit-endpoint`](42-feat-api-audit-endpoint.md) · Next: [44 · `feat/ui-scaffold`](../stage-9/44-feat-ui-scaffold.md)
