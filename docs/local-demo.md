# Run Tumpak locally and demo it

This guide runs the whole system on one machine with a real LLM extractor, fills it with the
50-invoice test batch and walks through a ~3-minute demo. Commands are PowerShell. For bash, write
`VAR=value command` instead of `$env:VAR = "value"`. For the live-site demo, see `docs/demo-script.md`.

## 1. What you need

- Docker Desktop, running
- [uv](https://docs.astral.sh/uv/) (it installs Python 3.13 for you)
- Node 24
- `make` (optional: every Makefile target is one line you can run by hand)
- An Anthropic API key, or an OpenAI key and model name. The batch makes about 50 LLM calls.
- Optional: Tesseract on the PATH, needed only for the OCR tests outside Docker
  (`winget install UB-Mannheim.TesseractOCR`). The worker container already has it.

## 2. Environment variables

There are two places, because the processes read their settings differently:

| Process | Runs where | Reads settings from |
|---|---|---|
| Postgres, Redis, worker | Docker (`docker-compose.dev.yml`) | `.env` in the repo root |
| API (uvicorn), scripts, tests | your shell, in `backend/` | the shell environment only, never `.env` |

### `.env` (copy of `.env.example`; `make up` creates it if it's missing)

| Variable | Set it to | Why |
|---|---|---|
| `EXTRACTOR` | `anthropic` (or `openai`) | The worker reads invoices with this. `fake` reads every PDF as the same invoice. |
| `ANTHROPIC_API_KEY` | your key | Required for `anthropic` |
| `ANTHROPIC_MODEL` | `claude-opus-5-5` (default) | The model the worker calls |
| `OPENAI_API_KEY` / `OPENAI_MODEL` | key and model | Only for `EXTRACTOR=openai` |
| `LLM_INPUT_USD_PER_MTOK` / `LLM_OUTPUT_USD_PER_MTOK` | the model's prices from the provider's price page | Leave them empty and the metrics show cost as n/a |
| `POSTGRES_PORT` | `5432`, or a free port | Change it if another Postgres already uses 5432 (see Troubleshooting) |
| `JWT_SECRET`, `SENTRY_DSN` | leave empty | The worker doesn't need them |

The worker reads `.env` only when its container is created. After editing `.env`, recreate it:

```powershell
docker compose -f docker-compose.dev.yml up -d --force-recreate worker
```

`docker compose restart` does **not** pick up the change.

### Shell variables for the API and scripts

Set these in every terminal you run backend commands from:

```powershell
cd backend
$env:JWT_SECRET   = "dev-secret-change-me"   # any string locally; without it, login returns 503
$env:DATABASE_URL = "postgresql://tumpak:tumpak@127.0.0.1:5432/tumpak"   # 127.0.0.1, not localhost
$env:REDIS_URL    = "redis://127.0.0.1:6379/0"
```

`localhost` can stall on IPv6 on Windows, so use `127.0.0.1`. If you changed `POSTGRES_PORT`, use the
same port in `DATABASE_URL`.

## 3. Start the backend

From the repo root:

```powershell
make up        # creates .env if missing; starts Postgres, Redis and the worker, waits until healthy
```

Without `make`: `Copy-Item .env.example .env` (first time only), then
`docker compose -f docker-compose.dev.yml up -d --wait`.

Then in `backend/`, with the shell variables from section 2 set:

```powershell
uv sync                                       # first time only
uv run alembic upgrade head                   # same as `make migrate`
uv run uvicorn app.main:app --reload          # API on http://127.0.0.1:8000
```

Check it from another terminal: `curl http://127.0.0.1:8000/healthz` returns `{"status":"ok"}`.

## 4. Start the review screen

In a second terminal:

```powershell
cd frontend
npm install     # first time only
npm run dev     # http://localhost:5173
```

The dev server proxies `/api` to the API on port 8000, so `frontend/.env` isn't needed.

## 5. Load the test data

The test data is the deterministic fake dataset in `data/fake/`: 5 vendors, 50 purchase orders with
receipts, and 50 invoices. 8 of the invoices have planted problems. `scripts/e2e_batch.py` imports the
POs and receipts, renders the 50 invoices as PDFs (every 3rd one a fake scan), uploads them through
the API, waits for the worker, and checks each result.

Use a tenant that holds only this test. Not the seeded "Demo Tenant": it already has invoices with
the same numbers, so they'd come out as duplicates. In `backend/`, with the shell variables set:

```powershell
uv run python -m scripts.create_user e2e@example.com --role admin --tenant "E2E"   # asks for a password (8+ chars)
uv run python -m scripts.add_vendors --tenant "E2E" "Bagong Araw Trading" "Silangan Hardware Supply" "Tatlong Bituin Packaging" "Dagat Pacific Foods" "Kawayan Office Depot"

$env:E2E_PASSWORD = "the password you just chose"
uv run python -m scripts.e2e_batch http://127.0.0.1:8000 e2e@example.com
```

The URL has no `/api`, because the API answers at the root. `/api` is only the frontend's proxy prefix.

The script prints the import results, `Uploaded 50 PDFs`, a countdown of invoices still in flight,
then one row per invoice. Success ends with `50/50 invoices ended as planted.`: 42 approved, 7
exceptions with their planted reason, 1 awaiting a receipt (`NO_RECEIPT`). It waits up to 20 minutes.
Re-running it in the same tenant is safe until someone approves or rejects one of its invoices. To
start over, use a new tenant name.

Log in to http://localhost:5173 as `e2e@example.com` to see the results.

Optional extras that make no LLM calls:

- `uv run python -m scripts.match_report`: runs the matcher over the fake data in memory and shows
  that every planted error is caught. No database or LLM needed.
- `make seed`: loads the same dataset straight into "Demo Tenant" as `extracted` invoices. They are
  never matched or shown as approved, so it's less useful for a demo than the batch.

## 6. Run the tests

```powershell
cd backend
uv run pytest                                          # needs Postgres up; each DB test gets a fresh tumpak_test database
uv run ruff check .; uv run ruff format --check .
cd ../frontend
npm test
```

Without Tesseract installed, exactly 4 backend tests fail with `FileNotFoundError` for `tesseract`
(3 in `test_pdf_text.py`, 1 in `test_samples_and_accuracy.py`). Everything else should pass (302 at
the time of writing).

## 7. Demo shot list (~3 minutes)

Before recording: everything from sections 3–5 is running, the batch has passed, and the browser
is logged in as `e2e@example.com` on the queue. Keep a terminal open in `backend/` with the shell
variables set.

| Time | Show | Say |
|---|---|---|
| 0:00–0:20 | The queue, Exceptions tab | "A distributor's AP clerk types in every supplier invoice and hunts for the PO and the delivery receipt. Tumpak does the matching." |
| 0:20–0:50 | The terminal output of the batch run (record it earlier, or show the final table) | "Fifty invoices, real PDFs, a third of them scans. Each is read with OCR where needed, an LLM pulls out the fields, and plain code does the match. 50 out of 50 ended exactly as planted." |
| 0:50–1:15 | Approved tab → open one → its audit trail | "This one matched its PO and receipt within tolerance, 2% on price and 1% on total, so nobody touched it. The audit trail says who decided: the system, and why." |
| 1:15–2:05 | Exceptions tab → open a price-over one → point at the highlighted cell and the sentence → Reject or Approve with a note | "This one didn't match. The clerk gets a sentence, not an error code, with the invoice beside the PO and receipts. The decision takes seconds and is recorded with their name." |
| 2:05–2:25 | Upload `data/sample_invoices/INV-0001.pdf` with the Upload button | "Same PDF sent twice? It's deduped by file hash: 'Already received as…', and nothing gets paid twice." |
| 2:25–2:50 | Terminal: `uv run python -m scripts.metrics_report --tenant "E2E"` | "Straight-through rate, exception rate, cost per invoice and time to approval, measured, beside the client's own estimates." |
| 2:50–3:00 | Back to the queue | "Clean invoices approve themselves, the odd ones get a reason, and every decision has a paper trail." |

Before quoting any industry cost figure out loud, read "Cost figures: check before quoting" in
`docs/demo-script.md`. The "before" numbers in `backend/metrics_before.toml` are the client's
estimates, so call them that.

Optional: email intake through n8n (`n8n/README.md`) needs an IMAP test inbox. Leave it out of a short
video unless it's already set up.

## 8. Troubleshooting

| Symptom | Cause and fix |
|---|---|
| `make up`: `Bind for 0.0.0.0:5432 failed: port is already allocated` | Another Postgres (often another project's container) holds 5432. Set `POSTGRES_PORT=5433` in `.env` (or `$env:POSTGRES_PORT = "5433"` before `make up`) and use port 5433 in `DATABASE_URL`. |
| Migrations: `password authentication failed for user "tumpak"` | You're talking to that other Postgres. Same fix as above. |
| Login returns 503 | `JWT_SECRET` isn't set in the shell that runs uvicorn. |
| Invoices stay "queued" | The worker isn't running, or it was started before you edited `.env`. Check `docker compose -f docker-compose.dev.yml logs worker` and recreate it (section 2). |
| Uploads all end as Duplicate | The worker is still on `EXTRACTOR=fake`. Fix `.env` and recreate the worker. |
| DB tests or scripts hang | Use `127.0.0.1` instead of `localhost` in `DATABASE_URL` and `REDIS_URL`. |
| Screen shows "API unreachable" or "Can't reach the server" | uvicorn isn't running on port 8000. |
| Start completely fresh | `docker compose -f docker-compose.dev.yml down -v` deletes **all** local data, then go back to section 3. Uploaded PDFs live in `backend/storage/`. |
