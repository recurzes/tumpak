# 46 · `feat/ui-reason-labels`

| | |
|---|---|
| **Branch** | `feat/ui-reason-labels` |
| **Type** | `feat` (new behaviour) |
| **Stage** | 9: Review screen (roadmap Phase H) |
| **Builds on** | [39 · `feat/api-invoice-list`](../stage-8/39-feat-api-invoice-list.md), [40 · `feat/api-invoice-detail`](../stage-8/40-feat-api-invoice-detail.md), [45 · `feat/ui-queue-list`](45-feat-ui-queue-list.md) |
| **Used by** | Nothing directly |

## Purpose

Replace codes with sentences a clerk can act on.

## Tasks

- [ ] Turn each reason code into a plain sentence using the match details (example: "Price is 3.4% above PO")
- [ ] Show them as badges in the list and detail

## Done when

no raw code like `PRICE_OVER_TOLERANCE` is visible anywhere.

## Context

- Every one of the eight reason codes needs a sentence, and the sentence is built from the match details written in branch 34.
- Don't convey meaning through badge color alone.

---

Previous: [45 · `feat/ui-queue-list`](45-feat-ui-queue-list.md) · Next: [47 · `feat/ui-detail-layout`](47-feat-ui-detail-layout.md)
