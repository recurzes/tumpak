# Demo script (3 minutes)

The story: an invoice arrives by email, the clean one approves itself, one exception gets a human
decision in seconds, and the numbers show what changed.

## Before the demo (not timed)

- [ ] Live site up: `curl https://<host>/healthz` returns 200.
- [ ] A real extractor is on (`EXTRACTOR=openrouter`), and n8n is running with the workflow active
      (`docs/deploy.md`, "Email intake on the live system").
- [ ] The demo tenant has the 50-invoice batch already run (`scripts/e2e_batch.py`), so the
      queue and metrics have data. Log in as that tenant's user in the browser, on the queue.
- [ ] Two PDFs ready to email, both **not yet uploaded** to this tenant (dedupe would skip them):
      a clean one and one with a known problem. Render fresh ones with a new invoice number, or
      use a second demo tenant.
- [ ] A terminal on the VM ready to run metrics:
      `tumpak exec api uv run --frozen --no-dev python -m scripts.metrics_report --tenant "E2E"`.
- [ ] Mail client open with both PDFs attached to a draft to the test inbox.

## The script

| Time | Do | Say |
|---|---|---|
| 0:00–0:20 | Show the queue. | "This distributor gets hundreds of supplier invoices a month. Today a clerk types each one in and hunts for the PO and the delivery receipt. Tumpak does that matching." |
| 0:20–0:40 | Send the email with the two PDFs. | "Invoices arrive by email, like they do now. n8n just carries each PDF attachment to the backend; all the logic is in code I can test." |
| 0:40–1:10 | While it processes, point at the pipeline in the README picture. Refresh the queue. | "The PDF is read, scans go through OCR, and an LLM pulls out the fields. But the LLM never approves anything: approval is plain code with tolerances (2% on price, 1% on total) and an audit row for every decision." |
| 1:10–1:30 | Show the clean invoice: **Approved**, no reasons. Open its audit trail. | "This one matched its PO and receipt, so nobody touches it. Here's the record of who decided: the system, and why." |
| 1:30–2:20 | Open the exception. Point at the highlighted cell and the sentence. Approve or reject with a note. | "This one didn't. The clerk doesn't get a code, they get a sentence: this SKU is billed above the PO price. The invoice is beside the PO and receipts, so the decision takes seconds, and it's recorded with their name." |
| 2:20–2:50 | Switch to the terminal and run metrics. | "Over the 50-invoice batch: the straight-through rate, the exception rate, the cost per invoice and the time to approval, beside the client's own before-numbers." |
| 2:50–3:00 | Back to the queue. | "Clean invoices pay themselves, the odd ones get a reason, and every decision has a paper trail." |

## Cost figures: check before quoting

The architecture spec's $15–16 manual vs $3 automated per invoice (IOFM) and the 6,082 vs 23,333
invoices per clerk (APQC) are quoted secondhand from vendor blogs (DocuClipper, Stampli). Before
saying either number out loud, find the IOFM and APQC originals. If you can't, say "industry
estimates" and show only the measured numbers from `make metrics`. The "before" values in
`backend/metrics_before.toml` are the client's estimates, and the script should call them that.

## Rehearsal log

Rehearse once with a timer and write the result here. Done when a run fits in 3:00.

| Date | Time taken | What ran long or broke |
|---|---|---|
| | | |
