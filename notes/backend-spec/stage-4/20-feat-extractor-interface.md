# 20 · `feat/extractor-interface`

| | |
|---|---|
| **Branch** | `feat/extractor-interface` |
| **Type** | `feat` (new behaviour) |
| **Stage** | 4: Reading documents (roadmap Phase C) |
| **Builds on** | [03 · `chore/backend-bootstrap`](../stage-1/03-chore-backend-bootstrap.md), [05 · `feat/domain-types`](../stage-2/05-feat-domain-types.md) |
| **Used by** | [22 · `feat/llm-extractor`](22-feat-llm-extractor.md), [30 · `feat/extraction-job`](../stage-5/30-feat-extraction-job.md), [62 · `test/failure-llm-timeout`](../stage-11/62-test-failure-llm-timeout.md) |

## Purpose

Put a seam between the app and any LLM, so tests and drills run without network or cost.

## Tasks

- [ ] `Extractor` protocol: text in, invoice draft out
- [ ] `FakeExtractor` for tests
- [ ] Environment switch to choose the extractor

## Done when

the app runs with the fake extractor selected.

## Context

- `FakeExtractor` is reused by the extraction job's tests (30) and the failure drills (62).
- Add the switch variable to `.env.example`.

---

Previous: [19 · `feat/pdf-text-extractor`](19-feat-pdf-text-extractor.md) · Next: [21 · `feat/pii-strip`](21-feat-pii-strip.md)
