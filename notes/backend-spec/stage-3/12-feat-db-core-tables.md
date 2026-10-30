# 12 · `feat/db-core-tables`

| | |
|---|---|
| **Branch** | `feat/db-core-tables` |
| **Type** | `feat` (new behaviour) |
| **Stage** | 3: Database (roadmap Phase B) |
| **Builds on** | [03 · `chore/backend-bootstrap`](../stage-1/03-chore-backend-bootstrap.md), [04 · `chore/ci-lint-test`](../stage-1/04-chore-ci-lint-test.md) |
| **Used by** | [13 · `feat/db-po-receipt-tables`](13-feat-db-po-receipt-tables.md), [14 · `feat/db-invoice-tables`](14-feat-db-invoice-tables.md), [55 · `feat/auth-login`](../stage-10/55-feat-auth-login.md) |

## Purpose

Create the first tables and set up the migration tooling.

## Tasks

- [ ] Alembic initialised
- [ ] Migration: `tenants`, `users` (email, password hash, role), `vendors` (name, aliases)
- [ ] `tenant_id` on users and vendors

## Done when

migrate up and down both work on a fresh database.

## Context

- Tenancy is in the schema from the start because the design is one deployment for many companies. The onboarding UI is parked.
- `role` values are `reviewer` and `admin`, per branch 56. Password hashes are filled by argon2 in branch 55.
- `aliases` exists for vendor resolution in branch 31.

---

Previous: [11 · `feat/fake-data-planted-errors`](../stage-2/11-feat-fake-data-planted-errors.md) · Next: [13 · `feat/db-po-receipt-tables`](13-feat-db-po-receipt-tables.md)
