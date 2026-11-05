# n8n email intake

`email-intake.json` watches a test inbox over IMAP, keeps PDF attachments only, and POSTs each one
to `POST /ingest/email`. All the logic stays in the backend; n8n only carries files in.

The exported JSON has no credentials. You add two in n8n after importing.

## Run it

1. Set `INGEST_EMAIL_SECRET` in `.env` to a long random string, then start the API
   (`cd backend && uv run uvicorn app.main:app`).
2. Start n8n: `docker compose -f docker-compose.dev.yml --profile email up -d n8n`
3. Import the workflow:
   `docker compose -f docker-compose.dev.yml exec n8n n8n import:workflow --input=/workflows/email-intake.json`
4. Open http://localhost:5678 and create two credentials:
   - **IMAP** for the test inbox (Gmail needs an app password), on the `Test inbox` node.
   - **Header Auth** with name `X-Ingest-Secret` and the value from `.env`, on the `POST /ingest/email` node.
5. Activate the workflow and email a PDF to the test inbox. An invoice row appears with
   `source = 'email'` and the sender.

## Notes

- On Linux, `host.docker.internal` reaches the host's bridge address, so start the API with
  `--host 0.0.0.0` for n8n to see it. Docker Desktop (Windows, macOS) works with the default.
- Before committing a re-export, check it has no `credentials` blocks with secrets in them.
- The shared secret is replaced by an API key in branch 58.
