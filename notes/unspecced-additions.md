# Unspecced additions

Newest first.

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
