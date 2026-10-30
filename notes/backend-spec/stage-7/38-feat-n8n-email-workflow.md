# 38 · `feat/n8n-email-workflow`

| | |
|---|---|
| **Branch** | `feat/n8n-email-workflow` |
| **Type** | `feat` (new behaviour) |
| **Stage** | 7: Email intake (roadmap Phase F) |
| **Builds on** | [37 · `feat/ingest-email-endpoint`](37-feat-ingest-email-endpoint.md) |
| **Used by** | [58 · `feat/auth-service-api-key`](../stage-10/58-feat-auth-service-api-key.md), [61 · `test/failure-duplicate-email`](../stage-11/61-test-failure-duplicate-email.md), [74 · `docs/demo-script`](../stage-13/74-docs-demo-script.md) |

## Purpose

Make email the real entry point: most of the client's invoices arrive in a shared inbox.

## Tasks

- [ ] n8n workflow: test inbox, keep PDF attachments only, POST to the endpoint
- [ ] Handles emails with several attachments
- [ ] Export the workflow JSON into `n8n/`

## Done when

emailing a PDF to the test inbox creates an invoice row.

## Context

- n8n was chosen because it's fast to build and easy to show in a demo. It only carries files in, and all the logic stays in the backend.
- Each PDF attachment becomes its own POST.
- Check that the exported JSON has no credentials in it before committing.
- Viber and paper intake are parked.

## Spec gaps

Not settled by the roadmap or architecture spec. Decide these before or during the branch.

- n8n isn't in the dev compose (02) or the production compose (69), but the demo (74) needs email working on the live system. Decide where it runs.

---

Previous: [37 · `feat/ingest-email-endpoint`](37-feat-ingest-email-endpoint.md) · Next: [39 · `feat/api-invoice-list`](../stage-8/39-feat-api-invoice-list.md)
