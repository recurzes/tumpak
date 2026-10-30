# 01 · `chore/repo-skeleton`

| | |
|---|---|
| **Branch** | `chore/repo-skeleton` |
| **Type** | `chore` (setup) |
| **Stage** | 1: Setup (roadmap Phase 0) |
| **Builds on** | Nothing, this is the first branch |
| **Used by** | [02 · `chore/docker-compose-dev`](02-chore-docker-compose-dev.md), [03 · `chore/backend-bootstrap`](03-chore-backend-bootstrap.md), [18 · `spike/pdf-text-ocr`](../stage-4/18-spike-pdf-text-ocr.md) |

## Purpose

Lay out the repo and the lint gate that every later branch has to pass.

## Tasks

- [ ] Create folders `backend/`, `frontend/`, `n8n/`, `docs/`
- [ ] Add `.gitignore`, `.editorconfig`, and a README stub (one paragraph: what this is)
- [ ] Add `ruff` config and a pre-commit hook

## Done when

a fresh clone passes `pre-commit run --all-files`.

## Context

- `backend/` holds the FastAPI service and the ARQ worker, `frontend/` the React review screen, `n8n/` the exported email workflow (branch 38), and `docs/` the written outputs (OCR spike, CSV formats, failure drills, backups).
- The repo already has a `.gitignore` containing `notes/` and `.idea/`. Extend it rather than replacing it.

---

Next: [02 · `chore/docker-compose-dev`](02-chore-docker-compose-dev.md)
