# Backend spec: overview

This folder splits `Tumpak V1 Roadmap.md` into one file per branch, 74 in total. Work through them in number order: each branch assumes all the earlier ones are merged. Nothing here has been built yet, so this describes what each stage will build.

In each branch file, **Tasks** and **Done when** are copied word for word from the roadmap. **Purpose**, **Builds on**, **Context** and **Spec gaps** were added using both specs, and they include inferences and suggestions, so only Tasks and Done when count as requirements.

## Stage map

| Stage | Roadmap phase | Branches | What exists at the end |
|---|---|---|---|
| [1](#stage-1-setup) | 0. Setup | 01 to 04 | the project builds, lints and tests itself. |
| [2](#stage-2-the-brain) | A. The brain | 05 to 11 | one command matches 50 fake invoices correctly. |
| [3](#stage-3-database) | B. Database | 12 to 17 | all 13 entities exist and hold fake data. |
| [4](#stage-4-reading-documents) | C. Reading documents | 18 to 25 | you know how accurate your reading step really is. |
| [5](#stage-5-ingestion) | D. Ingestion | 26 to 31 | upload a PDF and it is read in the background. |
| [6](#stage-6-matching-wired) | E. Matching wired | 32 to 36 | upload PDFs plus import CSVs, and invoices get matched on their own. |
| [7](#stage-7-email-intake) | F. Email intake | 37 to 38 | the real entry point works. |
| [8](#stage-8-review-api) | G. Review API | 39 to 43 | everything the screen needs exists over HTTP. |
| [9](#stage-9-review-screen) | H. Review screen | 44 to 54 | a clerk can review exceptions in the browser. |
| [10](#stage-10-auth) | I. Auth | 55 to 59 | the API can be exposed safely. |
| [11](#stage-11-hardening) | J. Hardening | 60 to 65 | every failure from the spec fails loudly. |
| [12](#stage-12-metrics) | K. Metrics | 66 to 68 | you can prove it worked. |
| [13](#stage-13-ship) | L. Ship | 69 to 74 | V1 is live, measured and demoable. |

## Stages

### Stage 1: Setup

The empty project: folders, local services, a running API and automated checks. No product features yet.

**Features:**

- Repo layout with lint and pre-commit
- Local Postgres and Redis through `make up`
- FastAPI app with `/healthz` and `pytest`
- CI running lint and tests on every push

**Milestone:** the project builds, lints and tests itself.

**Branches:**

- [01 · `chore/repo-skeleton`](stage-1/01-chore-repo-skeleton.md)
- [02 · `chore/docker-compose-dev`](stage-1/02-chore-docker-compose-dev.md)
- [03 · `chore/backend-bootstrap`](stage-1/03-chore-backend-bootstrap.md)
- [04 · `chore/ci-lint-test`](stage-1/04-chore-ci-lint-test.md)

### Stage 2: The brain

The match engine as pure Python, with no database, network or LLM. It's the part that decides, and everything else feeds it or reports on it.

**Features:**

- Domain models, tolerances (price 2%, total 1%), 8 reason codes, 3 outcomes
- Price, quantity and total checks
- `match_invoice`, which reports all failures rather than just the first
- Seeded generator with 50 invoices, about 15% carrying labelled errors

**Milestone:** one command matches 50 fake invoices correctly.

**Branches:**

- [05 · `feat/domain-types`](stage-2/05-feat-domain-types.md)
- [06 · `feat/match-price-check`](stage-2/06-feat-match-price-check.md)
- [07 · `feat/match-quantity-check`](stage-2/07-feat-match-quantity-check.md)
- [08 · `feat/match-total-check`](stage-2/08-feat-match-total-check.md)
- [09 · `feat/match-orchestrator`](stage-2/09-feat-match-orchestrator.md)
- [10 · `feat/fake-data-generator`](stage-2/10-feat-fake-data-generator.md)
- [11 · `feat/fake-data-planted-errors`](stage-2/11-feat-fake-data-planted-errors.md)

### Stage 3: Database

The Postgres schema for all 13 entities, plus the audit helper and the seed command.

**Features:**

- Tenants, users and vendors
- POs, receipts and their lines, using exact numeric types
- Source documents, invoices (with the status list and version), invoice lines
- Match results, decisions and an append-only audit log enforced by a trigger
- `write_audit` helper and repeatable `make seed`

**Milestone:** all 13 entities exist and hold fake data.

**Branches:**

- [12 · `feat/db-core-tables`](stage-3/12-feat-db-core-tables.md)
- [13 · `feat/db-po-receipt-tables`](stage-3/13-feat-db-po-receipt-tables.md)
- [14 · `feat/db-invoice-tables`](stage-3/14-feat-db-invoice-tables.md)
- [15 · `feat/db-decision-audit-tables`](stage-3/15-feat-db-decision-audit-tables.md)
- [16 · `feat/audit-writer`](stage-3/16-feat-audit-writer.md)
- [17 · `feat/db-seed-script`](stage-3/17-feat-db-seed-script.md)

### Stage 4: Reading documents

The reading pipeline: PDF to text to validated JSON, plus a measured accuracy figure.

**Features:**

- Text extraction with an OCR fallback
- Swappable extractor, with a fake one for tests
- Email and phone stripping before anything leaves the system
- LLM adapter with timeout and retry
- Schema and arithmetic validation (the `BO,000` case)
- 30 sample PDFs with truth files, and a per-field accuracy report

**Milestone:** you know how accurate your reading step really is.

**Branches:**

- [18 · `spike/pdf-text-ocr`](stage-4/18-spike-pdf-text-ocr.md)
- [19 · `feat/pdf-text-extractor`](stage-4/19-feat-pdf-text-extractor.md)
- [20 · `feat/extractor-interface`](stage-4/20-feat-extractor-interface.md)
- [21 · `feat/pii-strip`](stage-4/21-feat-pii-strip.md)
- [22 · `feat/llm-extractor`](stage-4/22-feat-llm-extractor.md)
- [23 · `feat/extraction-validation`](stage-4/23-feat-extraction-validation.md)
- [24 · `feat/sample-invoice-pdfs`](stage-4/24-feat-sample-invoice-pdfs.md)
- [25 · `feat/accuracy-report`](stage-4/25-feat-accuracy-report.md)

### Stage 5: Ingestion

The background path from file to filled-in invoice. It joins stage 4's pipeline to the API, the queue and the status rules.

**Features:**

- File storage behind an interface
- `POST /invoices/upload` with file hash dedupe
- ARQ worker
- Status machine that audits every change
- Extraction job with retries and a visible failure state
- Vendor resolution and vendor + invoice number duplicate guard

**Milestone:** upload a PDF and it is read in the background.

**Branches:**

- [26 · `feat/storage-interface`](stage-5/26-feat-storage-interface.md)
- [27 · `feat/ingest-upload-endpoint`](stage-5/27-feat-ingest-upload-endpoint.md)
- [28 · `feat/arq-worker-skeleton`](stage-5/28-feat-arq-worker-skeleton.md)
- [29 · `feat/status-machine`](stage-5/29-feat-status-machine.md)
- [30 · `feat/extraction-job`](stage-5/30-feat-extraction-job.md)
- [31 · `feat/duplicate-guard`](stage-5/31-feat-duplicate-guard.md)

### Stage 6: Matching wired

The connection between the engine and real data. Invoices start getting decided here.

**Features:**

- CSV import for POs and for receipts, all-or-nothing with row errors
- Match job writing the result, status, decision and audit row in one transaction
- Automatic auto-approval of clean invoices
- Re-matching when late receipts arrive
- Sweeper for stuck invoices and long waits

**Milestone:** upload PDFs plus import CSVs, and invoices get matched on their own.

**Branches:**

- [32 · `feat/csv-import-purchase-orders`](stage-6/32-feat-csv-import-purchase-orders.md)
- [33 · `feat/csv-import-receipts`](stage-6/33-feat-csv-import-receipts.md)
- [34 · `feat/match-job`](stage-6/34-feat-match-job.md)
- [35 · `feat/awaiting-receipt-rematch`](stage-6/35-feat-awaiting-receipt-rematch.md)
- [36 · `feat/sweeper`](stage-6/36-feat-sweeper.md)

### Stage 7: Email intake

The real entry point: email a PDF and it enters the system.

**Features:**

- `POST /ingest/email` with a temporary shared secret
- n8n workflow that handles several attachments, exported to the repo

**Milestone:** the real entry point works.

**Branches:**

- [37 · `feat/ingest-email-endpoint`](stage-7/37-feat-ingest-email-endpoint.md)
- [38 · `feat/n8n-email-workflow`](stage-7/38-feat-n8n-email-workflow.md)

### Stage 8: Review API

Everything the review screen needs, over HTTP.

**Features:**

- Invoice list with status filter and keyset pagination
- Invoice detail with PO, receipts, latest match and decision
- Approve and reject with optimistic locking (409 on conflict)
- Audit endpoint
- Streamed CSV exports

**Milestone:** everything the screen needs exists over HTTP.

**Branches:**

- [39 · `feat/api-invoice-list`](stage-8/39-feat-api-invoice-list.md)
- [40 · `feat/api-invoice-detail`](stage-8/40-feat-api-invoice-detail.md)
- [41 · `feat/api-approve-reject`](stage-8/41-feat-api-approve-reject.md)
- [42 · `feat/api-audit-endpoint`](stage-8/42-feat-api-audit-endpoint.md)
- [43 · `feat/api-csv-exports`](stage-8/43-feat-api-csv-exports.md)

### Stage 9: Review screen

The clerk's browser screen. This stage and branches 59 and 65 are frontend work rather than backend.

**Features:**

- Queue with four tabs and "load more"
- Reason codes as plain sentences
- Side-by-side detail view with out-of-tolerance cells highlighted
- Approve and reject, with a clear message when someone else got there first
- Upload button, audit timeline, export buttons
- Empty, loading and error states

**Milestone:** a clerk can review exceptions in the browser.

**Branches:**

- [44 · `feat/ui-scaffold`](stage-9/44-feat-ui-scaffold.md)
- [45 · `feat/ui-queue-list`](stage-9/45-feat-ui-queue-list.md)
- [46 · `feat/ui-reason-labels`](stage-9/46-feat-ui-reason-labels.md)
- [47 · `feat/ui-detail-layout`](stage-9/47-feat-ui-detail-layout.md)
- [48 · `feat/ui-line-comparison`](stage-9/48-feat-ui-line-comparison.md)
- [49 · `feat/ui-approve-reject`](stage-9/49-feat-ui-approve-reject.md)
- [50 · `feat/ui-conflict-handling`](stage-9/50-feat-ui-conflict-handling.md)
- [51 · `feat/ui-upload-button`](stage-9/51-feat-ui-upload-button.md)
- [52 · `feat/ui-audit-panel`](stage-9/52-feat-ui-audit-panel.md)
- [53 · `feat/ui-export-buttons`](stage-9/53-feat-ui-export-buttons.md)
- [54 · `feat/ui-empty-error-states`](stage-9/54-feat-ui-empty-error-states.md)

### Stage 10: Auth

Real access control. Until this stage the API stays on localhost, and after it the API can be exposed.

**Features:**

- Login with argon2 and JWT, `/me`, and a CLI for creating users
- Reviewer and admin roles on every route
- Tenant isolation on every read and write
- Hashed API key for n8n
- Login page, logout and redirect on 401

**Milestone:** the API can be exposed safely.

**Branches:**

- [55 · `feat/auth-login`](stage-10/55-feat-auth-login.md)
- [56 · `feat/auth-roles`](stage-10/56-feat-auth-roles.md)
- [57 · `feat/auth-tenant-scoping`](stage-10/57-feat-auth-tenant-scoping.md)
- [58 · `feat/auth-service-api-key`](stage-10/58-feat-auth-service-api-key.md)
- [59 · `feat/ui-login`](stage-10/59-feat-ui-login.md)

### Stage 11: Hardening

Proof that the failures fail loudly, plus the tooling to see them. Mostly drills rather than new features.

**Features:**

- Drills: worker killed mid-job, duplicate email, LLM timeout, concurrent approval
- JSON logs with a request id, and Sentry, with no amounts or vendor names logged
- Failed-extraction count in the queue header

**Milestone:** every failure from the spec fails loudly.

**Branches:**

- [60 · `test/failure-kill-worker`](stage-11/60-test-failure-kill-worker.md)
- [61 · `test/failure-duplicate-email`](stage-11/61-test-failure-duplicate-email.md)
- [62 · `test/failure-llm-timeout`](stage-11/62-test-failure-llm-timeout.md)
- [63 · `test/failure-concurrent-approve`](stage-11/63-test-failure-concurrent-approve.md)
- [64 · `feat/observability`](stage-11/64-feat-observability.md)
- [65 · `feat/ui-failed-extraction-banner`](stage-11/65-feat-ui-failed-extraction-banner.md)

### Stage 12: Metrics

The numbers that prove it worked.

**Features:**

- Token count and cost recorded per extraction
- SQL view: straight-through rate, exception rate, cost per invoice, time to approval
- `make metrics` before-and-after table

**Milestone:** you can prove it worked.

**Branches:**

- [66 · `feat/llm-cost-tracking`](stage-12/66-feat-llm-cost-tracking.md)
- [67 · `feat/metrics-view`](stage-12/67-feat-metrics-view.md)
- [68 · `feat/metrics-report`](stage-12/68-feat-metrics-report.md)

### Stage 13: Ship

The live, backed-up, documented system and the demo.

**Features:**

- Production compose with health checks
- Dokploy deploy to the Oracle VM through cloudflared
- Nightly backups with a tested restore
- End-to-end batch of 50 against the live URL
- README and a rehearsed 3-minute demo

**Milestone:** V1 is live, measured and demoable.

**Branches:**

- [69 · `chore/prod-compose`](stage-13/69-chore-prod-compose.md)
- [70 · `chore/dokploy-deploy`](stage-13/70-chore-dokploy-deploy.md)
- [71 · `chore/backups`](stage-13/71-chore-backups.md)
- [72 · `test/e2e-50-batch`](stage-13/72-test-e2e-50-batch.md)
- [73 · `docs/readme`](stage-13/73-docs-readme.md)
- [74 · `docs/demo-script`](stage-13/74-docs-demo-script.md)

## Decide these first

These gaps in the specs are the most likely to cause rework. Each branch file lists its own in full.

- [08 · `feat/match-total-check`](stage-2/08-feat-match-total-check.md): Does the 1% total check include tax? If it does, as written, any invoice with VAT fails.
- [33 · `feat/csv-import-receipts`](stage-6/33-feat-csv-import-receipts.md): Receipts have no unique key, so importing a CSV twice doubles received quantities and can let over-billed invoices pass.
- [14 · `feat/db-invoice-tables`](stage-3/14-feat-db-invoice-tables.md): A `duplicate` row needs a pointer column, and it clashes with the partial unique index.
- [06 · `feat/match-price-check`](stage-2/06-feat-match-price-check.md): How does an invoice line map to a PO line? Also, do lower prices pass?
- [31 · `feat/duplicate-guard`](stage-5/31-feat-duplicate-guard.md): No branch adds real vendors, and `VENDOR_UNKNOWN` has no status.
- [23 · `feat/extraction-validation`](stage-4/23-feat-extraction-validation.md): `EXTRACTION_UNRELIABLE` has no status or storage location.
- [56 · `feat/auth-roles`](stage-10/56-feat-auth-roles.md): The "spec's API table" doesn't exist, so route roles need confirming. Branch 25's "decision log" doesn't exist either.
- [24 · `feat/sample-invoice-pdfs`](stage-4/24-feat-sample-invoice-pdfs.md): Only 30 PDFs get rendered, but branch 72 uploads 50.
- [38 · `feat/n8n-email-workflow`](stage-7/38-feat-n8n-email-workflow.md): n8n isn't in either compose file, but the live demo needs it.
- [36 · `feat/sweeper`](stage-6/36-feat-sweeper.md): No timestamp for stuck detection, no meaning for "flag", no retry cap.
- [51 · `feat/ui-upload-button`](stage-9/51-feat-ui-upload-button.md): An uploaded invoice is `queued`, and no tab shows it. Rejected invoices have no tab either (45).
- [58 · `feat/auth-service-api-key`](stage-10/58-feat-auth-service-api-key.md): API keys need a table beyond the 13 entities. Cost tracking (66) needs new columns too.

## Where the two specs disagree

The roadmap wins in all of these cases, and says so in its own change list and parked list.

- **Per-vendor tolerances:** build item 12 in the architecture spec, parked in the roadmap.
- **Metrics page:** a build item and done criterion in the architecture spec. The roadmap parks the page and uses `make metrics` instead.
- **Statuses:** the roadmap adds `extracted` and `duplicate`.
- **Build order:** the roadmap puts email intake before the review API, and auth at stage 10 with the API on localhost until then.
- **Missing sections:** the roadmap refers to a decision log, an API table and a list of failures in "the spec", and to a 19-branch plan. `Tumpak Architecture Spec.md` has none of these (its plan has 14 items), so it may be an older version of the document.

## Working rules (from the roadmap)

- One branch per sitting, two on a good day, never three.
- Branch from an up-to-date `main`, and merge only when "Done when" is true.
- Write the test first when a branch is pure logic.
- Money is always `Decimal` / `NUMERIC`, never float.
- Stuck for more than 45 minutes? Write down the blocker in the branch's checklist, push, and move to the next small branch.
- If you need to shorten the plan, cut in this order: 53, 52, 51, 43, 42, 65.

## Parked for V1

Per-vendor tolerances, multi-tenant onboarding UI, Viber and paper intake, Excel PO import, ERP integration, receipt capture, metrics dashboard page, email notifications, payment scheduling, supplier portal, multi-currency, self-hosted LLM.
