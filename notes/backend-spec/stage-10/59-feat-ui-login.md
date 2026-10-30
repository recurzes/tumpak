# 59 · `feat/ui-login`

| | |
|---|---|
| **Branch** | `feat/ui-login` |
| **Type** | `feat` (new behaviour) |
| **Stage** | 10: Auth (roadmap Phase I) |
| **Builds on** | [44 · `feat/ui-scaffold`](../stage-9/44-feat-ui-scaffold.md), [55 · `feat/auth-login`](55-feat-auth-login.md), [56 · `feat/auth-roles`](56-feat-auth-roles.md) |
| **Used by** | Nothing directly |

## Purpose

Put a login in front of the screen.

## Tasks

- [ ] Login page, token storage, header on every request
- [ ] Redirect to login on 401; logout; hide admin-only items from reviewers

## Done when

a reviewer logs in and cannot see admin items.

## Context

- This is the last step before the API can safely be exposed, per this stage's milestone.

## Spec gaps

Not settled by the roadmap or architecture spec. Decide these before or during the branch.

- **Admin items:** no earlier UI branch builds an admin-only item, since imports are API-only, so there may be nothing to hide yet. Decide what counts, or whether exports and upload should be admin-only.
- Where the token lives isn't specified. In-memory is safer against XSS but is lost on refresh, while `localStorage` is the reverse.

---

Previous: [58 · `feat/auth-service-api-key`](58-feat-auth-service-api-key.md) · Next: [60 · `test/failure-kill-worker`](../stage-11/60-test-failure-kill-worker.md)
