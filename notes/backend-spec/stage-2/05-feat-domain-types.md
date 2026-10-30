# 05 · `feat/domain-types`

| | |
|---|---|
| **Branch** | `feat/domain-types` |
| **Type** | `feat` (new behaviour) |
| **Stage** | 2: The brain (roadmap Phase A) |
| **Builds on** | [03 · `chore/backend-bootstrap`](../stage-1/03-chore-backend-bootstrap.md) |
| **Used by** | [06 · `feat/match-price-check`](06-feat-match-price-check.md), [07 · `feat/match-quantity-check`](07-feat-match-quantity-check.md), [08 · `feat/match-total-check`](08-feat-match-total-check.md), [10 · `feat/fake-data-generator`](10-feat-fake-data-generator.md), [20 · `feat/extractor-interface`](../stage-4/20-feat-extractor-interface.md), [23 · `feat/extraction-validation`](../stage-4/23-feat-extraction-validation.md) |

## Purpose

Define the shapes the whole matching engine speaks: documents, tolerances, reason codes and outcomes.

## Tasks

- [ ] `pydantic` models: `Invoice` (with the PO number printed on it), `InvoiceLine`, `PurchaseOrder`, `POLine`, `GoodsReceipt`, `GRNLine`
- [ ] `Tolerances` model (defaults: price 2%, total 1%)
- [ ] `ReasonCode` enum: `PRICE_OVER_TOLERANCE`, `QTY_OVER_RECEIVED`, `TOTAL_OVER_TOLERANCE`, `DUPLICATE`, `PO_NOT_FOUND`, `VENDOR_UNKNOWN`, `EXTRACTION_UNRELIABLE`, `NO_RECEIPT`
- [ ] `Outcome` enum: `clean`, `exception`, `awaiting_receipt`
- [ ] All money and quantity fields are `Decimal`

## Done when

a test builds one of each model.

## Context

- The invoice carries the PO number *as printed on it*. That is how branch 34 finds the PO later.
- Where each reason code gets produced: `PRICE_OVER_TOLERANCE` (06), `QTY_OVER_RECEIVED` (07), `TOTAL_OVER_TOLERANCE` (08), `PO_NOT_FOUND` and `NO_RECEIPT` (09), `EXTRACTION_UNRELIABLE` (23), `VENDOR_UNKNOWN` and `DUPLICATE` (31).
- Tolerances are one global set of defaults in V1. Per-vendor tolerances are parked, even though the architecture spec lists them as build item 12.

## Spec gaps

Not settled by the roadmap or architecture spec. Decide these before or during the branch.

- The roadmap names the models but not their fields. The fields have to cover everything branches 06 to 09 and 23 need: line identity, quantity, unit price, subtotal, tax and total.

---

Previous: [04 · `chore/ci-lint-test`](../stage-1/04-chore-ci-lint-test.md) · Next: [06 · `feat/match-price-check`](06-feat-match-price-check.md)
