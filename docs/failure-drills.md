# Failure drills

What we broke on purpose, and what happened. Each drill is a test in `backend/tests/test_failure_drills.py`, so it runs in CI and can be repeated any time:

```
cd backend && uv run pytest tests/test_failure_drills.py
```

Last run: 2026-11-09, branch `feat/stage-11-hardening`. All four passed, 10 runs in a row.

## 60 · The worker dies mid-extraction

**What we break:** the worker is killed while it reads an invoice.

**How:** the extractor raises an exception that no `except Exception` catches, so the job stops exactly where a kill would leave it: `processing` committed, no lines, no match. Then:

1. The sweeper runs 11 minutes later and moves the invoice back to `queued`.
2. The re-queued job reads and matches it.
3. The killed job runs again too (arq re-runs a job whose worker died, once its lock expires).

**Result:** passed. One invoice, one set of lines, one match result, and exactly one `extracted` in the audit trail. The audit trail shows the whole story: `processing → queued → processing → extracted → <match outcome>`. The second run changes nothing.

**Recovery time:** up to 15 minutes. An invoice counts as stuck after 10 minutes in `processing`, and the sweeper runs every 5. An invoice that gets stuck 3 times goes to `extraction_failed` instead of costing LLM calls forever.

**Not covered:** an actual process kill against real Redis. To try it by hand: `make up`, upload a PDF, `docker compose -f docker-compose.dev.yml kill worker` while it shows `processing`, start the worker again, and wait up to 15 minutes. Not run yet.

## 61 · The same invoice arrives twice by email

**What we break:** the n8n workflow sends the same email twice, then the supplier sends a rescan of the same invoice as a different file.

**How:** through the real entry point, `POST /ingest/email` with an API key, then the extraction job on whatever was queued.

**Result:** passed.

- The second identical email gets `200` with the first invoice's id, and nothing is queued (dedupe by file hash, branch 27).
- The rescan is new bytes, so it gets its own row, but extraction finds the same vendor and invoice number and marks it `duplicate`, pointing at the original, with a `DUPLICATE` audit event (branch 31).
- One active invoice in the end.

## 62 · The LLM provider times out every time

**What we break:** every call to the provider times out.

**How:** the real OpenRouter extractor with an HTTP transport that always raises a read timeout.

**Result:** passed. Each of the 4 job attempts makes 2 calls (the SDK retries once), so 8 calls in all, then the invoice ends `extraction_failed`. No match result, no decision, and `approved` never appears in its audit trail. It shows in the Failed tab (`GET /invoices?status=extraction_failed`) and in the red count in the queue header.

## 63 · Two reviewers approve the same invoice at once

**What we break:** two different reviewers press Approve on the same invoice at the same moment.

**How:** two threads wait at a barrier and then send their requests together, for 25 invoices in a row. A race can pass by luck once, so the loop is the point.

**Result:** passed, 10 runs × 25 invoices = 250 races. Every time one request got `200` and the other `409`, with one decision row and one `approved` audit event. As a check that the drill can fail, removing the version and status condition from `review.decide` made it fail on the first invoice.
