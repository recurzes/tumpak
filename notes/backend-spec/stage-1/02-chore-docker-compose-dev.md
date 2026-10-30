# 02 · `chore/docker-compose-dev`

| | |
|---|---|
| **Branch** | `chore/docker-compose-dev` |
| **Type** | `chore` (setup) |
| **Stage** | 1: Setup (roadmap Phase 0) |
| **Builds on** | [01 · `chore/repo-skeleton`](01-chore-repo-skeleton.md) |
| **Used by** | [03 · `chore/backend-bootstrap`](03-chore-backend-bootstrap.md), [28 · `feat/arq-worker-skeleton`](../stage-5/28-feat-arq-worker-skeleton.md) |

## Purpose

Give every later branch a local Postgres and Redis, started with one command.

## Tasks

- [ ] `docker-compose.dev.yml` with Postgres and Redis
- [ ] `.env.example` listing every variable, no secrets
- [ ] `make up` and `make down`

## Done when

`make up` starts both and you can connect to Postgres with `psql`.

## Context

- Postgres is the system of record. Redis backs the ARQ queue that arrives in branch 28.
- `.env.example` keeps growing: the LLM key (22), the extractor switch (20), the shared secret (37) and Sentry (64) all add to it.

---

Previous: [01 · `chore/repo-skeleton`](01-chore-repo-skeleton.md) · Next: [03 · `chore/backend-bootstrap`](03-chore-backend-bootstrap.md)
