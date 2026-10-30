# 04 · `chore/ci-lint-test`

| | |
|---|---|
| **Branch** | `chore/ci-lint-test` |
| **Type** | `chore` (setup) |
| **Stage** | 1: Setup (roadmap Phase 0) |
| **Builds on** | [03 · `chore/backend-bootstrap`](03-chore-backend-bootstrap.md) |
| **Used by** | [12 · `feat/db-core-tables`](../stage-3/12-feat-db-core-tables.md) |

## Purpose

Make the project check itself on every push, so `main` stays green.

## Tasks

- [ ] Workflow runs `ruff` and `pytest` on every push
- [ ] Postgres service container available to tests

## Done when

a push shows a green check.

## Context

- The Postgres service container is needed from branch 12 onward, when tests start touching real tables.
- Branch 19 adds OCR tests, so the CI image will need Tesseract by then.

## Spec gaps

Not settled by the roadmap or architecture spec. Decide these before or during the branch.

- The roadmap says "workflow" but never names a CI provider. Decide this when you add the remote.

---

Previous: [03 · `chore/backend-bootstrap`](03-chore-backend-bootstrap.md) · Next: [05 · `feat/domain-types`](../stage-2/05-feat-domain-types.md)
