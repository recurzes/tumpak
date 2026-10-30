# 10 · `feat/fake-data-generator`

| | |
|---|---|
| **Branch** | `feat/fake-data-generator` |
| **Type** | `feat` (new behaviour) |
| **Stage** | 2: The brain (roadmap Phase A) |
| **Builds on** | [05 · `feat/domain-types`](05-feat-domain-types.md), [09 · `feat/match-orchestrator`](09-feat-match-orchestrator.md) |
| **Used by** | [11 · `feat/fake-data-planted-errors`](11-feat-fake-data-planted-errors.md), [24 · `feat/sample-invoice-pdfs`](../stage-4/24-feat-sample-invoice-pdfs.md) |

## Purpose

Generate a repeatable, known-good dataset to test the engine against.

## Tasks

- [ ] Seeded generator (same seed, same data): 5 vendors, 50 POs with 1 to 5 lines, receipts, matching clean invoices
- [ ] Writes JSON files to `data/fake/`
- [ ] Test: all 50 clean invoices come back `clean`

## Done when

the test passes and running it twice gives identical files.

## Context

- Everything downstream reuses this data: the seed script (17), the sample PDFs (24), the match job (34) and the live end-to-end run (72).
- "Identical files on two runs" also means no `now()` in the output. Derive dates from the seed.

---

Previous: [09 · `feat/match-orchestrator`](09-feat-match-orchestrator.md) · Next: [11 · `feat/fake-data-planted-errors`](11-feat-fake-data-planted-errors.md)
