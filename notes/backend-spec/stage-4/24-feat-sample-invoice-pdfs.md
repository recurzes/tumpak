# 24 · `feat/sample-invoice-pdfs`

| | |
|---|---|
| **Branch** | `feat/sample-invoice-pdfs` |
| **Type** | `feat` (new behaviour) |
| **Stage** | 4: Reading documents (roadmap Phase C) |
| **Builds on** | [10 · `feat/fake-data-generator`](../stage-2/10-feat-fake-data-generator.md), [11 · `feat/fake-data-planted-errors`](../stage-2/11-feat-fake-data-planted-errors.md) |
| **Used by** | [25 · `feat/accuracy-report`](25-feat-accuracy-report.md), [72 · `test/e2e-50-batch`](../stage-13/72-test-e2e-50-batch.md) |

## Purpose

Build a realistic test set with known correct answers.

## Tasks

- [ ] Render 30 PDFs from the fake data
- [ ] Make 10 of them scan-style with noise
- [ ] Keep the truth JSON next to each PDF

## Done when

30 PDFs and 30 truth files exist, and one PDF opens correctly.

## Context

- The truth JSON is what makes branch 25's field accuracy measurable.
- The architecture spec also suggests trying the client's 30 worst real invoices before they commit, if samples become available.

## Spec gaps

Not settled by the roadmap or architecture spec. Decide these before or during the branch.

- **PDF count:** only 30 PDFs are rendered here, but branch 72 uploads "the 50 fake PDFs". The simplest fix is to render all 50 here and score accuracy on 30.

---

Previous: [23 · `feat/extraction-validation`](23-feat-extraction-validation.md) · Next: [25 · `feat/accuracy-report`](25-feat-accuracy-report.md)
