# 37 · `feat/ingest-email-endpoint`

| | |
|---|---|
| **Branch** | `feat/ingest-email-endpoint` |
| **Type** | `feat` (new behaviour) |
| **Stage** | 7: Email intake (roadmap Phase F) |
| **Builds on** | [27 · `feat/ingest-upload-endpoint`](../stage-5/27-feat-ingest-upload-endpoint.md), [28 · `feat/arq-worker-skeleton`](../stage-5/28-feat-arq-worker-skeleton.md) |
| **Used by** | [38 · `feat/n8n-email-workflow`](38-feat-n8n-email-workflow.md), [58 · `feat/auth-service-api-key`](../stage-10/58-feat-auth-service-api-key.md) |

## Purpose

Build the endpoint the email workflow will post to.

## Tasks

- [ ] `POST /ingest/email` (file, sender, subject)
- [ ] Same dedupe as the upload endpoint
- [ ] Temporary shared-secret header from environment, replaced in branch 58

## Done when

a curl call with the header creates an invoice; without it, 401.

## Context

- It should share code with the upload endpoint, so both dedupe in the same way.
- The sender goes into `source_documents` (branch 14).
- Compare the secret in constant time. It's replaced by an API key in branch 58.

---

Previous: [36 · `feat/sweeper`](../stage-6/36-feat-sweeper.md) · Next: [38 · `feat/n8n-email-workflow`](38-feat-n8n-email-workflow.md)
