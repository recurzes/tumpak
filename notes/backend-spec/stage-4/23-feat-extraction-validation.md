# 23 · `feat/extraction-validation`

| | |
|---|---|
| **Branch** | `feat/extraction-validation` |
| **Type** | `feat` (new behaviour) |
| **Stage** | 4: Reading documents (roadmap Phase C) |
| **Builds on** | [05 · `feat/domain-types`](../stage-2/05-feat-domain-types.md), [22 · `feat/llm-extractor`](22-feat-llm-extractor.md) |
| **Used by** | [25 · `feat/accuracy-report`](25-feat-accuracy-report.md), [30 · `feat/extraction-job`](../stage-5/30-feat-extraction-job.md) |

## Purpose

Stop bad readings before they reach money logic.

## Tasks

- [ ] Validate the JSON with `pydantic`
- [ ] Cross-check: lines sum to subtotal, subtotal plus tax equals total
- [ ] Any failure returns `EXTRACTION_UNRELIABLE`
- [ ] Test the "8 read as B" case (`BO,000`) and a bad sum

## Done when

bad inputs are rejected, good ones pass.

## Context

- The `BO,000` case is the client's real complaint about their previous tool, so this test is the most important one in the branch.
- The cross-checks catch errors that parse fine but are wrong, such as a misread digit in a valid number.

## Spec gaps

Not settled by the roadmap or architecture spec. Decide these before or during the branch.

- **Rounding:** nothing says whether the sums must match exactly or within a small rounding allowance. Real invoices are often a centavo off.
- **Status mapping:** no status is named for `EXTRACTION_UNRELIABLE`. Branch 30 only describes retries then `extraction_failed`, and `match_results` isn't written until branch 34. Decide where this code gets stored, and whether a validation failure should burn retries at all.

---

Previous: [22 · `feat/llm-extractor`](22-feat-llm-extractor.md) · Next: [24 · `feat/sample-invoice-pdfs`](24-feat-sample-invoice-pdfs.md)
