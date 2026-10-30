# 55 · `feat/auth-login`

| | |
|---|---|
| **Branch** | `feat/auth-login` |
| **Type** | `feat` (new behaviour) |
| **Stage** | 10: Auth (roadmap Phase I) |
| **Builds on** | [12 · `feat/db-core-tables`](../stage-3/12-feat-db-core-tables.md) |
| **Used by** | [56 · `feat/auth-roles`](56-feat-auth-roles.md), [57 · `feat/auth-tenant-scoping`](57-feat-auth-tenant-scoping.md), [59 · `feat/ui-login`](59-feat-ui-login.md) |

## Purpose

Introduce identity: who is making this request?

## Tasks

- [ ] `POST /auth/login`, `argon2` password hashes, short-lived JWT
- [ ] `GET /me`
- [ ] CLI command to create a user

## Done when

a test logs in and `/me` returns the role.

## Context

- The token carries the role and `tenant_id`, which branches 56 and 57 rely on.
- Use the same error for an unknown email and a wrong password.
- The user CLI is the only way to create users. An onboarding UI is parked.

## Spec gaps

Not settled by the roadmap or architecture spec. Decide these before or during the branch.

- Token lifetime isn't specified, and login rate limiting isn't mentioned.

---

Previous: [54 · `feat/ui-empty-error-states`](../stage-9/54-feat-ui-empty-error-states.md) · Next: [56 · `feat/auth-roles`](56-feat-auth-roles.md)
