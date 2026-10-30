# 21 · `feat/pii-strip`

| | |
|---|---|
| **Branch** | `feat/pii-strip` |
| **Type** | `feat` (new behaviour) |
| **Stage** | 4: Reading documents (roadmap Phase C) |
| **Builds on** | [03 · `chore/backend-bootstrap`](../stage-1/03-chore-backend-bootstrap.md) |
| **Used by** | [22 · `feat/llm-extractor`](22-feat-llm-extractor.md), [30 · `feat/extraction-job`](../stage-5/30-feat-extraction-job.md) |

## Purpose

Strip personal contact details before any text leaves the system.

## Tasks

- [ ] Function that removes emails and phone numbers from text (including `+63` and `09xx` formats)
- [ ] Must not touch invoice numbers, dates or amounts
- [ ] Tests for each case, including numbers that look like phones but are amounts

## Done when

tests green.

## Context

- Why it exists: the owner is worried about sending company data to third-party AI, and the spec treats that as a hard constraint. The project should be able to show exactly what is sent and what is stored.
- The risk runs both ways: leaking a phone number, and corrupting an amount that looks like one. Corrupting an amount would break matching.
- Scope is emails and phone numbers only. Names, addresses and tax IDs aren't covered.

---

Previous: [20 · `feat/extractor-interface`](20-feat-extractor-interface.md) · Next: [22 · `feat/llm-extractor`](22-feat-llm-extractor.md)
