# 71 · `chore/backups`

| | |
|---|---|
| **Branch** | `chore/backups` |
| **Type** | `chore` (setup) |
| **Stage** | 13: Ship (roadmap Phase L) |
| **Builds on** | [70 · `chore/dokploy-deploy`](70-chore-dokploy-deploy.md) |
| **Used by** | [73 · `docs/readme`](73-docs-readme.md) |

## Purpose

Make sure the data can actually be recovered.

## Tasks

- [ ] Nightly Postgres dump and PDF volume backup
- [ ] Restore the dump into a scratch database and check row counts

## Done when

the restore test passes and the steps are in `docs/backups.md`.

## Context

- An untested backup isn't counted: the restore into a scratch database is the requirement.
- The PDFs matter as much as the dump, since they're the source documents behind the audit trail.

## Spec gaps

Not settled by the roadmap or architecture spec. Decide these before or during the branch.

- No backup destination is named. Copies kept only on the same VM won't survive losing the VM.

---

Previous: [70 · `chore/dokploy-deploy`](70-chore-dokploy-deploy.md) · Next: [72 · `test/e2e-50-batch`](72-test-e2e-50-batch.md)
