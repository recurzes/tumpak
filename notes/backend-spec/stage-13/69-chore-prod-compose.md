# 69 · `chore/prod-compose`

| | |
|---|---|
| **Branch** | `chore/prod-compose` |
| **Type** | `chore` (setup) |
| **Stage** | 13: Ship (roadmap Phase L) |
| **Builds on** | [28 · `feat/arq-worker-skeleton`](../stage-5/28-feat-arq-worker-skeleton.md), [44 · `feat/ui-scaffold`](../stage-9/44-feat-ui-scaffold.md), [64 · `feat/observability`](../stage-11/64-feat-observability.md) |
| **Used by** | [70 · `chore/dokploy-deploy`](70-chore-dokploy-deploy.md) |

## Purpose

Package everything to run as one production stack.

## Tasks

- [ ] Production compose: API, worker, Postgres, Redis, built frontend
- [ ] Health checks and a full list of environment variables

## Done when

the production compose runs on your dev machine.

## Context

- The image needs Tesseract (see branches 18 and 19).
- Use a persistent volume for the PDFs (26) and for Postgres.

## Spec gaps

Not settled by the roadmap or architecture spec. Decide these before or during the branch.

- n8n isn't in the listed services. See branch 38.

---

Previous: [68 · `feat/metrics-report`](../stage-12/68-feat-metrics-report.md) · Next: [70 · `chore/dokploy-deploy`](70-chore-dokploy-deploy.md)
