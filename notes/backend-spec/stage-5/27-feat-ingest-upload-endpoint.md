# 27 · `feat/ingest-upload-endpoint`

| | |
|---|---|
| **Branch** | `feat/ingest-upload-endpoint` |
| **Type** | `feat` (new behaviour) |
| **Stage** | 5: Ingestion (roadmap Phase D) |
| **Builds on** | [14 · `feat/db-invoice-tables`](../stage-3/14-feat-db-invoice-tables.md), [26 · `feat/storage-interface`](26-feat-storage-interface.md) |
| **Used by** | [28 · `feat/arq-worker-skeleton`](28-feat-arq-worker-skeleton.md), [37 · `feat/ingest-email-endpoint`](../stage-7/37-feat-ingest-email-endpoint.md), [51 · `feat/ui-upload-button`](../stage-9/51-feat-ui-upload-button.md), [56 · `feat/auth-roles`](../stage-10/56-feat-auth-roles.md) |

## Purpose

Build the first real entry point: a PDF comes in and a tracked invoice exists.

## Tasks

- [ ] `POST /invoices/upload`: PDF only, 10 MB limit
- [ ] Hash the file, store it, create a source document and an invoice in `queued`
- [ ] New file returns 202; the same file again returns 200 with the existing id
- [ ] Temporary guard: only reachable from localhost

## Done when

uploading the same PDF twice creates one invoice.

## Context

- Idempotent ingestion is one of the spec's four "large-scale" traits: the same file twice never creates two invoices.
- Rely on the unique hash in the database, so two simultaneous uploads of one file still produce one invoice.
- This is a trust boundary. Check the file really is a PDF, not just what its filename or content type claims.
- The localhost guard is removed in branch 56.

## Spec gaps

Not settled by the roadmap or architecture spec. Decide these before or during the branch.

- There's no login until branch 55, so nothing says which tenant an upload belongs to. Until then it has to be a fixed value, such as the seeded tenant.

---

Previous: [26 · `feat/storage-interface`](26-feat-storage-interface.md) · Next: [28 · `feat/arq-worker-skeleton`](28-feat-arq-worker-skeleton.md)
