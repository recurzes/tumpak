# 35 · `feat/awaiting-receipt-rematch`

| | |
|---|---|
| **Branch** | `feat/awaiting-receipt-rematch` |
| **Type** | `feat` (new behaviour) |
| **Stage** | 6: Matching wired (roadmap Phase E) |
| **Builds on** | [33 · `feat/csv-import-receipts`](33-feat-csv-import-receipts.md), [34 · `feat/match-job`](34-feat-match-job.md) |
| **Used by** | Nothing directly |

## Purpose

Handle the normal case where the invoice arrives before the goods are encoded.

## Tasks

- [ ] Importing receipts re-queues matching for invoices in `awaiting_receipt` on those POs
- [ ] Each re-match adds a new match result; the latest counts

## Done when

a waiting invoice becomes approved after its receipt is imported.

## Context

- Queue the re-match after the import commits, so that the job can see the new receipts.
- A re-match can also move an invoice to `exception`, for example if the receipt is short.

---

Previous: [34 · `feat/match-job`](34-feat-match-job.md) · Next: [36 · `feat/sweeper`](36-feat-sweeper.md)
