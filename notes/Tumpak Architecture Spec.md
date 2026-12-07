# Project #1: Three-Way Invoice Match Engine

> **TL;DR**
> Software that reads supplier invoices, checks them against what was ordered and what actually arrived, auto-approves the clean ones, and sends the odd ones to a person with a reason attached.
>
> **Domain:** Finance / accounts payable · **Evidence:** Strong · **Difficulty:** Medium (solo)

**How to use this file:** read sections 1–3 first (10 min). Section 4 is your build checklist. Section 5 is the practice scenario, a fictional client talking to you like a real person.

---

## 1. The idea

Picture a very patient clerk who compares **three papers** before paying a supplier:

| Paper | Question it answers | Short name |
|---|---|---|
| Purchase order | What did we ask for, and at what price? | **PO** |
| Goods receipt | What actually showed up at the warehouse? | **GRN** |
| Supplier invoice | What is the supplier charging us for? | **Invoice** |

If all three agree (within a small allowed difference), pay it. If not, a human looks.

```
 Invoice (email / PDF) ──┐
 Purchase order ─────────┼──►  MATCH ENGINE  ──►  ✅ auto-approve
 Goods receipt ──────────┘          │
                                    └──────────►  ⚠️ exception queue (with the reason)
```

Your software is that clerk, running on every invoice, all day, with a written log of every decision.

**Words you'll hear:**
- **Tolerance:** how far apart the numbers may be and still count as a match (example: price within 2%).
- **Exception:** an invoice that failed a check and needs a human.
- **Straight-through rate:** the share of invoices approved with no human touch.

---

## 2. The problem

### The evidence
- Manual invoice processing costs about **$15–$16 per invoice**, versus about **$3** when automated (IOFM figures, as cited by [DocuClipper](https://docuclipper.com/blog/cost-to-process-an-invoice)).
- An APQC benchmark has one accounts-payable clerk handling **6,082 invoices a year** manually versus **23,333** when fully automated ([Stampli](https://www.stampli.com/blog/ap-automation/ap-automation-cost/)).

**How far to trust it:** both links are vendor blogs quoting the original IOFM and APQC numbers, so this is secondhand. The direction is well supported. Check the originals before you quote a figure in a portfolio or interview.

### What it looks like day to day (my illustration, not from a source)
- Invoices arrive by email, paper and chat photos.
- Someone re-types them into a system.
- Someone else hunts for the matching PO and receipt.
- Small mismatches (a unit price off by a few centavos, a short delivery) eat hours.
- Payment gets late, suppliers get annoyed, month-end gets stressful.

### Who feels it
- **AP clerks:** repetitive typing and chasing.
- **Finance manager:** slow close, no visibility.
- **Suppliers:** late payment.

---

## 3. The solution

### The flow
1. **Intake:** invoice arrives (email attachment, upload).
2. **Extract:** OCR + an LLM turns the PDF into fields (vendor, invoice no., date, lines, totals).
3. **Validate:** check the extracted JSON against a strict schema; reject garbage early.
4. **Match:** find the PO and goods receipt, run the tolerance rules.
5. **Decide:** clean match → auto-approve. Anything else → exception queue with a reason code.
6. **Review:** a person sees invoice and PO side by side, approves or rejects.
7. **Record:** every step goes into an audit log.

### Design choices (my recommendations)
| Choice | Pick | Why |
|---|---|---|
| Who decides approval? | **Plain code, never the LLM** | Money decisions must be deterministic and testable. The LLM only reads the document. |
| Extraction | OCR + LLM with a JSON schema, validated by `pydantic` | Handles messy layouts; schema stops bad output. |
| Email intake | **n8n** | Fast to build, easy to show in a demo. |
| Core service | **FastAPI + Postgres + ARQ** queue | Simple for one developer, scales fine. |
| Review UI | React | Side-by-side compare screen. |

### Example tolerance rules (defaults to confirm with the client)
- Unit price within 2% of the PO price.
- Quantity billed ≤ quantity received.
- Invoice total within 1% of the matched total.
- Same vendor + invoice number never processed twice.

### What makes it "large-scale"
- **Idempotent ingestion:** the same email twice never creates two invoices.
- **Per-vendor learning:** vendors with a known quirk get their own tolerance.
- **Full audit log:** who or what decided, and why.
- **Multi-tenant:** one deployment, many companies.

### How you'd prove it worked
Track before/after: **cost per invoice, exception rate, straight-through rate, time from receipt to approval.**

---

## 4. Build plan (one branch = one sitting)

**Progress:** 0 / 14

### Phase A: the brain
- [ ] **1.** `match_invoice(invoice, po)` with tolerance rules + 20 unit tests on fake data
- [ ] **2.** Fake data generator: 50 POs, receipts, invoices, ~15% with planted problems
- [ ] **3.** Postgres schema: vendors, POs, PO lines, receipts, invoices, matches, audit_log

### Phase B: reading documents
- [ ] **4.** PDF → text → LLM → JSON, validated with `pydantic`
- [ ] **5.** Field-level accuracy report on 30 sample invoices
- [ ] **6.** Ingestion queue with an idempotency key (file hash + vendor + invoice no.)

### Phase C: plumbing
- [ ] **7.** n8n email intake that POSTs to FastAPI
- [ ] **8.** Matching service wired to the DB, writing result + reason code
- [ ] **9.** Review-queue API (list, approve, reject)

### Phase D: people-facing
- [ ] **10.** React review screen: invoice beside PO, approve/reject with a note
- [ ] **11.** Audit log view + CSV export

### Phase E: make it real
- [ ] **12.** Per-vendor tolerance overrides
- [ ] **13.** Metrics page: straight-through rate, exception rate, cost per invoice (before/after)
- [ ] **14.** README + a 3-minute demo script

### Done when
- [ ] A batch of 50 fake invoices runs end to end.
- [ ] Planted errors all land in the exception queue with the right reason.
- [ ] Re-sending the same invoice changes nothing.
- [ ] Every decision is in the audit log.
- [ ] The metrics page shows the before/after story.

---

## 5. Practice scenario: the client calls you

> **Everything below is made up.** The company, the people and every number the rep says are invented. The numbers in section 2 are the only researched ones. Real clients are vague and sometimes wrong, so the rep is too.

### Who's who
| | |
|---|---|
| **Company** | Harana Trading Corp. (fictional), wholesale food and household goods, Davao region |
| **Size** | ~140 staff, 3 warehouses |
| **Rep** | Marites Villanueva, Finance Manager |
| **Her boss** | "Sir Edgar" (owner, signs off on spending) |
| **Situation** | Month-end keeps slipping. She found your portfolio and messaged you. |

### Message 1: she writes to you (Messenger, Thursday 9:42 pm)

> hi po! sorry for the late message 🙏 i saw your portfolio from a friend of mine, ung sa automations. do you do work for finance stuff? we have a problem with our invoices kasi, sobrang dami na and my team is drowning. di ko alam if what we need is "automation" or just more people hahaha. can we talk? i can do tomorrow after lunch, or sat morning

*(Notice: no details, no budget, a deadline of "soon", and she isn't sure she even needs software.)*

### The call (Friday, 1:15 pm). Her side only, with pauses for you

**Part 1: warm-up**

> "Hello? Hi, can you hear me okay? Sorry, I'm in the office, the aircon is loud. Okay, thank you for taking the call po.
>
> So... where do I start. Okay, we're Harana, we distribute groceries and household stuff to sari-sari stores and small groceries. Three warehouses, Davao, Tagum and Digos. I handle finance, I have three people in AP. Jun is my supervisor there, he's been with us since forever."

**[Your turn: ask what a normal day looks like for the AP team.]**

**Part 2: the pain**

> "Okay so, supplier invoices. They come in everywhere. Email, mostly, a shared inbox. But some drivers send photos on Viber, 'Ma'am, eto po ung invoice,' and some are paper that stays at the warehouse until somebody remembers to bring it. Then my team encodes everything into the system. Uh, it's our old ERP, it's from like 2012, I don't even know if the company still exists.
>
> And then they have to check if it matches the PO. Most POs are in the system. Pero ung Digos warehouse, they make their own POs in Excel. Don't ask me why.
>
> Then the delivery receipt. That's the other problem. The warehouse people encode the receiving only after, like, two, three days. Sometimes a week. So my team can't match anything until then. Or they just approve it kasi nagmamadali na ung supplier. [laughs] I know, I know."

**[Your turn: ask how many invoices a month, and what happens when something doesn't match.]**

**Part 3: numbers (she's guessing)**

> "Volume? Hmm. About three hundred a month? Ah, no wait. That's the normal months. December and before the sale season it's more like... twelve hundred? Jun would know. Let me ask him, hold on... *[muffled]* ...Jun says maybe eight hundred on average. So eight hundred. Okay.
>
> How long each takes? I don't know, honestly. Like ten, fifteen minutes? More if something's wrong. And something's wrong a lot. Like, a lot a lot. Prices changed, supplier forgot the discount, they delivered less than they billed..."

**[Your turn: ask what she wants to be different, and how she'd know it worked.]**

**Part 4: the real worry**

> "What I want is... I want the month-end to stop being a nightmare. Last quarter we closed on day twelve and Sir Edgar was not happy. He wants day five. That's the real reason I'm calling you, to be honest.
>
> Oh, and we tried something before. A scanning app, an OCR thing, last year. It read 8 as B. It put a supplier's total as 'BO,000'. Jun stopped using it after a week. So when you say AI, he's going to be... skeptical. [laughs] Also Sir Edgar is paranoid about sending our data to, like, ChatGPT or whatever. So I don't know if that's even allowed."

**[Your turn: ask about data rules, who decides, and budget.]**

**Part 5: budget and timing**

> "Budget... ugh, this is the part I hate. I haven't asked Sir Edgar yet. We got a quote from a software company in Manila for their AP module, it was something like ₱1.8 million, and he almost fell off his chair. So, I think he'll want something much smaller. Can you give me a range? Like, if I tell him a number, what number?
>
> And timing, ideally yesterday. [laughs] Realistically, can we see something working before the year-end rush? That's about two months."

### What she didn't say (decoder)

| She said | What it probably means | What to ask |
|---|---|---|
| "300… no, 1,200… no, 800" | Nobody actually knows the volume | "Can I get three months of invoice counts from the system?" |
| "Digos makes POs in Excel" | Two PO sources, one messy | "Can I see one of those Excel files?" |
| "Receiving is encoded 2–3 days late" | **The real blocker.** Matching can't work without receipts | "Could the warehouse encode receipts sooner? Or scan them?" |
| "They just approve it because the supplier is rushing" | Controls are already being skipped | "How many get approved without a match today?" |
| "It read 8 as B" | Past failure, trust is low | "Can I test on your worst 30 invoices first, before you decide?" |
| "Sir Edgar is paranoid about ChatGPT" | Hard constraint on where data can go | "Can I show him exactly what's sent and what's stored?" |
| "The Manila quote was ₱1.8 million" | The price anchor | "What would a win be worth to him, e.g. day-5 close?" |
| "Day five" | The real success metric | Write it into the goals |

### Question checklist (tick them as you practice)
- [ ] How many invoices per month, by month, for the last 6 months?
- [ ] What fraction arrive by email / chat photo / paper?
- [ ] Which ERP, and can it export POs and receipts (CSV, API, database)?
- [ ] Who reads the invoice today, and what do they check?
- [ ] What counts as an acceptable difference (price, quantity)?
- [ ] What do you do today when it doesn't match?
- [ ] Who has final approval authority?
- [ ] Any rules about sending data to third-party AI services?
- [ ] What does success look like in numbers (day-5 close)?
- [ ] Who can give me sample invoices, and by when?

### Message 2: she follows up (Saturday, 8:05 am)

> good morning! sorry si Jun said the receiving thing is "complicated" daw. but he can send 40 sample invoices monday, mixed. i asked Sir Edgar very casually about budget and he said "depende kung ano ma-save natin" 😅 so... that's not a number. can you send a short proposal? one page lang po, hindi technical, kasi ipapakita ko sa kanya

### Your move
Write the one-page proposal she asked for. Checklist:
- [ ] Restate her problem in her words (month-end, day 5)
- [ ] A small first phase with a fixed price and a clear "done" (e.g., match engine + review queue on her 40 samples)
- [ ] What you need from her (samples, ERP export, a decision on data)
- [ ] What's *not* included yet (receipt timing, Digos Excel POs) and why
- [ ] One sentence for Sir Edgar on data safety

**Want to run it live?** Ask me to play Marites in real time and I'll answer in character, including the vague bits.

---

## Decision log

Newest first. Branch 25 asks for this section, which didn't exist before.

### Metrics (stage 12)

- **Cost tracking (66):** new `llm_calls` table, one row per call the provider answered: model, input and output tokens, `cost_usd`. Written in its own transaction right after the call, so retries, duplicates and answers that stop early (refusal, max tokens) all count. Calls that fail with no answer (timeouts, 5xx) aren't recorded, since the SDK gives no usage for them. Cost uses `LLM_INPUT_USD_PER_MTOK` / `LLM_OUTPUT_USD_PER_MTOK` at call time; unset means NULL. The fake extractor records a $0 row.
- **Definitions (gap in 67):** in the `invoice_metrics` view, migration 0008.
  - Denominator: every invoice except duplicates. Failed and in-progress invoices count, so leaving them out can't flatter a rate.
  - Straight-through: approved by the system, no person deciding.
  - Exception rate: reached the exception queue at any point (from the audit trail), including those later approved or rejected.
  - Cost per invoice: all LLM spend, retries and duplicates included, over the denominator. LLM spend only, not reviewer time.
  - "Receipt" means the invoice reaching us (`source_documents.received_at`), not the goods receipt: that's the part this system controls. Measured to the approval, system or human.
- **Report (68):** `make metrics` prints the view beside `backend/metrics_before.toml`, labelled as the client's estimates. The "before" cost is IOFM's industry figure, not the client's, and covers staff time while the "after" is LLM spend only; the report says both.

### Hardening (stage 11)

- **Failure drills (60 to 63):** automated in `backend/tests/test_failure_drills.py`, results in `docs/failure-drills.md`. The worker kill is simulated in-process: the job dies where a kill would leave it, with `processing` committed and nothing else.
- **Logs (64):** JSON lines on stdout through `structlog`: one per API request (method, path, status, ms, `request_id`) and one per worker event (invoice id, status, error type). Every response carries `X-Request-ID`, also set as a Sentry tag. Never amounts, vendor names, query strings, bodies or exception messages. arq's and uvicorn's own lines stay plain text.
- **Sentry (64):** on when `SENTRY_DSN` is set, for the API and the worker. It gets the error type and stack trace with source lines. Request bodies, local variables, breadcrumbs, exception messages and PII are off or scrubbed (`app/observability.py`). `send_default_pii` is deprecated in favour of `data_collection`, but there every field left out defaults to collecting, so the old options stay for now.
- **Sentry is a third party:** it receives stack traces, URL paths with invoice ids, and request metadata. Tell the client's owner alongside the LLM provider.
- **Failed count (gap in 65):** new `GET /invoices/counts`, the caller's tenant's invoices per status (a status with none is left out). The queue header shows a red "N failed" link to the Failed tab, hidden at zero.

### Auth (stage 10)

- **Roles (gap in 56, confirmed 2026-11-09):** `/admin/*` (CSV imports, API keys) needs `admin`. Everything else (`/me`, upload, the queue, detail, document, audit, approve, reject, exports) needs `reviewer`, and admins pass too. `/healthz` and `/auth/login` are public. `/ingest/email` takes only an API key. `test_every_route_is_listed` fails when a new route isn't given a role.
- **Tokens (gap in 55):** HS256 JWT signed with `JWT_SECRET`, valid 8 hours (`TOKEN_HOURS`), no refresh. It carries user id, email, role and `tenant_id`; the API doesn't re-read the user, so a deleted user keeps access until the token expires. No `JWT_SECRET` means login answers 503.
- **Login rate limiting (gap in 55):** none in the app. Put it at the reverse proxy when the API is exposed.
- **Login errors:** unknown email and wrong password both get 401 "Wrong email or password"; an unknown email still runs an argon2 check so timing doesn't tell them apart. Emails are stored and matched lower-case.
- **Tenant scoping (57):** every review, upload, import and export call takes the caller's `tenant_id`. Another tenant's invoice is a 404, never a 403. The same PDF uploaded by two tenants is two invoices. Background jobs already use the invoice's own `tenant_id`. This replaces "No tenant filter yet" (stage 8) and the `Demo Tenant` rule (stage 5).
- **Decided by (41, 56):** `decided_by_user_id` is the user, and the audit actor is their email. Older rows keep actor `reviewer`.
- **API keys (gap in 58):** new `api_keys` table (tenant, name, SHA-256 of the key). Keys are `tpk_` plus 256 random bits, shown once by `POST /admin/api-keys`, sent as `X-API-Key`. The key's tenant is the emailed invoice's tenant. No revoke endpoint; delete the row.
- **Token storage (gap in 59):** `localStorage`, so a refresh keeps the login. Any 401 clears it and goes to `/login`.
- **Admin items (gap in 59):** the review screen has none, since imports and API keys are API-only, so there is nothing to hide yet.
- **Files in the browser:** the original PDF and the CSV exports are fetched with the token and handed over as blobs, since a plain link can't send the header.

### Review API (stage 8)

- **Who can decide (gap in 41):** a person can approve or reject only an `exception` invoice. Anything else, or a stale `version`, gets 409.
- **Version:** only a person's decision bumps `version`, in the same conditional UPDATE that checks version and status. System status changes still leave it alone; the status check covers them.
- **Actor (gap in 41):** the audit actor is `reviewer` and `decided_by_user_id` stays NULL until branch 56. Until then a NULL there no longer always means the system decided; the audit actor tells them apart.
- **Reject reason:** free text in the new `decisions.reason` column and the `decided` audit row.
- **Reason codes (39, 40):** the latest match result's codes; with no match result, the latest `reason_code` in the audit trail (`VENDOR_UNKNOWN`, `DUPLICATE`, `EXTRACTION_UNRELIABLE`).
- **Original PDF (gap in 40):** served at `GET /invoices/{id}/document`.
- **Pagination:** newest first by `created_at`, then `id`. The cursor is `<microseconds since epoch>_<id>`, safe in a URL as is.
- **Money in JSON:** decimals are strings, as in the audit log.
- **Exports:** `from` and `to` are required Manila calendar days (UTC+8, both ends included). The approved export uses the time the invoice became `approved`. Times are written in Manila time. Text starting with `=`, `+`, `-`, `@`, tab or CR gets a leading `'`; numbers are left alone. Files start with a UTF-8 BOM so Excel keeps `ñ`.
- **No tenant filter yet:** every endpoint sees every tenant. Branch 56 scopes them to the user's tenant.

### Matching wired (stage 6)

- **Match details:** `match_invoice` also returns one detail per failing line: reason code, SKU, expected and actual. Price: PO unit price vs invoice unit price. Quantity: total received vs total billed for the SKU. Total: matched pre-tax total vs invoice subtotal, with no SKU. `PO_NOT_FOUND` and `NO_RECEIPT` have no details. Stored as JSON strings in `match_results.details` for branches 46 and 48.
- **What gets matched:** only `extracted` invoices, plus `awaiting_receipt` ones on re-match. Unknown-vendor invoices stay as stage 5 left them, with no match result.
- **When:** in the same worker job as extraction, right after it, so a failed match is retried with the job.
- **PO lookup:** the printed PO number within the tenant. The PO's vendor isn't compared with the invoice's vendor.
- **PO re-import (gap in 32):** lines merge by `line_number`. Lines missing from the file are kept, since receipts may point at them. Existing match results aren't touched, and nothing is re-matched.
- **PO vendors:** the vendor must already exist (name or alias). An unknown one is a row error; the import doesn't create vendors.
- **Receipts (gap in 33):** `receipt_number` is the natural key (unique per tenant since branch 13). Lines upsert by receipt and PO line, so a second import updates quantities instead of doubling them. A receipt can't move to another PO.
- **Re-match:** a receipt import queues `rematch_invoice` for every `awaiting_receipt` invoice on those POs, after the import commits. Each run adds a match result; the latest counts. A re-match that still finds no receipt leaves the status alone.
- **Sweeper flag (gap in 36):** `awaiting_receipt` for over 5 days moves to `exception` with `NO_RECEIPT`, so it reaches the reviewer queue. A receipt that arrives after that doesn't re-match it; a person approves it.
- **Sweeper retry cap (gap in 36):** a `processing` invoice is re-queued at most 3 times, counted from audit rows with `reason: stuck_in_processing`. The 4th time it goes to `extraction_failed`.
- **Time in status (gap in 36):** `status_changed_at`, added in stage 5.
- **Known holes:** an invoice whose re-queue job fails to enqueue after the sweep commits sits in `queued`, and one whose match keeps failing sits in `extracted`. The sweeper watches neither.

### Ingestion (stage 5)

- **Tenant:** every upload belongs to the seeded `Demo Tenant` until login exists (branch 55).
- **What counts as a PDF:** the file must start with `%PDF-`. Filename and content type are ignored. A damaged PDF still gets in and ends in `extraction_failed`, where someone can see it.
- **Retries:** any error is retried 3 times, after 5, 10 and 20 seconds. That covers provider errors, unreadable files and a lost database. Validation failures are not retried, as the extraction validation entry suggested. Worst case is about 8.6 minutes (4 attempts of 2 LLM calls of 60 seconds, plus waits), under the 10 minutes after which branch 36 re-queues.
- **`extraction_failed` is a dead end.** Nothing lets a person retry yet. A retry button would add `extraction_failed → queued` to `ALLOWED_TRANSITIONS` in `backend/app/status.py`.
- **Unknown vendor:** the invoice moves `extracted → exception`, with `VENDOR_UNKNOWN` and the vendor name as read stored in the audit row. `match_results` stays out of it until branch 34. Branch 34 only matches `extracted` invoices, so these skip matching, and branches 39 and 40 must read the reason from the audit row, or branch 34 must write a match result for them.
- **Vendor names:** matched on name or alias, ignoring case and spacing. Anything else, such as `Inc.` or a typo, must be added as an alias.
- **Duplicates:** "no second invoice" means no second *active* invoice. The duplicate row keeps its fields and lines, and `duplicate_of_id` points at the original. When two files of one invoice are read at the same moment, the unique index fails the second, and its retry marks it duplicate.
- **Status changes** set `status_changed_at` (for branch 36) but leave `version` alone. Branch 41 decides what bumps it.
- **The localhost guard** checks the client address. A proxy on the same machine, such as cloudflared, makes every request look local, so branch 56 must remove the guard before the API is exposed.

### LLM provider: OpenRouter, model not chosen yet

- **Status:** open. Branch 25 isn't finished until this entry names a model.
- **Decided 2026-12-07:** one OpenRouter adapter replaces the separate Anthropic and OpenAI adapters, because the user already has an OpenRouter account. Requests require hosts that honour the JSON schema (`provider.require_parameters`).
- **Why the model is still open:** the choice has to come from the numbers, and no real extraction has run yet.
- **To finish:** run this for each candidate model, using the fake samples only, then record the tables and the choice here.
  ```
  cd backend
  EXTRACTOR=openrouter OPENROUTER_API_KEY=... OPENROUTER_MODEL=<model id> uv run python -m scripts.accuracy_report
  ```
- **What to compare:** "Passed validation but wrong" first, since those errors reach money logic, then per-field accuracy, then cost.

### Real client documents stay off third-party LLMs until the owner agrees

- **Decided:** `EXTRACTOR` defaults to `fake`. Only fake data has been prepared for a provider. Sending real invoices is a go/no-go decision for the client's owner, not a technical one. Self-hosted LLM stays parked.
- **What can be shown to the owner:** emails and phone numbers are removed before sending. Names, addresses, tax IDs, prices and totals are still sent.

### Extraction validation

- **Rounding:** lines to subtotal, and subtotal plus tax to total, may each differ by up to ₱0.01. Anything more is a misreading.
- **Status mapping, for branch 30 to apply:** a validation failure ends in `extraction_failed`, with `EXTRACTION_UNRELIABLE` and the failure list stored in the audit row. `match_results` stays out of it, since matching never ran.
- **Retries, for branch 30 to confirm:** retry provider errors, but don't retry validation failures. The same text usually gives the same misreading, and each retry costs money.
- **Known gap:** `quantity × unit_price = amount` isn't checked, because the spec lists only the two sums. A misread unit price with a correct amount passes validation, and a low misread price also passes the price check.

### Sample PDFs: 30 for now

- **Decided:** render 30, as the roadmap's task says. Branch 72 needs 50, and raising `SAMPLE_COUNT` in `backend/scripts/render_samples.py` covers that when it gets there.

### Changes the roadmap makes to this spec

- Two extra statuses: `extracted` (between reading and matching) and `duplicate` (terminal, points at the original).
- Invoices have a nullable vendor and invoice number until extraction finishes, so the placeholder row can exist at upload time.
- Email intake is built before the review API, with a temporary shared secret replaced in branch 58.
- Auth comes after the review screen. Until then the API stays on localhost.
