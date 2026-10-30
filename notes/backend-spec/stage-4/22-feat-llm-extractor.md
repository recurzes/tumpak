# 22 · `feat/llm-extractor`

| | |
|---|---|
| **Branch** | `feat/llm-extractor` |
| **Type** | `feat` (new behaviour) |
| **Stage** | 4: Reading documents (roadmap Phase C) |
| **Builds on** | [20 · `feat/extractor-interface`](20-feat-extractor-interface.md), [21 · `feat/pii-strip`](21-feat-pii-strip.md) |
| **Used by** | [23 · `feat/extraction-validation`](23-feat-extraction-validation.md), [25 · `feat/accuracy-report`](25-feat-accuracy-report.md), [62 · `test/failure-llm-timeout`](../stage-11/62-test-failure-llm-timeout.md), [66 · `feat/llm-cost-tracking`](../stage-12/66-feat-llm-cost-tracking.md) |

## Purpose

Connect the real reader: invoice text in, structured JSON out.

## Tasks

- [ ] Prompt with the JSON schema for an invoice
- [ ] Adapter for one provider; API key from environment
- [ ] Timeout and one retry; never log the invoice text

## Done when

one real invoice text comes back as valid JSON.

## Context

- The LLM only reads the document. It never decides on approval.
- "Never log the invoice text" is extended to amounts and vendor names in branch 64.
- This branch's one retry stacks with the job-level retries in branch 30, so one bad invoice can cost several LLM calls. Keep that in mind when choosing timeouts.

## Spec gaps

Not settled by the roadmap or architecture spec. Decide these before or during the branch.

- The spec's client hasn't approved sending data to an LLM provider, and self-hosted LLM is parked. On real client documents this is a go/no-go decision, not a technical one.

---

Previous: [21 · `feat/pii-strip`](21-feat-pii-strip.md) · Next: [23 · `feat/extraction-validation`](23-feat-extraction-validation.md)
