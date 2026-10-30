# Invoice Match Engine: V1 Roadmap (one small branch at a time)

> **TL;DR**
> 74 small branches, in order, from empty repo to live demo. Each one fits a single sitting. Do one, merge it, tick the box, stop or continue.

**Progress: 0 / 74**

---

## How to use this file

- Work **top to bottom**. Never skip ahead; later branches assume earlier ones are merged.
- **One branch per sitting.** On a good day, two small ones. Never three.
- Every branch has a **Done when** line. If it's true, merge. If not, you're not done.
- Merge to `main` when done, delete the branch, tick the box, update the progress number.
- **Low-energy day:** create the branch, do the *first* checkbox only, commit, stop. That counts.
- Stuck for more than 45 minutes? Write what blocks you in the branch's checkbox list, push, and switch to the next small branch.

### Branch rules
1. Branch from an up-to-date `main`. `main` is always green.
2. Prefixes: `feat/` new behaviour · `chore/` setup · `spike/` throwaway learning · `test/` drills · `docs/` writing.
3. Write the test first when the branch is pure logic.
4. Money is always `Decimal` / `NUMERIC`. Never float.

### Pace (honest numbers)
| Pace | Time to finish all 74 |
|---|---|
| 2 branches per weekday | about 7 to 8 weeks |
| 1 branch per weekday | about 15 weeks |

The architecture spec planned 6 weeks using 19 bigger branches. These are smaller, so the count is higher. If you need to shorten it, cut in this order: `53`, `52`, `51`, `43`, `42`, `65`.

---

## Phase map

| Phase | Branches | What exists at the end |
|---|---|---|
| 0. Setup | 01 to 04 | Empty project that builds, tests and lints |
| A. The brain | 05 to 11 | One command matches 50 fake invoices, planted errors all caught |
| B. Database | 12 to 17 | All tables in Postgres, fake data seeded |
| C. Reading documents | 18 to 25 | PDF in, validated JSON out, accuracy report on 30 PDFs |
| D. Ingestion | 26 to 31 | Upload a PDF and it is read in the background |
| E. Matching wired | 32 to 36 | Uploaded invoices are matched against imported POs and receipts |
| F. Email intake | 37 to 38 | Email a PDF and it appears in the system |
| G. Review API | 39 to 43 | Everything the screen needs, over HTTP |
| H. Review screen | 44 to 54 | Clerk reviews exceptions in the browser |
| I. Auth | 55 to 59 | Logins, roles, tenant isolation, API key for n8n |
| J. Hardening | 60 to 65 | Failure drills passed, errors visible |
| K. Metrics | 66 to 68 | One command prints the four headline numbers |
| L. Ship | 69 to 74 | Live URL, backups, README, demo script |

---

## Phase 0: Setup (0 / 4)

### 01 · `chore/repo-skeleton`
- [ ] Create folders `backend/`, `frontend/`, `n8n/`, `docs/`
- [ ] Add `.gitignore`, `.editorconfig`, and a README stub (one paragraph: what this is)
- [ ] Add `ruff` config and a pre-commit hook
- **Done when:** a fresh clone passes `pre-commit run --all-files`.

### 02 · `chore/docker-compose-dev`
- [ ] `docker-compose.dev.yml` with Postgres and Redis
- [ ] `.env.example` listing every variable, no secrets
- [ ] `make up` and `make down`
- **Done when:** `make up` starts both and you can connect to Postgres with `psql`.

### 03 · `chore/backend-bootstrap`
- [ ] FastAPI app with settings read from environment
- [ ] `GET /healthz` returns 200
- [ ] `pytest` configured, with one test that calls `/healthz`
- **Done when:** `pytest` is green.

### 04 · `chore/ci-lint-test`
- [ ] Workflow runs `ruff` and `pytest` on every push
- [ ] Postgres service container available to tests
- **Done when:** a push shows a green check.

**Milestone:** the project builds, lints and tests itself.

---

## Phase A: The brain (0 / 7)

*Pure Python. No database, no network, no LLM.*

### 05 · `feat/domain-types`
- [ ] `pydantic` models: `Invoice` (with the PO number printed on it), `InvoiceLine`, `PurchaseOrder`, `POLine`, `GoodsReceipt`, `GRNLine`
- [ ] `Tolerances` model (defaults: price 2%, total 1%)
- [ ] `ReasonCode` enum: `PRICE_OVER_TOLERANCE`, `QTY_OVER_RECEIVED`, `TOTAL_OVER_TOLERANCE`, `DUPLICATE`, `PO_NOT_FOUND`, `VENDOR_UNKNOWN`, `EXTRACTION_UNRELIABLE`, `NO_RECEIPT`
- [ ] `Outcome` enum: `clean`, `exception`, `awaiting_receipt`
- [ ] All money and quantity fields are `Decimal`
- **Done when:** a test builds one of each model.

### 06 · `feat/match-price-check`
- [ ] `check_prices(invoice_lines, po_lines, tolerances)` returns reason codes
- [ ] Tests: exact price, inside 2%, just over 2%, price lower than PO, exactly 2% (passes)
- **Done when:** 6 tests green.

### 07 · `feat/match-quantity-check`
- [ ] `check_quantities` compares billed quantity with the **sum** of all receipts for that PO line
- [ ] Tests: exact, short delivery, two partial receipts that add up, over-billed
- **Done when:** 5 tests green.

### 08 · `feat/match-total-check`
- [ ] `check_total`: invoice total within 1% of the matched total (billed quantities × PO unit prices)
- [ ] Tests: exact, inside 1%, over 1%, rounding edge case
- **Done when:** 4 tests green.

### 09 · `feat/match-orchestrator`
- [ ] `match_invoice(invoice, po, receipts, tolerances)` returns outcome plus all reason codes
- [ ] No PO found: `exception` with `PO_NOT_FOUND`
- [ ] PO found but no receipt: `awaiting_receipt` with `NO_RECEIPT`
- [ ] Several failures are all reported, not just the first
- [ ] Function is pure: no database, no clock, no network
- **Done when:** 20 tests across branches 06 to 09 are green.

### 10 · `feat/fake-data-generator`
- [ ] Seeded generator (same seed, same data): 5 vendors, 50 POs with 1 to 5 lines, receipts, matching clean invoices
- [ ] Writes JSON files to `data/fake/`
- [ ] Test: all 50 clean invoices come back `clean`
- **Done when:** the test passes and running it twice gives identical files.

### 11 · `feat/fake-data-planted-errors`
- [ ] Plant about 15% problems: price over, short delivery, total off, missing PO, missing receipt
- [ ] Label each planted invoice with the reason code it should get
- [ ] Test: every planted error gets exactly its expected code
- [ ] Script prints a match report for all 50
- **Done when:** the report shows every planted error caught and zero false flags on clean invoices.

**Milestone:** one command matches 50 fake invoices correctly.

---

## Phase B: Database (0 / 6)

### 12 · `feat/db-core-tables`
- [ ] Alembic initialised
- [ ] Migration: `tenants`, `users` (email, password hash, role), `vendors` (name, aliases)
- [ ] `tenant_id` on users and vendors
- **Done when:** migrate up and down both work on a fresh database.

### 13 · `feat/db-po-receipt-tables`
- [ ] `purchase_orders`, `po_lines`, `goods_receipts`, `grn_lines`
- [ ] Types: amounts `NUMERIC(14,2)`, unit prices `NUMERIC(14,4)`, quantities `NUMERIC(14,3)`
- [ ] Unique `(tenant_id, po_number)`
- **Done when:** migration runs and a test inserts a PO with lines and a receipt.

### 14 · `feat/db-invoice-tables`
- [ ] `source_documents` (file hash unique per tenant, storage key, source, sender, received at)
- [ ] `invoices` with `status`, `version`, and nullable vendor and invoice number until extracted
- [ ] Statuses: `queued`, `processing`, `extracted`, `extraction_failed`, `awaiting_receipt`, `exception`, `approved`, `rejected`, `duplicate`
- [ ] `invoice_lines`
- [ ] Partial unique index on `(tenant_id, vendor_id, invoice_number)` where both are set
- **Done when:** a test proves the second insert of the same vendor and invoice number fails.

### 15 · `feat/db-decision-audit-tables`
- [ ] `match_results` (outcome, reason codes, details per reason, rules used)
- [ ] `decisions` (decided by user or `system`, action, note)
- [ ] `audit_log`, append-only (a trigger blocks update and delete)
- [ ] Partial index on invoices where status is `exception`; index on `audit_log(invoice_id)`
- **Done when:** a test proves an audit row cannot be updated or deleted.

### 16 · `feat/audit-writer`
- [ ] `write_audit(session, actor, action, entity, before, after)` helper
- [ ] Always runs inside the caller's transaction
- [ ] Tests: row written, rolled back with the transaction
- **Done when:** both tests green.

### 17 · `feat/db-seed-script`
- [ ] `make seed` loads the fake data from branches 10 and 11 into Postgres
- [ ] Running it twice does not duplicate anything
- **Done when:** row counts match the JSON files after two runs.

**Milestone:** all 13 entities exist and hold fake data.

---

## Phase C: Reading documents (0 / 8)

### 18 · `spike/pdf-text-ocr`
- [ ] Get 3 sample PDFs: one digital, one scan-style, one messy
- [ ] Run PyMuPDF text extraction and Tesseract OCR on each
- [ ] Write findings in `docs/spike-ocr.md`: what worked, what failed, how slow
- **Done when:** you know which kinds of PDF need OCR. Merge only the notes.

### 19 · `feat/pdf-text-extractor`
- [ ] `read_pdf_text(path)`: text layer first, OCR if the text is too short
- [ ] The 3 spike PDFs become test fixtures
- **Done when:** a test reads all 3 and returns non-empty text.

### 20 · `feat/extractor-interface`
- [ ] `Extractor` protocol: text in, invoice draft out
- [ ] `FakeExtractor` for tests
- [ ] Environment switch to choose the extractor
- **Done when:** the app runs with the fake extractor selected.

### 21 · `feat/pii-strip`
- [ ] Function that removes emails and phone numbers from text (including `+63` and `09xx` formats)
- [ ] Must not touch invoice numbers, dates or amounts
- [ ] Tests for each case, including numbers that look like phones but are amounts
- **Done when:** tests green.

### 22 · `feat/llm-extractor`
- [ ] Prompt with the JSON schema for an invoice
- [ ] Adapter for one provider; API key from environment
- [ ] Timeout and one retry; never log the invoice text
- **Done when:** one real invoice text comes back as valid JSON.

### 23 · `feat/extraction-validation`
- [ ] Validate the JSON with `pydantic`
- [ ] Cross-check: lines sum to subtotal, subtotal plus tax equals total
- [ ] Any failure returns `EXTRACTION_UNRELIABLE`
- [ ] Test the "8 read as B" case (`BO,000`) and a bad sum
- **Done when:** bad inputs are rejected, good ones pass.

### 24 · `feat/sample-invoice-pdfs`
- [ ] Render 30 PDFs from the fake data
- [ ] Make 10 of them scan-style with noise
- [ ] Keep the truth JSON next to each PDF
- **Done when:** 30 PDFs and 30 truth files exist, and one PDF opens correctly.

### 25 · `feat/accuracy-report`
- [ ] Script runs the extractor on all 30 PDFs
- [ ] Compares each field with the truth and prints per-field accuracy
- [ ] Pick the LLM provider from the numbers and note it in the spec's decision log
- **Done when:** the report prints and the provider choice is written down.

**Milestone:** you know how accurate your reading step really is.

---

## Phase D: Ingestion (0 / 6)

### 26 · `feat/storage-interface`
- [ ] `Storage` protocol with a disk implementation
- [ ] Files stored at `tenant/hash`
- **Done when:** a test saves and reads back a file.

### 27 · `feat/ingest-upload-endpoint`
- [ ] `POST /invoices/upload`: PDF only, 10 MB limit
- [ ] Hash the file, store it, create a source document and an invoice in `queued`
- [ ] New file returns 202; the same file again returns 200 with the existing id
- [ ] Temporary guard: only reachable from localhost
- **Done when:** uploading the same PDF twice creates one invoice.

### 28 · `feat/arq-worker-skeleton`
- [ ] ARQ worker module with a `ping` job
- [ ] Worker added to the compose file
- [ ] API enqueues a job after upload
- **Done when:** an upload makes the worker log one line.

### 29 · `feat/status-machine`
- [ ] One table of allowed status changes
- [ ] `transition(invoice, to)` raises on an illegal change and writes an audit row
- [ ] Tests for every legal and a few illegal moves
- **Done when:** tests green.

### 30 · `feat/extraction-job`
- [ ] Job: load file, read text, strip PII, extract, validate, save fields and lines
- [ ] Success moves the invoice to `extracted`
- [ ] Failure retries 3 times with backoff, then `extraction_failed` plus audit row
- **Done when:** an uploaded fake PDF ends up with filled fields, and a broken one ends in `extraction_failed`.

### 31 · `feat/duplicate-guard`
- [ ] Resolve the vendor by name or alias; unknown means `VENDOR_UNKNOWN`
- [ ] If vendor and invoice number already exist, mark the new row `duplicate` pointing at the original
- [ ] Write a `DUPLICATE` audit event; duplicates stay out of the exception queue
- **Done when:** sending a different file with the same invoice number creates no second invoice.

**Milestone:** upload a PDF and it is read in the background.

---

## Phase E: Matching wired (0 / 5)

### 32 · `feat/csv-import-purchase-orders`
- [ ] `POST /admin/imports/purchase-orders`
- [ ] Column format written in `docs/csv-formats.md`
- [ ] Upserts by `po_number`; all-or-nothing, and bad rows are reported by row number
- [ ] Temporary guard: localhost only
- **Done when:** importing a CSV twice leaves one copy of each PO.

### 33 · `feat/csv-import-receipts`
- [ ] `POST /admin/imports/receipts`, same rules as 32
- [ ] A receipt for an unknown PO is a reported row error
- **Done when:** a receipt CSV attaches to the right PO lines.

### 34 · `feat/match-job`
- [ ] Runs after extraction succeeds
- [ ] Loads the PO and receipts, calls `match_invoice`
- [ ] In one transaction: match result with per-reason details (line, expected, actual), status change, a `system` approval decision if clean, audit row
- **Done when:** the seeded batch of 50 ends with outcomes that equal the planted labels.

### 35 · `feat/awaiting-receipt-rematch`
- [ ] Importing receipts re-queues matching for invoices in `awaiting_receipt` on those POs
- [ ] Each re-match adds a new match result; the latest counts
- **Done when:** a waiting invoice becomes approved after its receipt is imported.

### 36 · `feat/sweeper`
- [ ] Scheduled job every 5 minutes
- [ ] Re-queues invoices stuck in `processing` for more than 10 minutes
- [ ] Flags invoices waiting for a receipt longer than 5 days
- [ ] Tests with a fake clock
- **Done when:** a manually stuck invoice gets re-queued.

**Milestone:** upload PDFs plus import CSVs, and invoices get matched on their own.

---

## Phase F: Email intake (0 / 2)

### 37 · `feat/ingest-email-endpoint`
- [ ] `POST /ingest/email` (file, sender, subject)
- [ ] Same dedupe as the upload endpoint
- [ ] Temporary shared-secret header from environment, replaced in branch 58
- **Done when:** a curl call with the header creates an invoice; without it, 401.

### 38 · `feat/n8n-email-workflow`
- [ ] n8n workflow: test inbox, keep PDF attachments only, POST to the endpoint
- [ ] Handles emails with several attachments
- [ ] Export the workflow JSON into `n8n/`
- **Done when:** emailing a PDF to the test inbox creates an invoice row.

**Milestone:** the real entry point works.

---

## Phase G: Review API (0 / 5)

### 39 · `feat/api-invoice-list`
- [ ] `GET /invoices` with `status`, `cursor`, `limit`
- [ ] Newest first, keyset pagination, includes reason codes
- **Done when:** tests cover filtering and two pages of results.

### 40 · `feat/api-invoice-detail`
- [ ] `GET /invoices/{id}`: invoice, lines, PO, receipts, latest match result, decision
- [ ] 404 for an unknown id
- **Done when:** the response contains everything the review screen needs.

### 41 · `feat/api-approve-reject`
- [ ] `POST /invoices/{id}/approve` with `note` and `version`
- [ ] `POST /invoices/{id}/reject` with `note`, `reason`, `version`
- [ ] Update only where version and status match; otherwise 409
- [ ] Decision and audit row written in the same transaction
- **Done when:** a test with two parallel approvals gives one 200 and one 409.

### 42 · `feat/api-audit-endpoint`
- [ ] `GET /invoices/{id}/audit`, oldest first
- **Done when:** the endpoint lists every event for a processed invoice.

### 43 · `feat/api-csv-exports`
- [ ] `GET /exports/approved.csv` and `GET /exports/audit.csv` with a date range
- [ ] Streamed response
- **Done when:** tests check headers and row counts.

**Milestone:** everything the screen needs exists over HTTP.

---

## Phase H: Review screen (0 / 11)

### 44 · `feat/ui-scaffold`
- [ ] Vite, React, TypeScript, TanStack Query, router
- [ ] API client with the base URL from environment; dev proxy
- [ ] Layout shell
- **Done when:** the page loads and shows the `/healthz` result.

### 45 · `feat/ui-queue-list`
- [ ] Table of invoices with tabs: Exceptions, Awaiting receipt, Approved, Failed
- [ ] "Load more" pagination
- [ ] Row click opens the detail route
- **Done when:** each tab shows the right seeded invoices.

### 46 · `feat/ui-reason-labels`
- [ ] Turn each reason code into a plain sentence using the match details (example: "Price is 3.4% above PO")
- [ ] Show them as badges in the list and detail
- **Done when:** no raw code like `PRICE_OVER_TOLERANCE` is visible anywhere.

### 47 · `feat/ui-detail-layout`
- [ ] Two columns: invoice on the left, PO and receipts on the right
- [ ] Header with vendor, invoice number, status
- **Done when:** one exception opens with both sides filled.

### 48 · `feat/ui-line-comparison`
- [ ] Align invoice lines with PO lines
- [ ] Highlight the cells that are out of tolerance
- **Done when:** the highlighted cells match the reason shown.

### 49 · `feat/ui-approve-reject`
- [ ] Approve and reject buttons with a note box; reject needs a reason
- [ ] Calls the API and returns to the queue
- **Done when:** approving an exception moves it to the Approved tab.

### 50 · `feat/ui-conflict-handling`
- [ ] On 409, show "Someone already decided this" and reload the invoice
- [ ] Test by approving from two browser tabs
- **Done when:** the second tab shows the message instead of failing silently.

### 51 · `feat/ui-upload-button`
- [ ] Upload a PDF from the queue page
- [ ] Show a "queued" notice and refresh the list
- **Done when:** an uploaded PDF appears in the queue.

### 52 · `feat/ui-audit-panel`
- [ ] Timeline of events on the detail page
- **Done when:** an approved invoice shows each step with who or what did it.

### 53 · `feat/ui-export-buttons`
- [ ] Date range picker and two download buttons
- **Done when:** both CSVs download with the right rows.

### 54 · `feat/ui-empty-error-states`
- [ ] Empty queue message, loading skeletons, API error banner
- **Done when:** stopping the API shows a clear error, not a blank page.

**Milestone:** a clerk can review exceptions in the browser.

---

## Phase I: Auth (0 / 5)

### 55 · `feat/auth-login`
- [ ] `POST /auth/login`, `argon2` password hashes, short-lived JWT
- [ ] `GET /me`
- [ ] CLI command to create a user
- **Done when:** a test logs in and `/me` returns the role.

### 56 · `feat/auth-roles`
- [ ] `require_reviewer` and `require_admin` dependencies
- [ ] Apply to every route per the spec's API table; remove the localhost guards
- [ ] A 401 and 403 test for each route group
- **Done when:** no route is reachable without the right role.

### 57 · `feat/auth-tenant-scoping`
- [ ] Every query filters by the token's `tenant_id`
- [ ] Test: tenant B cannot fetch tenant A's invoice (404)
- **Done when:** the cross-tenant test passes on every read and write route.

### 58 · `feat/auth-service-api-key`
- [ ] `POST /admin/api-keys`: hashed in the database, shown once
- [ ] `/ingest/email` requires the key; remove the shared secret from branch 37
- [ ] Update the n8n workflow credential
- **Done when:** the email test from branch 38 still works with the new key.

### 59 · `feat/ui-login`
- [ ] Login page, token storage, header on every request
- [ ] Redirect to login on 401; logout; hide admin-only items from reviewers
- **Done when:** a reviewer logs in and cannot see admin items.

**Milestone:** the API can be exposed safely.

---

## Phase J: Hardening (0 / 6)

### 60 · `test/failure-kill-worker`
- [ ] Kill the worker mid-extraction
- [ ] Confirm the sweeper re-queues and the invoice completes
- [ ] Write the result in `docs/failure-drills.md`
- **Done when:** no invoice is lost or duplicated.

### 61 · `test/failure-duplicate-email`
- [ ] Send the same email twice, then the same invoice number in a different file
- [ ] Assert one invoice and a `DUPLICATE` audit event
- **Done when:** the test passes.

### 62 · `test/failure-llm-timeout`
- [ ] Fake provider that always times out
- [ ] Assert retries, then `extraction_failed`, never an approval
- **Done when:** the failed invoice is visible in the Failed tab.

### 63 · `test/failure-concurrent-approve`
- [ ] Two reviewers approve the same invoice at once
- [ ] Assert one succeeds, one gets 409, one decision row exists
- **Done when:** the test passes repeatedly.

### 64 · `feat/observability`
- [ ] `structlog` JSON logs with a request id
- [ ] Sentry on API and worker
- [ ] Logs never contain amounts or vendor names
- **Done when:** a deliberate test error shows up in Sentry.

### 65 · `feat/ui-failed-extraction-banner`
- [ ] Red count in the queue header for `extraction_failed`, linking to that tab
- **Done when:** a failed invoice raises the count.

**Milestone:** every failure from the spec fails loudly.

---

## Phase K: Metrics (0 / 3)

### 66 · `feat/llm-cost-tracking`
- [ ] Store token counts and estimated cost for each extraction
- **Done when:** processing an invoice records a cost.

### 67 · `feat/metrics-view`
- [ ] SQL view with: straight-through rate, exception rate, average cost per invoice, average time from receipt to approval
- [ ] Test against seeded data where you know the answers
- **Done when:** the test matches your hand-calculated numbers.

### 68 · `feat/metrics-report`
- [ ] `make metrics` prints the four numbers
- [ ] Reads the client's "before" numbers from a config file and prints them alongside
- **Done when:** the command prints a clean before-and-after table for the 50-invoice batch.

**Milestone:** you can prove it worked.

---

## Phase L: Ship (0 / 6)

### 69 · `chore/prod-compose`
- [ ] Production compose: API, worker, Postgres, Redis, built frontend
- [ ] Health checks and a full list of environment variables
- **Done when:** the production compose runs on your dev machine.

### 70 · `chore/dokploy-deploy`
- [ ] Deploy through Dokploy to your Oracle VM
- [ ] Public access through your cloudflared tunnel
- [ ] Migrations run on deploy
- **Done when:** the live `/healthz` returns 200.

### 71 · `chore/backups`
- [ ] Nightly Postgres dump and PDF volume backup
- [ ] Restore the dump into a scratch database and check row counts
- **Done when:** the restore test passes and the steps are in `docs/backups.md`.

### 72 · `test/e2e-50-batch`
- [ ] Script uploads the 50 fake PDFs to the live URL and waits
- [ ] Checks outcome counts and that every planted error has its reason
- **Done when:** the script passes against the live site.

### 73 · `docs/readme`
- [ ] What it is, the architecture picture, run locally, environment variables, tests, deploy
- **Done when:** a friend could run it from the README alone.

### 74 · `docs/demo-script`
- [ ] 3-minute script: email arrives, auto-approval, one exception reviewed, metrics shown
- [ ] Rehearse it once with a timer
- **Done when:** the run fits in 3 minutes.

**Milestone:** V1 is live, measured and demoable.

---

## Changes this roadmap makes to the architecture spec

Log these in the spec's Decision Log when you start.

- Two extra statuses: `extracted` (between reading and matching) and `duplicate` (terminal, points at the original).
- Invoices have a nullable vendor and invoice number until extraction finishes, so the placeholder row can exist at upload time.
- Email intake (Phase F) is built before the review API, with a temporary shared secret replaced in branch 58.
- Auth is Phase I. Until then the API stays on localhost.

## Parked: do not touch in V1

Per-vendor tolerances · multi-tenant onboarding UI · Viber and paper intake · Excel PO import · ERP integration · receipt capture · metrics dashboard page · email notifications · payment scheduling · supplier portal · multi-currency · self-hosted LLM.
