# 57 · `feat/auth-tenant-scoping`

| | |
|---|---|
| **Branch** | `feat/auth-tenant-scoping` |
| **Type** | `feat` (new behaviour) |
| **Stage** | 10: Auth (roadmap Phase I) |
| **Builds on** | [55 · `feat/auth-login`](55-feat-auth-login.md), [56 · `feat/auth-roles`](56-feat-auth-roles.md) |
| **Used by** | Nothing directly |

## Purpose

Make sure one company can never see another company's data.

## Tasks

- [ ] Every query filters by the token's `tenant_id`
- [ ] Test: tenant B cannot fetch tenant A's invoice (404)

## Done when

the cross-tenant test passes on every read and write route.

## Context

- It returns 404 rather than 403, so another tenant's ids can't be probed.
- Multi-tenancy is one of the spec's four "large-scale" traits.
- Background jobs need the invoice's tenant too, even though they have no token.

---

Previous: [56 · `feat/auth-roles`](56-feat-auth-roles.md) · Next: [58 · `feat/auth-service-api-key`](58-feat-auth-service-api-key.md)
