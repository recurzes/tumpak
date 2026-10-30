# 19 · `feat/pdf-text-extractor`

| | |
|---|---|
| **Branch** | `feat/pdf-text-extractor` |
| **Type** | `feat` (new behaviour) |
| **Stage** | 4: Reading documents (roadmap Phase C) |
| **Builds on** | [18 · `spike/pdf-text-ocr`](18-spike-pdf-text-ocr.md) |
| **Used by** | [25 · `feat/accuracy-report`](25-feat-accuracy-report.md), [30 · `feat/extraction-job`](../stage-5/30-feat-extraction-job.md) |

## Purpose

Turn the spike's finding into the function every document passes through.

## Tasks

- [ ] `read_pdf_text(path)`: text layer first, OCR if the text is too short
- [ ] The 3 spike PDFs become test fixtures

## Done when

a test reads all 3 and returns non-empty text.

## Context

- The "too short" threshold comes from the spike's findings.
- The fixtures get committed, so don't use real client invoices.

---

Previous: [18 · `spike/pdf-text-ocr`](18-spike-pdf-text-ocr.md) · Next: [20 · `feat/extractor-interface`](20-feat-extractor-interface.md)
