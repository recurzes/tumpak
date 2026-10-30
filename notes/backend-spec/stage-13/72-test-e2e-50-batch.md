# 72 · `test/e2e-50-batch`

| | |
|---|---|
| **Branch** | `test/e2e-50-batch` |
| **Type** | `test` (drills) |
| **Stage** | 13: Ship (roadmap Phase L) |
| **Builds on** | [24 · `feat/sample-invoice-pdfs`](../stage-4/24-feat-sample-invoice-pdfs.md), [34 · `feat/match-job`](../stage-6/34-feat-match-job.md), [56 · `feat/auth-roles`](../stage-10/56-feat-auth-roles.md), [70 · `chore/dokploy-deploy`](70-chore-dokploy-deploy.md) |
| **Used by** | [73 · `docs/readme`](73-docs-readme.md), [74 · `docs/demo-script`](74-docs-demo-script.md) |

## Purpose

Run the spec's main done criterion against the real, deployed system.

## Tasks

- [ ] Script uploads the 50 fake PDFs to the live URL and waits
- [ ] Checks outcome counts and that every planted error has its reason

## Done when

the script passes against the live site.

## Context

- Architecture spec: a batch of 50 runs end to end, and planted errors land in the exception queue with the right reason.
- The live system needs POs and receipts imported first, and the script needs a login.

## Spec gaps

Not settled by the roadmap or architecture spec. Decide these before or during the branch.

- **PDF count:** see branch 24, which only renders 30.
- **Extractor:** it isn't stated whether this runs on the real LLM or the fake one. With the real one, a single misread can fail the exact-count check, so decide how to treat that.

---

Previous: [71 · `chore/backups`](71-chore-backups.md) · Next: [73 · `docs/readme`](73-docs-readme.md)
