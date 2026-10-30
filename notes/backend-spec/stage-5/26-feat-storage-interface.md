# 26 · `feat/storage-interface`

| | |
|---|---|
| **Branch** | `feat/storage-interface` |
| **Type** | `feat` (new behaviour) |
| **Stage** | 5: Ingestion (roadmap Phase D) |
| **Builds on** | [03 · `chore/backend-bootstrap`](../stage-1/03-chore-backend-bootstrap.md) |
| **Used by** | [27 · `feat/ingest-upload-endpoint`](27-feat-ingest-upload-endpoint.md), [30 · `feat/extraction-job`](30-feat-extraction-job.md) |

## Purpose

Save invoice files through a small interface instead of scattering file paths around.

## Tasks

- [ ] `Storage` protocol with a disk implementation
- [ ] Files stored at `tenant/hash`

## Done when

a test saves and reads back a file.

## Context

- `tenant/hash` means the same file is stored once per tenant, and it matches the dedupe key in branch 14.
- The directory it writes to becomes the PDF volume backed up in branch 71.

---

Previous: [25 · `feat/accuracy-report`](../stage-4/25-feat-accuracy-report.md) · Next: [27 · `feat/ingest-upload-endpoint`](27-feat-ingest-upload-endpoint.md)
