# 64 · `feat/observability`

| | |
|---|---|
| **Branch** | `feat/observability` |
| **Type** | `feat` (new behaviour) |
| **Stage** | 11: Hardening (roadmap Phase J) |
| **Builds on** | [03 · `chore/backend-bootstrap`](../stage-1/03-chore-backend-bootstrap.md), [28 · `feat/arq-worker-skeleton`](../stage-5/28-feat-arq-worker-skeleton.md) |
| **Used by** | [69 · `chore/prod-compose`](../stage-13/69-chore-prod-compose.md) |

## Purpose

Make errors visible in production without leaking client data.

## Tasks

- [ ] `structlog` JSON logs with a request id
- [ ] Sentry on API and worker
- [ ] Logs never contain amounts or vendor names

## Done when

a deliberate test error shows up in Sentry.

## Context

- Check the Sentry defaults: it can capture request bodies and local variables, which would break the "no amounts or vendor names" rule. Scrub them.
- Sentry is another third party receiving data, so it's part of what the client's owner should be told about.

---

Previous: [63 · `test/failure-concurrent-approve`](63-test-failure-concurrent-approve.md) · Next: [65 · `feat/ui-failed-extraction-banner`](65-feat-ui-failed-extraction-banner.md)
