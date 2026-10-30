# 70 · `chore/dokploy-deploy`

| | |
|---|---|
| **Branch** | `chore/dokploy-deploy` |
| **Type** | `chore` (setup) |
| **Stage** | 13: Ship (roadmap Phase L) |
| **Builds on** | [69 · `chore/prod-compose`](69-chore-prod-compose.md) |
| **Used by** | [71 · `chore/backups`](71-chore-backups.md), [72 · `test/e2e-50-batch`](72-test-e2e-50-batch.md), [73 · `docs/readme`](73-docs-readme.md) |

## Purpose

Put it on the internet.

## Tasks

- [ ] Deploy through Dokploy to your Oracle VM
- [ ] Public access through your cloudflared tunnel
- [ ] Migrations run on deploy

## Done when

the live `/healthz` returns 200.

## Context

- Auth is already in by this point, which is why the roadmap holds exposure until after stage 10.
- The roadmap treats these as yours already: the Oracle VM, Dokploy and the cloudflared tunnel.

---

Previous: [69 · `chore/prod-compose`](69-chore-prod-compose.md) · Next: [71 · `chore/backups`](71-chore-backups.md)
