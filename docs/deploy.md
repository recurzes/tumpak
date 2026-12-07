# Deploy

The production stack is `docker-compose.prod.yml`: Redis, a one-shot `migrate`, the API, the
worker, and `web` (nginx serving the built review screen and proxying `/api` to the API). The
database is a Neon Postgres project outside the stack, reached through `DATABASE_URL`. Only `web` is
published, on the VM's `127.0.0.1:${WEB_PORT}` (default 8080). The cloudflared tunnel is the only
way in from the internet.

## Set up the Neon database (once)

1. At console.neon.tech, create a project:
   - **Postgres version 17.** The backup scripts use a Postgres 17 client, which can't dump a newer
     server.
   - **Region nearest the VM** (e.g. AWS Singapore for an Oracle VM in Asia). Each page runs several
     queries, so a distant database slows every page.
2. Open **Connect**, keep the default branch and database (`neondb`), and turn **Connection
   pooling off**. Copy the string. It looks like:

   ```
   postgresql://neondb_owner:<password>@ep-xxx.ap-southeast-1.aws.neon.tech/neondb?sslmode=require&channel_binding=require
   ```

   Use the direct string, not the `-pooler` one. The app opens only a few connections, and
   migrations run more safely without the pooler in between.
3. That string is `DATABASE_URL`. Treat it like a password. Don't create tables by hand: `migrate`
   builds the schema on the first deploy.
4. Optional: make a second Neon branch (e.g. `dev`) for trying the stack locally, so tests never
   touch production data.

Neon's free plan suspends the database after a few minutes idle. The first request after that waits
a moment while it wakes. The API and worker re-check pooled connections (`pool_pre_ping`), so a
suspend doesn't cause errors.

Neon holds every invoice, PO and decision, so it's a third party like the LLM provider and Sentry.
Tell the client's owner before real documents go in.

## Run the production stack on your own machine first

```sh
cp .env.prod.example .env.prod      # fill in DATABASE_URL (a Neon dev branch) and JWT_SECRET
docker compose -f docker-compose.prod.yml --env-file .env.prod up -d --build --wait
curl http://127.0.0.1:8080/healthz  # {"status":"ok"}
```

`--wait` returns once every service's health check passes. Open http://127.0.0.1:8080 and log in
with a user made as in "First login" below.

## Deploy through Dokploy (Oracle VM)

1. In Dokploy, create a project, then **Create Service → Compose**.
2. Source: this Git repository and branch. Compose path: `./docker-compose.prod.yml`.
3. **Environment** tab: paste the variables from `.env.prod.example` with real values, including
   Neon's `DATABASE_URL`. Dokploy writes them to a `.env` file next to the compose file, which
   compose reads for `${...}`.
4. **Deploy.** Every deploy rebuilds the images and runs `migrate` (`alembic upgrade head`) against
   Neon before the API and worker start. If a migration fails, the API isn't started; read the
   `migrate` logs. A connection error there usually means a wrong `DATABASE_URL`.
5. On the VM: `curl http://127.0.0.1:8080/healthz` returns `{"status":"ok"}`.

The VM is likely ARM (Ampere). Every image used builds or pulls for ARM, so nothing changes.

## Public access through cloudflared

Add an ingress rule to the tunnel's config on the VM (or a Public Hostname in the Zero Trust
dashboard) pointing your hostname at the web container:

```yaml
ingress:
  - hostname: tumpak.example.com
    service: http://localhost:8080
  - service: http_status:404
```

Restart cloudflared, then from anywhere:

```sh
curl -i https://tumpak.example.com/healthz   # HTTP/2 200
```

That's branch 70's done check. The review screen is at `https://tumpak.example.com/`, the API at
`https://tumpak.example.com/api/...`.

## First login

Commands run inside the API container. Find the compose project name Dokploy uses (the
`appName` in the service's General tab, also the prefix of `docker ps` names):

```sh
cd /etc/dokploy/compose/<appName>/code
alias tumpak='docker compose -p <appName> -f docker-compose.prod.yml'
tumpak exec api uv run --frozen --no-dev python -m scripts.create_user you@example.com --role admin --tenant "Client Name"
tumpak exec api uv run --frozen --no-dev python -m scripts.add_vendors --tenant "Client Name" "Vendor One" "Vendor Two"
```

POs and receipts go in through `POST /api/admin/imports/purchase-orders` and `/receipts`
(`docs/csv-formats.md`), with an admin's token.

## The live 50-invoice check (branch 72)

Runs the 50 fake invoices through the live site and checks each ends as planted: 42 approved,
7 exceptions with the planted reason, 1 awaiting a receipt (`NO_RECEIPT`).

1. Set `EXTRACTOR` to `openrouter` (with its key and model) and redeploy. The fake extractor reads
   every PDF as the same invoice, so the check can't pass on it. About 50 LLM calls per first run.
2. Make a tenant kept only for this test, with the fake vendors:

   ```sh
   tumpak exec api uv run --frozen --no-dev python -m scripts.create_user e2e@example.com --role admin --tenant "E2E"
   tumpak exec api uv run --frozen --no-dev python -m scripts.add_vendors --tenant "E2E" \
     "Bagong Araw Trading" "Silangan Hardware Supply" "Tatlong Bituin Packaging" \
     "Dagat Pacific Foods" "Kawayan Office Depot"
   ```
3. From your machine, in `backend/`:

   ```sh
   E2E_PASSWORD=... uv run python -m scripts.e2e_batch https://tumpak.example.com/api e2e@example.com
   ```

The script imports the POs and receipts, renders and uploads the 50 PDFs, waits (up to 20 minutes)
and prints one row per invoice. It exits 0 only if all 50 are right. The check is strict: a
misread invoice fails the run, and its row shows what it ended as.

Re-running in the same tenant is safe while nobody approves or rejects its invoices: uploads of the
same file return the same invoice. To start over, use a new tenant name.

## Email intake on the live system (n8n)

n8n runs only when asked: add `COMPOSE_PROFILES=email` to the environment (Dokploy's
Environment tab, or `.env.prod` locally) and redeploy. Its UI is only on the VM's
`127.0.0.1:5678`; reach it from your machine with an SSH tunnel:

```sh
ssh -L 5678:127.0.0.1:5678 you@your-vm    # then open http://localhost:5678
```

Then follow `n8n/README.md` from step 3, with two changes: run the import with
`tumpak exec n8n ...`, and in the `POST /ingest/email` node set the URL to
`http://api:8000/ingest/email` (the API's name inside the stack).

## Updating

Push to the branch Dokploy watches and press Deploy (or turn on auto-deploy). Volumes
(`pdfs`, `redis_data`, `n8n_data`) survive redeploys, and the database lives on Neon. Back up the
database and the PDFs as in `docs/backups.md`.
