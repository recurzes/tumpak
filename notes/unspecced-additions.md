# Unspecced additions

Newest first.

### CORS for a review screen hosted on Cloudflare Pages

- **Timestamp:** 2026-12-07T13:18:04+08:00
- **Commit:** TODO after your commit (user commits manually)
- **Branch:** `feat/pages-cors`
- **PR / Issue:** none
- **Requested by:** user in chat
- **Related milestone:** Stage 13 (branch 69 serves the review screen from nginx in the prod compose)
- **Why it's not in the spec:** The spec serves the review screen and the API from one origin through nginx. The user hosts the review screen on Cloudflare Pages, so the browser calls the API cross-origin.
- **What changed:**
  - `backend/app/config.py` - optional `cors_origin` setting
  - `backend/app/main.py` - `CORSMiddleware` for that one origin, only when set; no credentials mode (bearer tokens)
  - `docker-compose.prod.yml`, `.env.prod.example`, `README.md` - `CORS_ORIGIN`
  - `notes/codebase-map.md` - `main.py` and `.env.prod.example` lines
- **DB / env / dependency changes:** optional prod env var `CORS_ORIGIN`; the Pages build needs `VITE_API_URL` (already existed)
- **Status:** active
- **Notes:** One origin only, so Pages preview URLs (`<hash>.<project>.pages.dev`) are refused. The `web` service is still in the prod compose and unused when Pages hosts the screen.

### Production database on Neon instead of a Postgres container

- **Timestamp:** 2026-12-07T12:01:56+08:00
- **Commit:** TODO after your commit (user commits manually)
- **Branch:** `feat/neon-database`
- **PR / Issue:** none
- **Requested by:** user in chat
- **Related milestone:** Stage 13 (changes branch 69 prod compose and 71 backups)
- **Why it's not in the spec:** Branch 69 puts Postgres in the production compose with a persistent volume. The user chose a managed Neon database instead.
- **What changed:**
  - `docker-compose.prod.yml` - `postgres` service and `postgres_data` volume removed; `DATABASE_URL` is required from the environment; `migrate` no longer waits on Postgres
  - `backend/app/main.py`, `backend/app/worker.py` - `pool_pre_ping=True`, so connections dropped by Neon's idle suspend are replaced
  - `deploy/backup.sh` - dumps Neon through a throwaway `postgres:17-alpine` client, URL read from the `api` container
  - `deploy/restore-test.sh` - restores into a throwaway local Postgres container with `--no-privileges`, never into Neon
  - `.env.prod.example`, `README.md`, `docs/deploy.md`, `docs/backups.md` - Neon setup, new restore paths
  - `notes/codebase-map.md` - root files, deploy scripts, footer
- **DB / env / dependency changes:** prod env var `DATABASE_URL` now required; `POSTGRES_PASSWORD`, `POSTGRES_USER`, `POSTGRES_DB` no longer used in production
- **Status:** active
- **Notes:** Neon project must be Postgres 17 (backup client version). Use the direct, non-pooler string. Neon is a third party holding all invoice data: tell the client's owner. An existing production Postgres volume isn't migrated by this change; move data with `pg_dump`/`pg_restore` if there is any.

### OpenRouter extractor replaces the Anthropic and OpenAI adapters

- **Timestamp:** 2026-12-07T11:16:52+08:00
- **Commit:** TODO after your commit (user commits manually)
- **Branch:** `feat/openrouter-extractor`
- **PR / Issue:** none
- **Requested by:** user in chat
- **Related milestone:** Stage 4 (branch 25, provider choice)
- **Why it's not in the spec:** The spec left the provider open between Anthropic and OpenAI. The user picked OpenRouter, which neither adapter covered.
- **What changed:**
  - `backend/app/llm_extractor.py` - `OpenAIExtractor` renamed `OpenRouterExtractor`, pointed at `https://openrouter.ai/api/v1`, sends `provider.require_parameters: true`; `AnthropicExtractor` removed
  - `backend/app/config.py` / `extraction.py` - `EXTRACTOR` is `fake` or `openrouter`; `openrouter_api_key`, `openrouter_model` replace the four anthropic/openai settings
  - `backend/tests/` - tests moved to the OpenRouter adapter
  - `.env*.example`, `docker-compose.prod.yml`, `README.md`, `docs/` - new env var names
  - `notes/Tumpak Architecture Spec.md` - provider entry now names OpenRouter
- **DB / env / dependency changes:** removed package `anthropic`; env vars `ANTHROPIC_API_KEY`, `ANTHROPIC_MODEL`, `OPENAI_API_KEY`, `OPENAI_MODEL` replaced by `OPENROUTER_API_KEY`, `OPENROUTER_MODEL`
- **Status:** active
- **Notes:** `OPENROUTER_MODEL` has no default. Anthropic's server-side refusal fallback is gone with the adapter. Existing `.env` files must be updated by hand.

### Local setup and demo guide (`docs/local-demo.md`)

- **Timestamp:** 2026-11-24T15:17:25+08:00
- **Commit:** `114032e` (message: "docs: add local setup and demo guide")
- **Branch:** `chore/stage-13-ship`
- **PR / Issue:** none
- **Requested by:** user in chat (for a portfolio demo video)
- **Related milestone:** Stage 13 (next to branches 73 README and 74 demo script)
- **Why it's not in the spec:** Branch 74's demo script targets the live Dokploy site. Nothing specs a full local run with a real extractor and the 50-invoice batch.
- **What changed:**
  - `docs/local-demo.md` - prerequisites, which process reads `.env` vs the shell, start steps, E2E tenant + `scripts.e2e_batch` against `http://127.0.0.1:8000`, tests, local shot list, troubleshooting
  - `README.md` - one link under "More docs"
  - `notes/codebase-map.md` - entry for the new doc, footer
- **DB / env / dependency changes:** none
- **Status:** active
- **Notes:** Checked locally: stack up, migrations, API `/healthz` and auth, pytest (302 pass, 4 fail without Tesseract), ruff, `npm test`. The paid `e2e_batch` run and `create_user` (interactive password prompt) weren't run.

### `scripts/add_vendors.py`

- **Timestamp:** 2026-11-10T17:47:19+08:00
- **Commit:** not committed yet (user commits this batch manually; fill in the hash afterwards)
- **Branch:** `chore/stage-13-ship`
- **PR / Issue:** none
- **Requested by:** required by `test/e2e-50-batch` (72): PDFs from unknown vendors become exceptions, and there was no way to add vendors outside `seed`
- **Related milestone:** Stage 13 (roadmap Phase L)
- **Why it's not in the spec:** No branch adds vendors to a live tenant; the seed only fills the demo tenant from the fake data.
- **What changed:**
  - `backend/scripts/add_vendors.py` - `--tenant NAME` plus vendor names, upserted on `(tenant_id, name)`
- **DB / env / dependency changes:** none
- **Status:** active
- **Notes:** No aliases yet. The tenant must exist (`create_user` makes it). Also how a real client's vendors get in for now.

### Empty env vars count as unset (`env_ignore_empty`)

- **Timestamp:** 2026-11-10T17:47:19+08:00
- **Commit:** not committed yet (user commits this batch manually; fill in the hash afterwards)
- **Branch:** `chore/stage-13-ship`
- **PR / Issue:** none
- **Requested by:** required by `chore/prod-compose` (69)
- **Related milestone:** Stage 13 (roadmap Phase L)
- **Why it's not in the spec:** The prod compose passes every optional setting as `${VAR:-}`, and an empty `LLM_*_USD_PER_MTOK` used to stop startup with a validation error.
- **What changed:**
  - `backend/app/config.py` - `model_config = SettingsConfigDict(env_ignore_empty=True)`
  - `.env.example` - the two price variables are no longer commented out
- **DB / env / dependency changes:** none
- **Status:** active
- **Notes:** An empty `ANTHROPIC_MODEL` now falls back to the default model instead of being `""`.

### n8n in the production compose (opt-in)

- **Timestamp:** 2026-11-10T17:47:19+08:00
- **Commit:** not committed yet (user commits this batch manually; fill in the hash afterwards)
- **Branch:** `chore/stage-13-ship`
- **PR / Issue:** none
- **Requested by:** user in chat (answering the spec gap in branches 38 and 69)
- **Related milestone:** Stage 13 (roadmap Phase L)
- **Why it's not in the spec:** Branch 69 lists API, worker, Postgres, Redis and the frontend only, but the demo (74) needs email working on the live system.
- **What changed:**
  - `docker-compose.prod.yml` - `n8n` service behind the `email` profile, on the VM's 127.0.0.1:5678 only
  - `.env.prod.example` - `COMPOSE_PROFILES`
  - `docs/deploy.md` - turning it on, SSH tunnel, workflow URL `http://api:8000/ingest/email`
- **DB / env / dependency changes:** `COMPOSE_PROFILES=email` turns it on; `n8n_data` volume
- **Status:** active
- **Notes:** `n8n/email-intake.json` still points at `host.docker.internal:8000` for dev; the URL is changed in the node after importing on the live system. `n8n_data` holds the IMAP and API key credentials and isn't in the nightly backup.

### `LLM_INPUT_USD_PER_MTOK` / `LLM_OUTPUT_USD_PER_MTOK` settings

- **Timestamp:** 2026-11-09T17:05:09+08:00
- **Commit:** not committed yet (user commits this batch manually; fill in the hash afterwards)
- **Branch:** `feat/stage-12-metrics`
- **PR / Issue:** none
- **Requested by:** required by `feat/llm-cost-tracking` (66), which asks for an estimated cost but names no price source
- **Related milestone:** Stage 12 (roadmap Phase K)
- **Why it's not in the spec:** A cost needs a price per token, and prices change and differ by model, so they're config rather than code.
- **What changed:**
  - `backend/app/config.py` - two optional `Decimal` settings
  - `backend/app/extraction.py` - `get_extractor` passes them to the real extractors
  - `.env.example` - documented, commented out
- **DB / env / dependency changes:** two new optional env vars
- **Status:** active
- **Notes:** Unset means tokens are recorded but `cost_usd` is NULL and the report shows n/a. An empty value is a startup error, so keep them commented out until set. The price applies to whatever model answered, so a server-side fallback to another model is priced at the configured model's rate.

### `GET /invoices/counts`

- **Timestamp:** 2026-11-09T12:46:51+08:00
- **Commit:** not committed yet (user commits this batch manually; fill in the hash afterwards)
- **Branch:** `feat/stage-11-hardening`
- **PR / Issue:** none
- **Requested by:** required by `feat/ui-failed-extraction-banner` (65), whose spec gap says `GET /invoices` has no count
- **Related milestone:** Stage 11 (roadmap Phase J)
- **Why it's not in the spec:** The red failed count needs a number, and the list endpoint only returns pages.
- **What changed:**
  - `backend/app/review.py` - `count_by_status()`, one grouped query in the caller's tenant
  - `backend/app/main.py` - the route, declared before `/invoices/{invoice_id}`
  - `backend/tests/test_auth.py` - route added to the reviewer set; another tenant gets `{}`
  - `frontend/src/Queue.tsx` - `FailedCount` reads `extraction_failed` from it
- **DB / env / dependency changes:** none
- **Status:** active
- **Notes:** Returns every status, not just failed, since it's the same query. Statuses with no invoices are left out.

### `X-Request-ID` response header and Sentry tag

- **Timestamp:** 2026-11-09T12:46:51+08:00
- **Commit:** not committed yet (user commits this batch manually; fill in the hash afterwards)
- **Branch:** `feat/stage-11-hardening`
- **PR / Issue:** none
- **Requested by:** other (part of `feat/observability` (64), which asks only for a request id in the logs)
- **Related milestone:** Stage 11 (roadmap Phase J)
- **Why it's not in the spec:** A request id that only lives in the logs can't be matched to a user's report or a Sentry error.
- **What changed:**
  - `backend/app/main.py` - `request_log` middleware sets the header and `sentry_sdk.set_tag("request_id", ...)`
- **DB / env / dependency changes:** none
- **Status:** active
- **Notes:** The id is always generated by the API; an incoming `X-Request-ID` is ignored.

### `SENTRY_DSN` setting and `scripts/sentry_check.py`

- **Timestamp:** 2026-11-09T12:46:51+08:00
- **Commit:** not committed yet (user commits this batch manually; fill in the hash afterwards)
- **Branch:** `feat/stage-11-hardening`
- **PR / Issue:** none
- **Requested by:** required by `feat/observability` (64), "a deliberate test error shows up in Sentry"
- **Related milestone:** Stage 11 (roadmap Phase J)
- **Why it's not in the spec:** The spec asks for Sentry but names no setting, and the done check needs a way to raise a deliberate error.
- **What changed:**
  - `backend/app/config.py` - `sentry_dsn`, unset by default
  - `backend/scripts/sentry_check.py` - sends one scrubbed `RuntimeError` through the same setup
  - `.env.example` - `SENTRY_DSN`, with a note that Sentry is a third party
- **DB / env / dependency changes:** new env var `SENTRY_DSN` (optional); new packages `sentry-sdk`, `structlog`
- **Status:** active
- **Notes:** The script proves the DSN and scrubbing work, not the FastAPI or arq hooks. The FastAPI hook is covered by `tests/test_observability.py` with a captured transport; the arq hook isn't tested.

### PDF and CSV exports fetched with the login token

- **Timestamp:** 2026-11-09T12:27:14+08:00
- **Commit:** not committed yet (user commits this batch manually; fill in the hash afterwards)
- **Branch:** `feat/stage-10-auth`
- **PR / Issue:** none
- **Requested by:** required by `feat/ui-login` (59), "header on every request"
- **Related milestone:** Stage 10 (roadmap Phase I)
- **Why it's not in the spec:** The PDF and exports were plain links (branches 40, 52), which can't carry an `Authorization` header, so they would all 401 behind auth.
- **What changed:**
  - `frontend/src/api.ts` - `fetchBlob()`
  - `frontend/src/Detail.tsx` - "Open original PDF" is a button that opens the fetched PDF in a new tab
  - `frontend/src/Queue.tsx` - export buttons download the fetched CSV; errors now show as a banner
- **DB / env / dependency changes:** none
- **Status:** active
- **Notes:** The whole CSV is held in the browser before saving. Fine for V1 volumes.

### `JWT_SECRET` and `TOKEN_HOURS` settings

- **Timestamp:** 2026-11-09T12:27:14+08:00
- **Commit:** not committed yet (user commits this batch manually; fill in the hash afterwards)
- **Branch:** `feat/stage-10-auth`
- **PR / Issue:** none
- **Requested by:** required by `feat/auth-login` (55); token lifetime picked by user in chat (8 hours)
- **Related milestone:** Stage 10 (roadmap Phase I)
- **Why it's not in the spec:** The spec asks for a short-lived JWT but names no key or lifetime.
- **What changed:**
  - `backend/app/config.py` - `jwt_secret`, `token_hours` (default 8); `ingest_email_secret` removed
  - `.env.example` - `JWT_SECRET` replaces `INGEST_EMAIL_SECRET`
- **DB / env / dependency changes:** new env var `JWT_SECRET` (required to log in); `INGEST_EMAIL_SECRET` removed; new packages `argon2-cffi`, `pyjwt`
- **Status:** active
- **Notes:** No secret means login answers 503 and every token is refused.

### User CLI creates the tenant if missing

- **Timestamp:** 2026-11-09T12:27:14+08:00
- **Commit:** not committed yet (user commits this batch manually; fill in the hash afterwards)
- **Branch:** `feat/stage-10-auth`
- **PR / Issue:** none
- **Requested by:** required by `feat/auth-tenant-scoping` (57); there's no other way to make a second tenant
- **Related milestone:** Stage 10 (roadmap Phase I)
- **Why it's not in the spec:** Branch 55 asks for a CLI to create a user; tenants only came from `make seed`.
- **What changed:**
  - `backend/scripts/create_user.py` - `--tenant` (default `Demo Tenant`) is created when it doesn't exist
- **DB / env / dependency changes:** none
- **Status:** active
- **Notes:** Onboarding UI stays parked.

### "All" tab in the queue

- **Timestamp:** 2026-11-05T18:37:59+08:00
- **Commit:** not committed yet (user commits this batch manually; fill in the hash afterwards)
- **Branch:** `feat/stage-9-review-screen`
- **PR / Issue:** none
- **Requested by:** user in chat, settling the tab gap in `feat/ui-queue-list` (45) and `feat/ui-upload-button` (51)
- **Related milestone:** Stage 9 (roadmap Phase H)
- **Why it's not in the spec:** The four spec'd tabs don't show `queued`, `processing`, `rejected` or `duplicate`, so an uploaded or rejected invoice vanished from the screen.
- **What changed:**
  - `frontend/src/Queue.tsx` - a fifth tab, "All", calling `GET /invoices` with no status; the upload notice links to the new invoice and points to this tab
- **DB / env / dependency changes:** none
- **Status:** active
- **Notes:** Every tab shows a status column, so mixed statuses in "All" stay readable.

### Queue badges use plain sentences, not match details

- **Timestamp:** 2026-11-05T18:37:59+08:00
- **Commit:** not committed yet (user commits this batch manually; fill in the hash afterwards)
- **Branch:** `feat/stage-9-review-screen`
- **PR / Issue:** none
- **Requested by:** required by `feat/ui-reason-labels` (46); the list response has codes only
- **Related milestone:** Stage 9 (roadmap Phase H)
- **Why it's not in the spec:** Branch 46 builds sentences from the match details in both list and detail, but branch 39's list returns no details.
- **What changed:**
  - `frontend/src/format.ts` - `reasonSentences` falls back to one plain sentence per code ("A price is above the PO"); the detail page passes the details for exact ones
- **DB / env / dependency changes:** none
- **Status:** active
- **Notes:** Adding `details` to the list response would make the queue exact too, at the cost of a bigger payload.

### "Open original PDF" link on the detail page

- **Timestamp:** 2026-11-05T18:37:59+08:00
- **Commit:** not committed yet (user commits this batch manually; fill in the hash afterwards)
- **Branch:** `feat/stage-9-review-screen`
- **PR / Issue:** none
- **Requested by:** user in chat (stage 8), to use the `GET /invoices/{id}/document` endpoint added then; branch 47 points to that note
- **Related milestone:** Stage 9 (roadmap Phase H)
- **Why it's not in the spec:** The endpoint itself is unspecced, so the link to it is too.
- **What changed:**
  - `frontend/src/Detail.tsx` - a link in the header opening the PDF in a new tab
- **DB / env / dependency changes:** none
- **Status:** active
- **Notes:** none

### Queue and detail fall back to the audit trail for reason codes

- **Timestamp:** 2026-11-05T18:22:02+08:00
- **Commit:** not committed yet (user commits this batch manually; fill in the hash afterwards)
- **Branch:** `feat/stage-8-review-api`
- **PR / Issue:** none
- **Requested by:** user in chat, settling the unknown-vendor gap left by stage 5 for branches 39 and 40
- **Related milestone:** Stage 8 (roadmap Phase G)
- **Why it's not in the spec:** Branch 39 says reason codes come from the latest match result only, but unknown-vendor, duplicate and unreadable invoices never get one.
- **What changed:**
  - `backend/app/review.py` - `_reason_codes`: latest match result's codes, else the latest `reason_code` in the invoice's audit rows
- **DB / env / dependency changes:** none
- **Status:** active
- **Notes:** none

### `decisions.reason` column for rejections

- **Timestamp:** 2026-11-05T18:22:02+08:00
- **Commit:** not committed yet (user commits this batch manually; fill in the hash afterwards)
- **Branch:** `feat/stage-8-review-api`
- **PR / Issue:** none
- **Requested by:** user in chat; required by `feat/api-approve-reject` (branch 41), whose reject call takes a `reason`
- **Related milestone:** Stage 8 (roadmap Phase G)
- **Why it's not in the spec:** Branch 15 gave `decisions` a `note` but nowhere to keep a reject reason.
- **What changed:**
  - `backend/migrations/versions/0005_decision_reason.py` - nullable `reason` text column
  - `backend/app/models.py` - `Decision.reason`
- **DB / env / dependency changes:** migration `0005`
- **Status:** active
- **Notes:** Free text, not a `ReasonCode`. Also stored in the `decided` audit row.

### `GET /invoices/{id}/document` serves the original PDF

- **Timestamp:** 2026-11-05T18:22:02+08:00
- **Commit:** not committed yet (user commits this batch manually; fill in the hash afterwards)
- **Branch:** `feat/stage-8-review-api`
- **PR / Issue:** none
- **Requested by:** user in chat, settling the spec gap in `feat/api-invoice-detail` (branch 40)
- **Related milestone:** Stage 8 (roadmap Phase G)
- **Why it's not in the spec:** No branch serves the PDF, so a clerk couldn't check a suspected misread against the source.
- **What changed:**
  - `backend/app/review.py` - `invoice_document` reads the file through `Storage`
  - `backend/app/main.py` - the endpoint, `application/pdf`, behind `localhost_only`
- **DB / env / dependency changes:** none
- **Status:** active
- **Notes:** Branch 56 must put it behind the same role check as the detail endpoint.

### n8n runs in the dev compose behind an `email` profile

- **Timestamp:** 2026-11-05T18:05:25+08:00
- **Commit:** not committed yet (user commits this batch manually; fill in the hash afterwards)
- **Branch:** `feat/stage-7-email-intake`
- **PR / Issue:** none
- **Requested by:** user in chat, settling the "where n8n runs" gap in `feat/n8n-email-workflow` (branch 38)
- **Related milestone:** Stage 7 (roadmap Phase F)
- **Why it's not in the spec:** n8n is in neither the dev compose (02) nor the prod compose (69).
- **What changed:**
  - `docker-compose.dev.yml` - `n8n` service (`n8nio/n8n:1.88.0`), profile `email`, 127.0.0.1:5678, `n8n_data` volume, `./n8n` mounted at `/workflows`, `host.docker.internal` mapped to the host
  - `n8n/README.md` - setup: secret, start, import, credentials, activate
- **DB / env / dependency changes:** new `INGEST_EMAIL_SECRET` env var (spec'd by branch 37); new Docker volume `n8n_data`
- **Status:** active
- **Notes:** Prod compose (69) still needs its own n8n service. The email subject is accepted by `/ingest/email` but not stored (no column), also decided in chat.

### Invoices waiting over 5 days move to exception

- **Timestamp:** 2026-11-05T17:37:43+08:00
- **Commit:** not committed yet (user commits this batch manually; fill in the hash afterwards)
- **Branch:** `feat/stage-6-matching-wired`
- **PR / Issue:** none
- **Requested by:** user in chat, settling the "flagging" gap in `feat/sweeper` (branch 36)
- **Related milestone:** Stage 6 (roadmap Phase E)
- **Why it's not in the spec:** The spec says "flags" with no column, status or screen.
- **What changed:**
  - `backend/app/sweeper.py` - `awaiting_receipt → exception` with `NO_RECEIPT` and `waiting_since` in the audit row
- **DB / env / dependency changes:** none
- **Status:** active
- **Notes:** A receipt imported after this doesn't re-match the invoice; a reviewer approves it.

### Sweeper re-queues a stuck invoice at most 3 times

- **Timestamp:** 2026-11-05T17:37:43+08:00
- **Commit:** not committed yet (user commits this batch manually; fill in the hash afterwards)
- **Branch:** `feat/stage-6-matching-wired`
- **PR / Issue:** none
- **Requested by:** user in chat, settling the retry-limit gap in `feat/sweeper` (branch 36)
- **Related milestone:** Stage 6 (roadmap Phase E)
- **Why it's not in the spec:** No cap was set, so a PDF that crashes the worker would loop and cost an LLM call every 10 minutes.
- **What changed:**
  - `backend/app/sweeper.py` - `MAX_REQUEUES = 3`, counted from audit rows; the 4th time ends in `extraction_failed` with `error: stuck_in_processing`
- **DB / env / dependency changes:** none
- **Status:** active
- **Notes:** none

### `match_invoice` returns per-line details

- **Timestamp:** 2026-11-05T17:37:43+08:00
- **Commit:** not committed yet (user commits this batch manually; fill in the hash afterwards)
- **Branch:** `feat/stage-6-matching-wired`
- **PR / Issue:** none
- **Requested by:** required by `feat/match-job` (branch 34), which stores line, expected and actual per reason
- **Related milestone:** Stage 6 (roadmap Phase E)
- **Why it's not in the spec:** Branch 09 has the pure function return only outcome and reason codes, so the details had nowhere to come from.
- **What changed:**
  - `backend/app/domain.py` - `MatchDetail` (reason code, SKU, expected, actual); `MatchResult.details`
  - `backend/app/matching.py` - `price_details`, `quantity_details`, `total_details`; the `check_*` functions keep their signatures
- **DB / env / dependency changes:** none (`match_results.details` already existed)
- **Status:** active
- **Notes:** The line is identified by SKU, since quantities are summed per SKU.

### Unknown vendors go to the exception queue

- **Timestamp:** 2026-11-05T14:21:07+08:00
- **Commit:** not committed yet (user commits this batch manually; fill in the hash afterwards)
- **Branch:** `feat/stage-5-ingestion`
- **PR / Issue:** none
- **Requested by:** required by `feat/duplicate-guard` (branch 31), settling its gap
- **Related milestone:** Stage 5 (roadmap Phase D)
- **Why it's not in the spec:** The spec names `VENDOR_UNKNOWN` but no status for it.
- **What changed:**
  - `backend/app/extraction_job.py` - `extracted → exception` with `VENDOR_UNKNOWN` and the vendor name as read in the audit row
- **DB / env / dependency changes:** none
- **Status:** active
- **Notes:** See "Ingestion (stage 5)" in the architecture spec's decision log, including what branches 34, 39 and 40 must do about it.

### `read_pdf_text` also takes bytes

- **Timestamp:** 2026-11-05T14:21:07+08:00
- **Commit:** not committed yet (user commits this batch manually; fill in the hash afterwards)
- **Branch:** `feat/stage-5-ingestion`
- **PR / Issue:** none
- **Requested by:** required by `feat/extraction-job` (branch 30)
- **Related milestone:** Stage 5 (roadmap Phase D)
- **Why it's not in the spec:** Branch 19 specs `read_pdf_text(path)`, but files come back from `Storage` as bytes, and a path would tie the job to disk storage.
- **What changed:**
  - `backend/app/pdf_text.py` - accepts `Path | bytes`
- **DB / env / dependency changes:** none
- **Status:** active
- **Notes:** Path callers (accuracy report, tests) are unchanged.

### Worker Docker image and storage location

- **Timestamp:** 2026-11-05T14:21:07+08:00
- **Commit:** not committed yet (user commits this batch manually; fill in the hash afterwards)
- **Branch:** `feat/stage-5-ingestion`
- **PR / Issue:** none
- **Requested by:** required by `feat/arq-worker-skeleton` (branch 28) and `feat/storage-interface` (branch 26)
- **Related milestone:** Stage 5 (roadmap Phase D)
- **Why it's not in the spec:** The worker must run in compose, which needs an image, and the API and worker must find the same files.
- **What changed:**
  - `backend/Dockerfile`, `backend/.dockerignore` - uv on Python 3.13 with `tesseract-ocr` for the OCR fallback
  - `docker-compose.dev.yml` - `worker` service with `backend/` mounted and the database and Redis pointed at their services
  - `backend/app/config.py` - `storage_dir`, default `storage` (so `backend/storage/`, now in `.gitignore`)
- **DB / env / dependency changes:** new env var `STORAGE_DIR` (optional); new packages `arq`, `python-multipart`
- **Status:** active
- **Notes:** The API runs on the host and the worker in compose. They share files only because both start in `backend/`. Branch 69 can reuse the image.

### Second LLM adapter and refusal fallback

- **Timestamp:** 2026-10-31T11:46:18+08:00
- **Commit:** not committed yet (user commits this batch manually; fill in the hash afterwards)
- **Branch:** `feat/stage-4-reading-documents`
- **PR / Issue:** none
- **Requested by:** required by `feat/accuracy-report` (branch 25), settling the gap in that branch
- **Related milestone:** Stage 4 (roadmap Phase C)
- **Why it's not in the spec:** Branch 22 asks for one provider, but branch 25 picks a provider from the numbers, which takes at least two.
- **What changed:**
  - `backend/app/llm_extractor.py` - `OpenAIExtractor` alongside `AnthropicExtractor`
  - `backend/app/llm_extractor.py` - Anthropic requests set `fallbacks: "default"`, so a refused request is retried on another Anthropic model
  - `backend/app/config.py` - `anthropic_model`, `openai_model`
- **DB / env / dependency changes:** new packages `anthropic`, `openai`; new env vars `ANTHROPIC_MODEL`, `OPENAI_MODEL`
- **Status:** reverted
- **Notes:** `OPENAI_MODEL` has no default, so the model is chosen on purpose rather than guessed. Remove the losing adapter once the provider is chosen. Reverted 2026-12-07 on `feat/openrouter-extractor`: both adapters replaced by one OpenRouter adapter (see the entry at the top).

### PII stripping also inside the LLM adapter, and for labelled numbers

- **Timestamp:** 2026-10-31T11:46:18+08:00
- **Commit:** not committed yet (user commits this batch manually; fill in the hash afterwards)
- **Branch:** `feat/stage-4-reading-documents`
- **PR / Issue:** none
- **Requested by:** required by `feat/pii-strip` (branch 21), after the OCR spike
- **Related milestone:** Stage 4 (roadmap Phase C)
- **Why it's not in the spec:** The spec lists `+63` and `09xx` formats and places stripping in branch 30's job. OCR damages those formats, and the adapter is the one place all outgoing text passes through.
- **What changed:**
  - `backend/app/pii.py` - any number after a label like `Tel:` is removed, as are `(02)` style landlines
  - `backend/app/llm_extractor.py` - strips before every call, whoever the caller is
- **DB / env / dependency changes:** none
- **Status:** active
- **Notes:** Stripping twice is harmless, so branch 30 can still call it. Unlabelled landlines like `082 221 1234` are kept, because they can't be told apart from other numbers.

### Extra extraction validation rules

- **Timestamp:** 2026-10-31T11:46:18+08:00
- **Commit:** not committed yet (user commits this batch manually; fill in the hash afterwards)
- **Branch:** `feat/stage-4-reading-documents`
- **PR / Issue:** none
- **Requested by:** required by `feat/extraction-validation` (branch 23), settling its rounding gap
- **Related milestone:** Stage 4 (roadmap Phase C)
- **Why it's not in the spec:** The spec lists two sums and leaves rounding open. An invoice with no lines would otherwise pass as 0 = 0.
- **What changed:**
  - `backend/app/extraction_validation.py` - ₱0.01 rounding allowance; rejects no lines, a blank invoice number or vendor, and negative values
  - `backend/app/extraction_validation.py` - `failures` holds field and rule names only, so it is safe to log
- **DB / env / dependency changes:** none
- **Status:** active
- **Notes:** Credit notes with negative amounts would be rejected. See the decision log in the architecture spec.

### Decision log section in the architecture spec

- **Timestamp:** 2026-10-31T11:46:18+08:00
- **Commit:** not committed yet (user commits this batch manually; fill in the hash afterwards)
- **Branch:** `feat/stage-4-reading-documents`
- **PR / Issue:** none
- **Requested by:** required by `feat/accuracy-report` (branch 25), settling the gap in that branch
- **Related milestone:** Stage 4 (roadmap Phase C)
- **Why it's not in the spec:** Branch 25 writes to "the spec's decision log", but the spec had no such section.
- **What changed:**
  - `notes/Tumpak Architecture Spec.md` - adds the section, including the roadmap's change list
- **DB / env / dependency changes:** none
- **Status:** active
- **Notes:** The provider entry is open, because no API key was available to produce numbers.

### Accuracy report safety counts and sample contact details

- **Timestamp:** 2026-10-31T11:46:18+08:00
- **Commit:** not committed yet (user commits this batch manually; fill in the hash afterwards)
- **Branch:** `feat/stage-4-reading-documents`
- **PR / Issue:** none
- **Requested by:** required by `feat/accuracy-report` and `feat/sample-invoice-pdfs` (branches 24, 25)
- **Related milestone:** Stage 4 (roadmap Phase C)
- **Why it's not in the spec:** The spec asks only for per-field accuracy from PDFs rendered from fake data.
- **What changed:**
  - `backend/scripts/accuracy_report.py` - also prints rejected invoices and invoices that passed validation but were wrong
  - `backend/scripts/render_samples.py` - each PDF prints a made-up email and phone number, so PII stripping gets tested on realistic text
- **DB / env / dependency changes:** none
- **Status:** active
- **Notes:** Fake data has no contact fields, so the truth JSON files don't include them.

### Tesseract in CI

- **Timestamp:** 2026-10-31T11:46:18+08:00
- **Commit:** not committed yet (user commits this batch manually; fill in the hash afterwards)
- **Branch:** `feat/stage-4-reading-documents`
- **PR / Issue:** none
- **Requested by:** required by `feat/pdf-text-extractor` (branch 19)
- **Related milestone:** Stage 4 (roadmap Phase C)
- **Why it's not in the spec:** Branch 18 notes the need to install it but no task changes the workflow.
- **What changed:**
  - `.github/workflows/ci.yml` - installs `tesseract-ocr`
- **DB / env / dependency changes:** new system package `tesseract-ocr`, needed locally too; new package `pymupdf`
- **Status:** active
- **Notes:** Without Tesseract the OCR tests fail rather than skip, so a missing install is noticed. The production image needs it too (branch 69).

### `make migrate` target

- **Timestamp:** 2026-10-31T11:19:16+08:00
- **Commit:** not committed yet (user commits this batch manually; fill in the hash afterwards)
- **Branch:** `feat/stage-3-database`
- **PR / Issue:** none
- **Requested by:** required by `feat/db-seed-script` (branch 17)
- **Related milestone:** Stage 3 (roadmap Phase B)
- **Why it's not in the spec:** Only `make seed` is listed, but it can't run until the tables exist.
- **What changed:**
  - `Makefile` - adds `migrate`; `seed` runs it first
- **DB / env / dependency changes:** none
- **Status:** active
- **Notes:** Settings don't read the root `.env`, so a non-default `POSTGRES_PORT` also needs `DATABASE_URL` exported.

### Seed fills invoice-side rows with stand-in documents

- **Timestamp:** 2026-10-31T11:19:16+08:00
- **Commit:** not committed yet (user commits this batch manually; fill in the hash afterwards)
- **Branch:** `feat/stage-3-database`
- **PR / Issue:** none
- **Requested by:** required by `feat/db-seed-script` (branch 17)
- **Related milestone:** Stage 3 (roadmap Phase B)
- **Why it's not in the spec:** Every invoice needs a source document, but the fake data has no files. The spec also doesn't say which status seeded invoices start in.
- **What changed:**
  - `backend/scripts/seed.py` - one `source = 'seed'` document per invoice, hashed from the invoice number; invoices start as `extracted`, the status branch 34 picks up; re-seeding keeps the current status
- **DB / env / dependency changes:** none
- **Status:** active
- **Notes:** Users, match results, decisions and audit rows are not seeded, per branch 17's gap. Users come from the CLI in branch 55.

### Audit log tenant and entity columns

- **Timestamp:** 2026-10-31T11:19:16+08:00
- **Commit:** not committed yet (user commits this batch manually; fill in the hash afterwards)
- **Branch:** `feat/stage-3-database`
- **PR / Issue:** none
- **Requested by:** required by `feat/audit-writer` (branch 16)
- **Related milestone:** Stage 3 (roadmap Phase B)
- **Why it's not in the spec:** `write_audit` takes `entity` but no `invoice_id`, and no columns are listed for `audit_log`. Append-only rows can't be backfilled, so `tenant_id` has to exist from the first row.
- **What changed:**
  - `backend/app/audit.py` - takes `tenant_id` from the entity, and `invoice_id` from the entity if it is an invoice, otherwise from its `invoice_id` attribute
  - `backend/app/models.py` - `tenant_id` on `audit_log`, `match_results` and `decisions`; `entity_type` and `entity_id` on `audit_log`
- **DB / env / dependency changes:** migration `0004`
- **Status:** active
- **Notes:** The entity must have a `tenant_id`, so line tables and `tenants` can't be audited directly. The trigger covers update and delete as specified; `TRUNCATE` is not blocked.

### Invoice columns and duplicate handling for later branches

- **Timestamp:** 2026-10-31T11:19:16+08:00
- **Commit:** not committed yet (user commits this batch manually; fill in the hash afterwards)
- **Branch:** `feat/stage-3-database`
- **PR / Issue:** none
- **Requested by:** required by branches 31, 34 and 36, settling the gaps in branch 14
- **Related milestone:** Stage 3 (roadmap Phase B)
- **Why it's not in the spec:** Branch 14 lists these as open gaps. The header fields are needed to store the domain `Invoice`.
- **What changed:**
  - `backend/app/models.py` - `duplicate_of_id`, `po_number`, `status_changed_at`, `invoice_date`, `subtotal`, `tax`, `total`
  - `backend/app/models.py` - the partial unique index also excludes `status = 'duplicate'`, so a duplicate row keeps what was read
- **DB / env / dependency changes:** migration `0003`
- **Status:** active
- **Notes:** A row must become `duplicate` in the same write that sets its vendor and number, or the index rejects it.

### Receipt number and extra uniqueness rules

- **Timestamp:** 2026-10-31T11:19:16+08:00
- **Commit:** not committed yet (user commits this batch manually; fill in the hash afterwards)
- **Branch:** `feat/stage-3-database`
- **PR / Issue:** none
- **Requested by:** required by `feat/db-seed-script` (branch 17) and `feat/csv-import-receipts` (branch 33)
- **Related milestone:** Stage 3 (roadmap Phase B)
- **Why it's not in the spec:** Only `(tenant_id, po_number)` is listed. Without a receipt key, a repeat import doubles received quantities and over-billed invoices can pass.
- **What changed:**
  - `backend/app/models.py` - `goods_receipts.receipt_number`, unique per tenant
  - `backend/app/models.py` - unique `(po, line_number)`, `(po, sku)`, `(receipt, po_line)`, `(invoice, line_number)`, `(tenant, vendor name)`, tenant name, user email, and one invoice per source document
- **DB / env / dependency changes:** migrations `0001` to `0003`
- **Status:** active
- **Notes:** User email is unique across tenants because `POST /auth/login` (branch 55) has no tenant input.

### SQLAlchemy ORM and psycopg driver

- **Timestamp:** 2026-10-31T11:19:16+08:00
- **Commit:** not committed yet (user commits this batch manually; fill in the hash afterwards)
- **Branch:** `feat/stage-3-database`
- **PR / Issue:** none
- **Requested by:** required by `feat/db-core-tables` (branch 12)
- **Related milestone:** Stage 3 (roadmap Phase B)
- **Why it's not in the spec:** The spec names Alembic and `session` but no ORM or driver.
- **What changed:**
  - `backend/pyproject.toml` - adds `alembic`, `sqlalchemy>=2.1`, `psycopg[binary]`
  - `backend/app/models.py` - ORM models for the 13 entities
  - `backend/app/domain.py` - `InvoiceStatus`, `UserRole`, `DecisionAction`
- **DB / env / dependency changes:** three new packages; no env changes
- **Status:** active
- **Notes:** SQLAlchemy 2.1 maps `postgresql://` to psycopg 3, so `DATABASE_URL` stays as is. Tests now need Postgres running and use a separate `tumpak_test` database.

### Total check compares the pre-tax subtotal

- **Timestamp:** 2026-10-31T10:51:57+08:00
- **Commit:** not committed yet (user commits this batch manually; fill in the hash afterwards)
- **Branch:** `feat/stage-2-match-engine`
- **PR / Issue:** none
- **Requested by:** required by `feat/match-total-check` (branch 08)
- **Related milestone:** Stage 2 (roadmap Phase A)
- **Why it's not in the spec:** The task says "invoice total", but the matched total excludes tax, so every invoice with 12% VAT would fail. Branch 08 leaves this as an open gap.
- **What changed:**
  - `backend/app/matching.py` - `check_total` compares `invoice.subtotal` with the matched total
- **DB / env / dependency changes:** none
- **Status:** active
- **Notes:** The tax amount itself isn't checked against anything, so an inflated tax line would pass.
