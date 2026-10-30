# 58 · `feat/auth-service-api-key`

| | |
|---|---|
| **Branch** | `feat/auth-service-api-key` |
| **Type** | `feat` (new behaviour) |
| **Stage** | 10: Auth (roadmap Phase I) |
| **Builds on** | [37 · `feat/ingest-email-endpoint`](../stage-7/37-feat-ingest-email-endpoint.md), [38 · `feat/n8n-email-workflow`](../stage-7/38-feat-n8n-email-workflow.md), [56 · `feat/auth-roles`](56-feat-auth-roles.md) |
| **Used by** | [61 · `test/failure-duplicate-email`](../stage-11/61-test-failure-duplicate-email.md) |

## Purpose

Give n8n a proper credential instead of the shared secret.

## Tasks

- [ ] `POST /admin/api-keys`: hashed in the database, shown once
- [ ] `/ingest/email` requires the key; remove the shared secret from branch 37
- [ ] Update the n8n workflow credential

## Done when

the email test from branch 38 still works with the new key.

## Context

- Store only the hash. The key is shown once at creation.
- The key must identify its tenant, which is how email intake gets a tenant under branch 57's rules.

## Spec gaps

Not settled by the roadmap or architecture spec. Decide these before or during the branch.

- **Missing table:** the 13 entities in stage 3 don't include API keys, so this branch needs its own migration.
- Revoking a key isn't mentioned.

---

Previous: [57 · `feat/auth-tenant-scoping`](57-feat-auth-tenant-scoping.md) · Next: [59 · `feat/ui-login`](59-feat-ui-login.md)
