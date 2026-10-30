# 18 · `spike/pdf-text-ocr`

| | |
|---|---|
| **Branch** | `spike/pdf-text-ocr` |
| **Type** | `spike` (throwaway learning) |
| **Stage** | 4: Reading documents (roadmap Phase C) |
| **Builds on** | [01 · `chore/repo-skeleton`](../stage-1/01-chore-repo-skeleton.md) |
| **Used by** | [19 · `feat/pdf-text-extractor`](19-feat-pdf-text-extractor.md) |

## Purpose

Learn which PDFs need OCR before designing the reader. The output is notes, not code.

## Tasks

- [ ] Get 3 sample PDFs: one digital, one scan-style, one messy
- [ ] Run PyMuPDF text extraction and Tesseract OCR on each
- [ ] Write findings in `docs/spike-ocr.md`: what worked, what failed, how slow

## Done when

you know which kinds of PDF need OCR. Merge only the notes.

## Context

- Keep the client's history in mind: their last OCR tool read 8 as B (`BO,000`) and was dropped within a week, so trust is low.
- Tesseract is a system package, not a Python one. This affects CI (04) and the production image (69), so note the install steps.
- Viber photos and paper are parked for V1, so PDFs are the only input here.

---

Previous: [17 · `feat/db-seed-script`](../stage-3/17-feat-db-seed-script.md) · Next: [19 · `feat/pdf-text-extractor`](19-feat-pdf-text-extractor.md)
