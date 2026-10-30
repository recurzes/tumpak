# 68 · `feat/metrics-report`

| | |
|---|---|
| **Branch** | `feat/metrics-report` |
| **Type** | `feat` (new behaviour) |
| **Stage** | 12: Metrics (roadmap Phase K) |
| **Builds on** | [67 · `feat/metrics-view`](67-feat-metrics-view.md) |
| **Used by** | [74 · `docs/demo-script`](../stage-13/74-docs-demo-script.md) |

## Purpose

Turn the numbers into the before-and-after story.

## Tasks

- [ ] `make metrics` prints the four numbers
- [ ] Reads the client's "before" numbers from a config file and prints them alongside

## Done when

the command prints a clean before-and-after table for the 50-invoice batch.

## Context

- This replaces the architecture spec's metrics page, because a dashboard page is parked. The spec's own done criterion mentions a page, and the roadmap supersedes it.
- The client's "before" numbers are estimates: their volume answer alone went from 300 to 1,200 to 800. Label them as such.

---

Previous: [67 · `feat/metrics-view`](67-feat-metrics-view.md) · Next: [69 · `chore/prod-compose`](../stage-13/69-chore-prod-compose.md)
