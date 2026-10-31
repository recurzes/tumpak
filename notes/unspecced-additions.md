# Unspecced additions

Newest first.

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
