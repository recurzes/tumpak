# 25 · `feat/accuracy-report`

| | |
|---|---|
| **Branch** | `feat/accuracy-report` |
| **Type** | `feat` (new behaviour) |
| **Stage** | 4: Reading documents (roadmap Phase C) |
| **Builds on** | [19 · `feat/pdf-text-extractor`](19-feat-pdf-text-extractor.md), [22 · `feat/llm-extractor`](22-feat-llm-extractor.md), [23 · `feat/extraction-validation`](23-feat-extraction-validation.md), [24 · `feat/sample-invoice-pdfs`](24-feat-sample-invoice-pdfs.md) |
| **Used by** | Nothing directly |

## Purpose

Measure how accurate reading really is, and choose the provider from the numbers.

## Tasks

- [ ] Script runs the extractor on all 30 PDFs
- [ ] Compares each field with the truth and prints per-field accuracy
- [ ] Pick the LLM provider from the numbers and note it in the spec's decision log

## Done when

the report prints and the provider choice is written down.

## Context

- This branch answers the skeptical AP supervisor's question with data, broken down field by field.
- Running it costs real API money, and more for each provider compared.

## Spec gaps

Not settled by the roadmap or architecture spec. Decide these before or during the branch.

- **One adapter:** branch 22 builds an adapter for one provider, but choosing "from the numbers" needs at least two. Add a second adapter here or in 22.
- **Missing decision log:** this branch writes to "the spec's decision log", but `Tumpak Architecture Spec.md` has no such section. Add one. The roadmap's own change list goes there too.

---

Previous: [24 · `feat/sample-invoice-pdfs`](24-feat-sample-invoice-pdfs.md) · Next: [26 · `feat/storage-interface`](../stage-5/26-feat-storage-interface.md)
