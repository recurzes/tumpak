# n8n email intake

`email-intake.json` watches a test inbox over IMAP, keeps PDF attachments only, and POSTs each one
to `POST /ingest/email`. All the logic stays in the backend; n8n only carries files in.

The exported JSON has no credentials. You add two in n8n after importing.

## Run it

1. Start the API (`cd backend && uv run uvicorn app.main:app`), log in as an admin and create an
   API key. The key is shown once; it belongs to the admin's tenant, so emailed invoices land there.

   ```sh
   TOKEN=$(curl -s localhost:8000/auth/login -H 'Content-Type: application/json'      -d '{"email": "admin@example.com", "password": "..."}' | jq -r .access_token)
   curl -s localhost:8000/admin/api-keys -H "Authorization: Bearer $TOKEN"      -H 'Content-Type: application/json' -d '{"name": "n8n"}'
   ```
2. Start n8n: `docker compose -f docker-compose.dev.yml --profile email up -d n8n`
3. Import the workflow:
   `docker compose -f docker-compose.dev.yml exec n8n n8n import:workflow --input=/workflows/email-intake.json`
4. Open http://localhost:5678 and create two credentials:
   - **IMAP** for the test inbox (Gmail needs an app password), on the `Test inbox` node.
   - **Header Auth** with name `X-API-Key` and the key from step 1, on the `POST /ingest/email` node.
5. Activate the workflow and email a PDF to the test inbox. An invoice row appears with
   `source = 'email'` and the sender.

## Notes

- On Linux, `host.docker.internal` reaches the host's bridge address, so start the API with
  `--host 0.0.0.0` for n8n to see it. Docker Desktop (Windows, macOS) works with the default.
- Before committing a re-export, check it has no `credentials` blocks with secrets in them.
- Keys can't be revoked from the API yet. To revoke one, delete its row from `api_keys`.
