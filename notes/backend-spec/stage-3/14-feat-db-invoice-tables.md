# 14 · `feat/db-invoice-tables`

| | |
|---|---|
| **Branch** | `feat/db-invoice-tables` |
| **Type** | `feat` (new behaviour) |
| **Stage** | 3: Database (roadmap Phase B) |
| **Builds on** | [12 · `feat/db-core-tables`](12-feat-db-core-tables.md), [13 · `feat/db-po-receipt-tables`](13-feat-db-po-receipt-tables.md) |
| **Used by** | [15 · `feat/db-decision-audit-tables`](15-feat-db-decision-audit-tables.md), [17 · `feat/db-seed-script`](17-feat-db-seed-script.md), [27 · `feat/ingest-upload-endpoint`](../stage-5/27-feat-ingest-upload-endpoint.md), [29 · `feat/status-machine`](../stage-5/29-feat-status-machine.md) |

## Purpose

Store the third paper, and the two database guarantees behind "the same invoice never gets in twice".

## Tasks

- [ ] `source_documents` (file hash unique per tenant, storage key, source, sender, received at)
- [ ] `invoices` with `status`, `version`, and nullable vendor and invoice number until extracted
- [ ] Statuses: `queued`, `processing`, `extracted`, `extraction_failed`, `awaiting_receipt`, `exception`, `approved`, `rejected`, `duplicate`
- [ ] `invoice_lines`
- [ ] Partial unique index on `(tenant_id, vendor_id, invoice_number)` where both are set

## Done when

a test proves the second insert of the same vendor and invoice number fails.

## Context

- There are two dedupe layers: the same file (hash, branch 27) and the same vendor + invoice number from a different file (branch 31).
- Vendor and invoice number are nullable because the row is created at upload, before anything has been read. `version` drives the 409 in branch 41.
- `extracted` and `duplicate` are additions over the architecture spec, listed in the roadmap's change log.

## Spec gaps

Not settled by the roadmap or architecture spec. Decide these before or during the branch.

- **Duplicate pointer:** branch 31 marks a row `duplicate` "pointing at the original", but no such column is listed here.
- **Index clash:** a duplicate row carrying the same vendor and invoice number would violate this partial unique index. Either exclude `status = 'duplicate'` from the index or leave those fields null on duplicate rows.
- **Other columns later branches need:** the printed PO number (34) and a timestamp for how long an invoice has been in a status (36).

---

Previous: [13 · `feat/db-po-receipt-tables`](13-feat-db-po-receipt-tables.md) · Next: [15 · `feat/db-decision-audit-tables`](15-feat-db-decision-audit-tables.md)
