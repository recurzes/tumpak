# 28 · `feat/arq-worker-skeleton`

| | |
|---|---|
| **Branch** | `feat/arq-worker-skeleton` |
| **Type** | `feat` (new behaviour) |
| **Stage** | 5: Ingestion (roadmap Phase D) |
| **Builds on** | [02 · `chore/docker-compose-dev`](../stage-1/02-chore-docker-compose-dev.md), [27 · `feat/ingest-upload-endpoint`](27-feat-ingest-upload-endpoint.md) |
| **Used by** | [30 · `feat/extraction-job`](30-feat-extraction-job.md), [37 · `feat/ingest-email-endpoint`](../stage-7/37-feat-ingest-email-endpoint.md), [64 · `feat/observability`](../stage-11/64-feat-observability.md), [69 · `chore/prod-compose`](../stage-13/69-chore-prod-compose.md) |

## Purpose

Prove the background queue works before putting real work on it.

## Tasks

- [ ] ARQ worker module with a `ping` job
- [ ] Worker added to the compose file
- [ ] API enqueues a job after upload

## Done when

an upload makes the worker log one line.

## Context

- ARQ was chosen for being simple for one developer. Branch 30 replaces `ping` with the real job.

---

Previous: [27 · `feat/ingest-upload-endpoint`](27-feat-ingest-upload-endpoint.md) · Next: [29 · `feat/status-machine`](29-feat-status-machine.md)
