# 03 · `chore/backend-bootstrap`

| | |
|---|---|
| **Branch** | `chore/backend-bootstrap` |
| **Type** | `chore` (setup) |
| **Stage** | 1: Setup (roadmap Phase 0) |
| **Builds on** | [01 · `chore/repo-skeleton`](01-chore-repo-skeleton.md), [02 · `chore/docker-compose-dev`](02-chore-docker-compose-dev.md) |
| **Used by** | [04 · `chore/ci-lint-test`](04-chore-ci-lint-test.md), [05 · `feat/domain-types`](../stage-2/05-feat-domain-types.md), [12 · `feat/db-core-tables`](../stage-3/12-feat-db-core-tables.md), [20 · `feat/extractor-interface`](../stage-4/20-feat-extractor-interface.md), [21 · `feat/pii-strip`](../stage-4/21-feat-pii-strip.md), [26 · `feat/storage-interface`](../stage-5/26-feat-storage-interface.md), [44 · `feat/ui-scaffold`](../stage-9/44-feat-ui-scaffold.md), [64 · `feat/observability`](../stage-11/64-feat-observability.md) |

## Purpose

Create the FastAPI app that all backend routes hang off.

## Tasks

- [ ] FastAPI app with settings read from environment
- [ ] `GET /healthz` returns 200
- [ ] `pytest` configured, with one test that calls `/healthz`

## Done when

`pytest` is green.

## Context

- `/healthz` is reused by the first UI page (44), the production health checks (69) and the live check after deploy (70).
- Reading settings from the environment here gives later switches, such as the extractor in branch 20, one place to live.

---

Previous: [02 · `chore/docker-compose-dev`](02-chore-docker-compose-dev.md) · Next: [04 · `chore/ci-lint-test`](04-chore-ci-lint-test.md)
