# Tumpak

Tumpak is a three-way invoice match engine: it reads supplier invoices, checks them against what was ordered and what actually arrived, auto-approves the clean ones, and sends the rest to a person with the reason attached.

It's built for the accounts payable team of a Philippine distributor. Invoices arrive by email or upload, and purchase orders and goods receipts come in as CSV files.

## How it works

```
 email ─► n8n ─┐                                  ┌─► approved (no human touch)
               ├─► API ─► queue ─► worker ─► match┤
 upload ───────┘    │       (Redis)   │           └─► exception queue ─► reviewer approves/rejects
                    │                 │
                    ▼                 ▼
                Postgres ◄──── PDF → text (pymupdf, Tesseract OCR) → LLM → validated fields
             (+ audit log)
 PO / receipt CSVs ─► API ─► Postgres
```

1. **Intake.** A PDF arrives by upload or email (n8n forwards attachments to `POST /ingest/email`). It's stored, deduped by file hash, and queued.
2. **Extract.** The worker reads the PDF's text (OCR for scanned pages), strips emails and phone numbers, and asks an LLM for the invoice fields as JSON. The fields are validated and their sums cross-checked.
3. **Match.** Plain, tested code, never the LLM, compares the invoice to its PO and receipts. Prices must be within 2% and the total within 1%, and nothing can be billed beyond what was received.
4. **Decide.** A clean match is approved automatically. Anything else goes to the exception queue with reason codes such as `PRICE_OVER_TOLERANCE` or `NO_RECEIPT`.
5. **Review.** A clerk sees the invoice beside its PO and receipts, with the out-of-tolerance cells marked, and approves or rejects it.
6. **Record.** Every status change and decision writes an append-only audit row.

Stack: Python 3.13, FastAPI, SQLAlchemy 2 + Alembic, Postgres 17, ARQ on Redis, React (Vite, TypeScript), n8n, Docker Compose. Deployed with Dokploy behind a Cloudflare tunnel.

## Run it locally

You need Docker, [uv](https://docs.astral.sh/uv/), Node 24, and `make` (or run the commands from the `Makefile` by hand). Tesseract is only needed to run the OCR tests outside Docker.

```sh
git clone <this repo> && cd tumpak
make up            # copies .env.example to .env, starts Postgres, Redis and the worker
make seed          # creates the tables and loads 50 fake invoices, POs and receipts
cd backend
uv run python -m scripts.create_user you@example.com --role admin   # asks for a password
JWT_SECRET=dev-secret-change-me uv run uvicorn app.main:app --reload
```

The API reads its settings from the shell, not `.env`. The worker, which does the extracting, reads `.env`.

In a second terminal:

```sh
cd frontend
npm install
npm run dev        # http://localhost:5173
```

Log in, then upload one of the PDFs in `data/sample_invoices/`. With the default `EXTRACTOR=fake`, every PDF reads as the same sample invoice. Set `EXTRACTOR=openrouter`, `OPENROUTER_API_KEY` and `OPENROUTER_MODEL` in `.env` to read them for real.

Other useful commands:

- `make metrics`: straight-through rate, exception rate, cost and time to approval, beside the client's "before" estimates.
- `cd backend && uv run python -m scripts.match_report`: runs the matcher over the 50 fake invoices and shows that every planted error is caught.
- Email intake: see `n8n/README.md`.

To try the production build instead, see "Run the production stack on your own machine first" in `docs/deploy.md`.

## Environment variables

Development uses `.env` (from `.env.example`). Production uses the list in `.env.prod.example`.

| Variable | Default | What |
|---|---|---|
| `DATABASE_URL` | local Postgres | Postgres connection. Production: Neon's direct connection string, required (`docs/deploy.md`). |
| `REDIS_URL` | local Redis | ARQ queue (built by compose in production) |
| `POSTGRES_USER` / `POSTGRES_PASSWORD` / `POSTGRES_DB` | `tumpak` | The local dev Postgres container. |
| `JWT_SECRET` | none | Signs login tokens. Unset means nobody can log in. Required in production. |
| `EXTRACTOR` | `fake` | `fake` or `openrouter`. Anything but fake sends invoice text to OpenRouter. |
| `OPENROUTER_API_KEY` / `OPENROUTER_MODEL` | none | For `EXTRACTOR=openrouter`. The model is an OpenRouter id, e.g. `anthropic/claude-opus-5-5` |
| `LLM_INPUT_USD_PER_MTOK` / `LLM_OUTPUT_USD_PER_MTOK` | none | Token prices for the cost metric. Unset shows cost as n/a. |
| `SENTRY_DSN` | none | Sends errors (no invoice data) to Sentry. Unset means logs only. |
| `CORS_ORIGIN` | none | The review screen's origin when hosted apart from the API (e.g. Cloudflare Pages), no trailing slash. That build then needs `VITE_API_URL` set to the API's public URL. |
| `WEB_PORT` | `8080` | Production only: the host port of the web container, on 127.0.0.1 |

An empty value counts as unset.

## Tests

```sh
make up                                   # tests need Postgres
cd backend && uv run pytest               # each DB test gets a fresh tumpak_test database
uv run ruff check . && uv run ruff format --check .
cd ../frontend && npm test
```

CI (`.github/workflows/ci.yml`) runs ruff and pytest on every push. On Windows, if DB tests hang, use `DATABASE_URL=postgresql://tumpak:tumpak@127.0.0.1:5432/tumpak`.

The end-to-end check runs the 50 fake invoices through a deployed site and checks that each ends as planted: `scripts/e2e_batch.py`, steps in `docs/deploy.md`.

## Deploy

`docker-compose.prod.yml` runs everything: Postgres, Redis, migrations, the API, the worker, nginx serving the review screen, and n8n (opt-in). `docs/deploy.md` covers Dokploy on an Oracle VM, the Cloudflare tunnel, the first login and the live 50-invoice check. `docs/backups.md` covers nightly backups and the restore test.

## More docs

- `docs/csv-formats.md`: PO and receipt CSV columns
- `docs/deploy.md`, `docs/backups.md`: running it in production
- `docs/demo-script.md`: the 3-minute demo
- `docs/local-demo.md`: full local setup with a real extractor, the 50-invoice test batch, and a local demo
- `docs/failure-drills.md`: what breaks and how it recovers
- `notes/codebase-map.md`: where everything is in the code
