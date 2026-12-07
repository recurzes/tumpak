# Codebase map

Read this before opening code. Fix it in the same change when it's wrong.

## Project in one paragraph

Tumpak is a three-way-match accounts payable tool for a Philippine distributor. Supplier invoices (PDFs) come in, get read into fields, and are matched against purchase orders and goods receipts. Clean ones are approved by plain code, and the rest go to a reviewer with reason codes. Stack: Python 3.13, FastAPI, SQLAlchemy 2 + Alembic on Postgres 17, ARQ workers on Redis, pymupdf + Tesseract for text, an LLM via OpenRouter (`fake` by default) for field extraction; a React review screen in `frontend/` (Vite, TypeScript, TanStack Query, React Router). Run it with `make up` (Postgres, Redis, worker), `make seed`, create a login with `cd backend && uv run python -m scripts.create_user you@example.com --role admin`, then start the API with `JWT_SECRET` set: `cd backend && uv run uvicorn app.main:app --reload` (the `fastapi` CLI isn't installed). Review screen: `cd frontend && npm install && npm run dev`, then open http://localhost:5173. Email intake: `docker compose -f docker-compose.dev.yml --profile email up -d n8n`, see `n8n/README.md`. Tests: `cd backend && uv run pytest` (needs Postgres up; OCR tests need `tesseract` on the PATH) and `cd frontend && npm test`. Production: `docker-compose.prod.yml` (`docs/deploy.md`), deployed with Dokploy behind a cloudflared tunnel, with the database on Neon (`DATABASE_URL`); backups in `docs/backups.md`.

## Domain folders

### `backend/app/`

- **Purpose:** the whole backend: API, worker jobs, matching engine, database models.
- **Contents:**
  - `main.py` - FastAPI app: `/healthz`, `/auth/login`, `/me`, `/invoices/upload`, `/ingest/email`, `/admin/imports/purchase-orders`, `/admin/imports/receipts`, `/admin/api-keys`, and the review API (`GET /invoices`, `/invoices/counts`, `GET /invoices/{id}`, `/{id}/document`, `/{id}/audit`, `POST /{id}/approve`, `/{id}/reject`, `GET /exports/approved.csv`, `/exports/audit.csv`). Each route takes a `Reviewer`, `Admin` or `ApiKeyTenant` parameter and passes its `tenant_id` on; `_ingest`, the PDF check and dedupe shared by upload and email; `request_log` middleware (one JSON line per request, `X-Request-ID`); CORS middleware only when `CORS_ORIGIN` is set
  - `auth.py` - argon2 passwords, `login()`, JWTs, `require_reviewer` / `require_admin` (the `Reviewer` / `Admin` types), API keys (`create_api_key`, `require_api_key`)
  - `worker.py` - ARQ worker: `extract_invoice` (extract then match), `rematch_invoice`, and the `sweep_invoices` cron every 5 minutes
  - `observability.py` - `setup()`: structlog JSON logs, and Sentry when `SENTRY_DSN` is set; `scrub()` and `SENTRY_OPTIONS` keep invoice data out of Sentry
  - `domain.py` - plain Pydantic types and enums: invoice, PO, receipt, `ReasonCode`, `InvoiceStatus`, `Tolerances`, `MatchResult`, `MatchDetail`
  - `matching.py` - the pure three-way match
  - `match_job.py` - runs the match against the database and records the decision
  - `review.py` - the review API's logic: queue with keyset pages, `count_by_status`, one invoice in full, the original PDF, approve/reject, audit trail, streamed CSV exports
  - `imports.py` - CSV imports for POs and receipts, plus the shared `upsert` helper
  - `sweeper.py` - re-queues stuck invoices and flags long waits for a receipt
  - `ingest.py` - stores an uploaded or emailed PDF and creates a `queued` invoice in the caller's tenant, deduped by file hash within it; `DEMO_TENANT_NAME`
  - `extraction_job.py` - PDF → text → LLM → validated fields → `extracted`; duplicate and unknown-vendor checks; `_record_call` writes each LLM call's tokens and cost to `llm_calls`
  - `extraction.py` - `Extractor` protocol (returns a `Draft`: text plus `LlmUsage`), `FakeExtractor` ($0 usage), `get_extractor` (passes the per-token prices)
  - `llm_extractor.py` - OpenRouter extractor (OpenAI SDK, OpenRouter base URL) with a JSON schema that hosts must honour; `usage()` prices tokens; `ExtractionError.usage` is set when the provider billed for an unusable answer
  - `extraction_validation.py` - parses the LLM draft and cross-checks the sums
  - `pdf_text.py` - text layer first, OCR (Tesseract) when a page has under 100 characters
  - `pii.py` - strips emails and phone numbers before text reaches an LLM
  - `storage.py` - `Storage` protocol and `DiskStorage`
  - `status.py` - `ALLOWED_TRANSITIONS` and `transition()`
  - `audit.py` - `write_audit()`
  - `models.py` - SQLAlchemy tables
  - `config.py` - `Settings` from env vars; an empty variable counts as unset
- **Core functions:**
  - `current_user()` / `require_reviewer()` / `require_admin()` in `auth.py`
    - **What it does:** reads the bearer JWT (user id, email, role, `tenant_id`), 401 if missing, expired or forged, 403 if the role is wrong. Admins pass reviewer checks.
    - **Feature context:** every route except `/healthz`, `/auth/login` and `/ingest/email` (API key) is behind one of these (branches 55, 56).
    - **Talking point:** "the token says who you are and which company you belong to; every query uses that company id."
  - `match_invoice()` in `matching.py`
    - **What it does:** given an invoice, its PO (or none) and its receipts, returns clean / exception / awaiting_receipt, every reason code, and per-reason details (SKU, expected, actual).
    - **Feature context:** the core design decision: approval is testable code, never the LLM. No database, clock or network.
    - **Talking point:** "this is the brain; everything else just feeds it data and records what it said."
  - `run_match()` in `match_job.py`
    - **What it does:** loads the invoice, its PO by printed PO number within the tenant, and the receipts, then calls `match_invoice`. In one transaction it writes a `match_results` row, the status change, a system approval if clean, and the audit rows.
    - **Feature context:** the moment the system starts deciding (branch 34). Also used for re-matches after a receipt import (35). Only `extracted` and `awaiting_receipt` invoices are matched.
    - **Talking point:** "a decision can't exist without its audit row: they commit together or not at all."
  - `import_purchase_orders()` / `import_receipts()` in `imports.py`
    - **What it does:** parses a CSV, validates every row, reports all bad rows by spreadsheet row number, then upserts on natural keys in one transaction. The receipt import returns the invoices waiting on those POs.
    - **Feature context:** gets POs and receipts in without an ERP (branches 32, 33). Formats in `docs/csv-formats.md`.
    - **Talking point:** "import the same file twice and nothing doubles; one bad row and nothing is saved."
  - `sweep()` in `sweeper.py`
    - **What it does:** `processing` for over 10 minutes goes back to `queued` (after 3 times, `extraction_failed`). `awaiting_receipt` for over 5 days goes to `exception` with `NO_RECEIPT`. Takes `now` as an argument.
    - **Feature context:** the safety net, so nothing gets stuck silently (branch 36, drill 60).
    - **Talking point:** "if the worker dies mid-invoice, this picks it up within 15 minutes."
  - `run_extraction()` in `extraction_job.py`
    - **What it does:** `queued → processing → extracted` (or `extraction_failed`, `duplicate`, or `exception` for an unknown vendor). The slow LLM call runs outside any transaction.
    - **Feature context:** turns a PDF into invoice fields and lines (branch 30).
    - **Talking point:** "PII is stripped before the text leaves the building, and a misread invoice never reaches the matcher."
    - **Cost:** every call the provider answers gets an `llm_calls` row in its own transaction before validation, so retries and failures are counted (branch 66).
  - `decide()` in `review.py`
    - **What it does:** one conditional UPDATE (`id`, `version`, status `exception`) bumps the version; no row means 404 or 409. Then the status change, the decision and the audit rows, all in one transaction.
    - **Feature context:** approve and reject (branch 41). Two people clicking at once get one 200 and one 409.
    - **Talking point:** "the database decides who was first, so a double approval can't happen."
  - `list_invoices()` / `invoice_detail()` in `review.py`
    - **What it does:** the queue, newest first with a `<micros>_<id>` cursor, and everything for one invoice: lines, PO, receipts, latest match result and decision, `version`. Reason codes come from the latest match result, else from the audit trail.
    - **Feature context:** the data for the queue and review screens (branches 39, 40).
    - **Talking point:** "one call gives the review screen everything, including the version it must send back."
  - `export_approved()` / `export_audit()` in `review.py`
    - **What it does:** streams CSV rows for a Manila date range, escaping text that Excel would run as a formula.
    - **Feature context:** how finance takes data out in V1 (branch 43).
    - **Talking point:** "rows go out as they're read, so a big export never sits in memory."
  - `transition()` in `status.py`
    - **What it does:** refuses illegal status changes, sets `status_changed_at`, and writes an audit row. Never commits.
    - **Feature context:** every status change goes through here (branch 29).
    - **Talking point:** "the status machine is one dictionary you can read in ten seconds."
  - `write_audit()` in `audit.py`
    - **What it does:** adds an append-only audit row to the caller's transaction. Decimals are stored as strings.
    - **Feature context:** who or what decided, and why (branch 16).
    - **Talking point:** "the database itself blocks edits and deletes on this table."
- **Depends on:** Postgres, Redis, Tesseract, an LLM provider when `EXTRACTOR` isn't `fake`.
- **Used by:** the API process, the ARQ worker, `backend/scripts/`, tests.
- **Add a feature here by:**
  1. Put pure rules in `matching.py` or `domain.py` and test them without a database.
  2. Put database work in a `*_job.py` style function that takes an `Engine` and owns its transaction.
  3. Expose it via `main.py` with a `Reviewer` or `Admin` parameter, pass `user.tenant_id` down, and add the route to the sets in `tests/test_auth.py`; or via `worker.py`.
  4. Change status only through `transition()`.
- **Gotchas:**
  - Without `JWT_SECRET` nobody can log in (503). Tokens aren't checked against the database, so a deleted user keeps access until the token expires (8 hours).
  - `/ingest/email` needs an `X-API-Key` from `POST /admin/api-keys`; the key's tenant owns the invoice. The subject is accepted but not stored.
  - Another tenant's invoice is a 404, never a 403, so ids can't be probed.
  - Tests that patch `app.state` must use `monkeypatch.setattr(..., raising=False)`: undo deletes Starlette `State` attributes.
  - If `run_match` keeps failing after extraction, the invoice stays `extracted`; the sweeper doesn't look at that status.
  - Human decisions record `decided_by_user_id` and the user's email as audit actor; rows from before stage 10 say `reviewer`.
  - Review responses are pre-dumped with Pydantic's JSON mode so decimals stay strings; FastAPI's own encoder would turn them into floats.
  - Logs and Sentry get ids, statuses and error types only: never amounts, vendor names or exception messages (a database error can quote the row). `tests/test_observability.py` checks this.
  - Sentry still sends the source lines around each stack frame, so client data must never sit in code.
  - `/invoices/counts` must stay declared before `/invoices/{invoice_id}`, or "counts" is read as an id (422).

### `frontend/`

- **Purpose:** the clerk's review screen: the queue, one invoice beside its PO and receipts, decisions, uploads, exports.
- **Contents:**
  - `src/main.tsx` - query client, routes (`/login`, `/` queue, `/invoices/:id` detail), layout with the `/healthz` indicator, the user and Log out; no token sends you to `/login`
  - `src/Login.tsx` - the login form; stores the token and clears the query cache
  - `src/api.ts` - `api()` / `request()` / `postJson()` / `fetchBlob()` fetch helpers, all through `authFetch` (adds the token; any 401 clears it and goes to `/login`); `getToken` / `setToken` (localStorage); `ApiError` (message + HTTP status), response types; base URL from `VITE_API_URL` (default `/api`)
  - `src/Queue.tsx` - tabs, table, Load more, `FailedCount` (red link to the Failed tab, from `/invoices/counts`), `UploadButton`, `ExportPanel`
  - `src/Detail.tsx` - header, two columns, `LineComparison`, `DecisionPanel` (approve/reject, 409 handling), `AuditPanel`
  - `src/format.ts` - status labels, `reasonSentences`, `compareLines`, peso formatting; tested in `format.test.ts`
  - `src/ui.tsx` - `ErrorBanner`, `ReasonBadges`, `StatusTag`, `Skeleton`
  - `src/styles.css` - all styles, plain CSS
  - `vite.config.ts` - dev proxy `/api` → `http://127.0.0.1:8000` (prefix stripped)
- **Core functions:**
  - `reasonSentences()` in `format.ts`
    - **What it does:** turns reason codes into sentences, one per match detail when the details are at hand ("SKU-1: price ₱103.40 is 3.4% above PO price ₱100.00"), else one plain sentence per code.
    - **Feature context:** no raw code like `PRICE_OVER_TOLERANCE` reaches the clerk (branch 46). The queue has no details, so it shows the plain sentences.
    - **Talking point:** "the engine speaks in codes; this is where they become something a clerk can act on."
  - `compareLines()` in `format.ts`
    - **What it does:** lines invoice lines up with PO lines by SKU, then adds PO lines that weren't billed, with received quantities summed over receipts. Price and quantity flags come only from the match details.
    - **Feature context:** shows exactly which cell is out of tolerance (branch 48).
    - **Talking point:** "the screen never re-checks tolerances itself, so it can't disagree with the engine."
  - `DecisionPanel` in `Detail.tsx`
    - **What it does:** approve or reject (reject needs a reason) with an optional note, sending back the detail's `version`; on success back to the queue, on 409 "Someone already decided this" and a reload.
    - **Feature context:** branches 49 and 50, the user-facing half of `review.decide`.
    - **Talking point:** "a lost race shows a message and the winner's decision, never a silent failure."
- **Depends on:** the review, upload and export endpoints in `backend/app/main.py`.
- **Used by:** clerks in a browser.
- **Add a feature here by:**
  1. Add the response type and call in `api.ts`.
  2. Fetch it with `useQuery` / `useMutation` in the page that shows it; invalidate `["invoices"]`, `["invoice", id]` or `["audit", id]` after a change.
  3. Put pure display logic in `format.ts` with a test.
- **Gotchas:**
  - Money and quantities are strings end to end; only percentages are computed with `Number`.
  - A stopped API comes back from the proxy as a plain-text 502; `api()` turns it into a readable error.
  - No polling: an uploaded invoice's status changes show on the next refetch (window focus or navigation).
  - Links can't send the token, so the PDF and the exports go through `fetchBlob` instead of `<a href>`.
  - Nothing in the screen is admin-only yet (imports and API keys are API-only), so there's nothing to hide from reviewers.

### `backend/migrations/`

- **Purpose:** Alembic schema history.
- **Contents:**
  - `versions/0001_core_tables.py` - tenants, users, vendors
  - `versions/0002_po_receipt_tables.py` - purchase orders, PO lines, goods receipts, GRN lines
  - `versions/0003_invoice_tables.py` - source documents, invoices, invoice lines, partial unique index on invoice number
  - `versions/0004_decision_audit_tables.py` - match results, decisions, append-only audit log
  - `versions/0005_decision_reason.py` - `decisions.reason` for rejections
  - `versions/0006_api_keys.py` - `api_keys` (tenant, name, key hash)
  - `versions/0007_llm_calls.py` - `llm_calls` (invoice, model, tokens, `cost_usd`)
  - `versions/0008_invoice_metrics_view.py` - the `invoice_metrics` view: the four headline numbers per tenant; its docstring holds the definitions
  - `env.py` - reads `DATABASE_URL`, or `config.attributes["database_url"]` in tests
- **Depends on:** `app/models.py` metadata.
- **Used by:** `make migrate`, the test `engine` fixture.
- **Add a feature here by:** change `models.py`, then `uv run alembic revision -m "..."` and write the upgrade and downgrade by hand.
- **Gotchas:** `test_migrations.py` checks that the models and migrations agree. Views aren't models, so `alembic check` doesn't see `invoice_metrics`; change it with a new migration that replaces it.

### `backend/scripts/`

- **Purpose:** dev tools: fake data, seeding, reports.
- **Contents:**
  - `fake_data.py` - deterministic 50-invoice dataset, `plant_errors` (8 planted problems with labels), JSON read/write in `data/fake/`
  - `seed.py` - loads the fake dataset into the database as `extracted` invoices; safe to re-run
  - `create_user.py` - the only way to make a user: `python -m scripts.create_user EMAIL --role reviewer|admin [--tenant NAME]`, asks for the password; creates the tenant if missing
  - `match_report.py` - runs the pure matcher over the fake data and prints caught vs planted
  - `render_samples.py` - renders 30 sample invoice PDFs (every 3rd a fake scan) to `data/sample_invoices/`
  - `accuracy_report.py` - runs an extractor over the sample PDFs and scores each field
  - `sentry_check.py` - sends one deliberate, scrubbed error to Sentry (needs `SENTRY_DSN`)
  - `add_vendors.py` - adds vendors to a tenant by name (`--tenant`); the only way outside `seed`
  - `e2e_batch.py` - branch 72: imports the fake POs and receipts, renders and uploads all 50 PDFs to a live site, waits, and checks each invoice ended as planted (`check()`, tested in `test_e2e_batch.py`). Needs a real extractor and an admin in a tenant kept for it
  - `metrics_report.py` - `make metrics`: reads `invoice_metrics` for one tenant (`--tenant`, default the demo tenant) and prints it beside the "before" estimates in `backend/metrics_before.toml`
- **Depends on:** `app/`.
- **Used by:** `make seed`, tests, manual runs (`uv run python -m scripts.<name>`).
- **Add a feature here by:** add a module with a `main()`, run it as `python -m scripts.<name>`.
- **Gotchas:** `seed` leaves invoices `extracted` and nothing queues them for matching, so `make metrics` after `make seed` shows no approvals until each one is matched (`test_metrics.py` does it with `run_match`). Seeded invoices skip extraction, so their cost is n/a.

### `backend/tests/`

- **Purpose:** pytest suite. Each DB test gets a freshly migrated `tumpak_test` database.
- **Contents:** one `test_<module>.py` per app module; `test_failure_drills.py` holds the stage 11 drills (kill, duplicate email, LLM timeout, concurrent approve); `test_auth.py` holds the role table for every route and the cross-tenant tests; `conftest.py` (database fixtures, a test `JWT_SECRET` for every test), `factories.py` (`make_tenant`, `demo_tenant`, `make_user`, `auth_header`, `make_vendor`, `make_invoice`, `make_pdf`), `fixtures/pdfs/`.
- **Gotchas:** on some Windows machines `localhost` stalls on IPv6; set `DATABASE_URL=postgresql://tumpak:tumpak@127.0.0.1:5432/tumpak` if DB tests hang (and `REDIS_URL=redis://127.0.0.1:6379/0` if the API times out on startup).

## Root files

- `Makefile` - `up`, `down`, `migrate`, `seed`, `metrics`
- `backend/metrics_before.toml` - the client's "before" numbers (estimates, with a note each) for `make metrics`
- `docker-compose.dev.yml` - Postgres, Redis (both bound to 127.0.0.1), the worker, and n8n on 127.0.0.1:5678 behind the opt-in `email` profile
- `.env.example` - copy to `.env`; database, Redis, extractor, LLM API key and per-token prices, `JWT_SECRET` and `SENTRY_DSN` settings
- `backend/pyproject.toml`, `backend/uv.lock` - dependencies (uv)
- `frontend/package.json`, `frontend/package-lock.json` - frontend dependencies and scripts (`dev`, `build`, `test`)
- `frontend/.env.example` - `VITE_API_URL`
- `backend/Dockerfile` - API, worker and migrate image (includes Tesseract, code copied in; the dev worker mounts `backend/` over it)
- `backend/.dockerignore`, `frontend/.dockerignore` - keep `.venv`, `storage`, tests, `node_modules` out of images
- `docker-compose.prod.yml` - production: Redis, one-shot `migrate` (alembic, every deploy), API, worker, `web`, and n8n behind `COMPOSE_PROFILES=email`. Health checks on all; only `web` is published, on `127.0.0.1:${WEB_PORT}`. No Postgres service: the database is Neon, via the required `DATABASE_URL`. Volumes `pdfs` (`/app/storage`), `redis_data`, `n8n_data`
- `.env.prod.example` - every production variable; `DATABASE_URL` (Neon direct string) and `JWT_SECRET` are required; `CORS_ORIGIN` only when the review screen is hosted elsewhere (Cloudflare Pages)
- `frontend/Dockerfile`, `frontend/nginx.conf` - builds the screen and serves it with nginx; `/api/` and `/healthz` proxy to `api:8000`, re-resolved every 10s so a recreated API container is found
- `backend/alembic.ini` - Alembic config
- `ruff.toml`, `.pre-commit-config.yaml`, `.editorconfig` - lint and format
- `.github/workflows/ci.yml` - installs Tesseract, then ruff check, ruff format check, pytest
- `CLAUDE.md`, `AGENTS.md` - working rules for coding agents
- `README.md` - project readme

## Files outside any domain folder

- `data/fake/` - the fake dataset JSON, written by `fake_data.py`, read by seed and tests
- `data/sample_invoices/` - 30 rendered sample PDFs, each with an `INV-xxxx.json` truth file beside it
- `docs/csv-formats.md` - PO and receipt CSV columns, for whoever prepares the files
- `docs/spike-ocr.md` - OCR spike findings
- `docs/failure-drills.md` - what each stage 11 drill broke and what happened
- `docs/deploy.md` - local prod run, Dokploy, cloudflared, first login, the live 50-invoice check, n8n in production
- `docs/backups.md` - nightly backup, restore test, full restore
- `docs/demo-script.md` - the 3-minute demo, cost-figure warning, rehearsal log
- `docs/local-demo.md` - local setup on Windows/PowerShell with a real extractor: which process reads `.env` vs the shell, the E2E tenant + `e2e_batch` against `http://127.0.0.1:8000`, tests, a local demo shot list, troubleshooting (port 5432 clash, worker not recreated)
- `deploy/backup.sh` - `pg_dump` of Neon (URL read from the `api` container, run in a throwaway `postgres:17-alpine`), row counts and a tarball of the PDFs into `backups/<stamp>/`, then `rclone copy` to `$RCLONE_REMOTE`; keeps 7 days. Run from the repo root on the VM by cron
- `deploy/restore-test.sh` - restores a backup into a throwaway local Postgres container (never Neon), checks each table has at least the counted rows and every uploaded PDF is in the tarball, removes it
- `deploy/count-rows.sql` - `table|rows` for every table, shared by both scripts
- `notes/` - specs, roadmap, per-branch backend specs, this map, the unspecced-additions log
- `n8n/` - `email-intake.json` (IMAP test inbox → one item per PDF attachment → `POST /ingest/email`, no credentials in it) and a README with setup steps; mounted read-only at `/workflows` in the n8n container

## How domains connect

- Upload: `main.upload_invoice` → `main._ingest` → `ingest.ingest_pdf` → queue `extract_invoice`.
- Login: `main.login` → `auth.login` → JWT; every other call → `auth.current_user` → `Reviewer` / `Admin` → its `tenant_id` into `review`, `ingest` or `imports`.
- Email: n8n workflow → `main.ingest_email` (`X-API-Key` → `auth.require_api_key` gives the tenant) → `main._ingest` → same path as upload, with `source='email'` and the sender.
- Worker: `extract_invoice` → `extraction_job.run_extraction` (each LLM call → `llm_calls`) → if `extracted`, `match_job.run_match` → `matching.match_invoice`.
- Metrics: `make metrics` → `scripts.metrics_report` → `invoice_metrics` view (over `invoices`, `decisions`, `audit_log`, `llm_calls`, `source_documents`) + `metrics_before.toml`.
- Receipts: `main.import_receipts_csv` → `imports.import_receipts` commits → queue `rematch_invoice` per waiting invoice → `run_match`.
- Review: `main` endpoints → `review.*` (sync, FastAPI runs them in a thread) → `match_job._load_po` for the detail's PO and receipts; `review.decide` → `status.transition` + `audit.write_audit`.
- Cron: `sweep_invoices` every 5 minutes → `sweeper.sweep` → queue `extract_invoice` for re-queued invoices.
- Every status change → `status.transition` → `audit.write_audit`.
- Logs: `main` and `worker` call `observability.setup` at import; both log through `structlog` to stdout as JSON.
- Review screen: browser → Vite dev proxy `/api` (with the bearer token) → `main` review, upload and export endpoints; queries refetch after a decision or upload.

## Where to add things

- New match rule? `matching.py` (pure, with a test in `test_matching.py`), then a `ReasonCode` in `domain.py`.
- New status or status move? `domain.InvoiceStatus` and `status.ALLOWED_TRANSITIONS`, plus the check constraint via a migration.
- New table or column? `models.py` + a migration in `backend/migrations/versions/`.
- New endpoint? `main.py` with a `Reviewer` / `Admin` parameter, logic in its own module taking `tenant_id`, and a line in the route sets of `tests/test_auth.py`.
- New user or tenant? `scripts/create_user.py`.
- New review screen data or export? `review.py`; exports go through `_stream_csv` so escaping stays shared.
- New intake channel? An endpoint calling `main._ingest` with its own `source`, so dedupe stays shared.
- New background job? A function in `worker.py`, added to `WorkerSettings.functions` or `cron_jobs`.
- New CSV import? `imports.py`, reusing `_parse` and `upsert`; document it in `docs/csv-formats.md`.
- New LLM provider? `llm_extractor.py` and `extraction.get_extractor`.
- New screen or panel? `frontend/src/`, a route in `main.tsx`, the call in `api.ts`.
- New log line? `structlog.get_logger()` with ids, statuses and error types as fields, never invoice content.
- New production service or env var? `docker-compose.prod.yml` (the `x-backend` env block for API/worker settings) and `.env.prod.example`.
- New table holding client data? Nothing to do for backups: `pg_dump` and the row counts cover every table.
- New headline number? A new migration that replaces the `invoice_metrics` view, a row in `METRICS` in `scripts/metrics_report.py`, and its "before" in `metrics_before.toml`.
- New reason code? Also add its sentence to `GENERIC` (and `fromDetail` if it has details) in `frontend/src/format.ts`.

---

Last verified: 2026-12-07T12:01:56+08:00 at `07ac458` (production database moved to Neon; LLM extractor moved to OpenRouter; run instructions, root files and `docs/` rechecked while writing `docs/local-demo.md`; domain sections last fully checked 2026-11-10 at `271d705`).
