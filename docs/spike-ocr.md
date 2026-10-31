# Spike: which PDFs need OCR?

Branch 18. Run on 2026-10-31 with PyMuPDF 2.0 and Tesseract 5.5.0 on a 4-core machine.

**Answer:** any page whose text layer has fewer than about 100 characters needs OCR. That covers scans, and also scans with a stray digital footer, which look like they have text. Digital PDFs never need it.

## Caveat

These PDFs are all rendered from our fake data, with made-up noise. They are not real invoices. Treat the numbers as a best case, not as a promise about the client's samples, and rerun this on those samples when they arrive. Real photos, stamps and handwriting will do worse.

## The three PDFs

| PDF | What it is | Text layer | Source |
|---|---|---|---|
| `digital.pdf` | Generated directly | 575 characters | `INV-0001` |
| `scan.pdf` | 150 DPI image, 0.6° skew, light speckle | 0 characters | `INV-0002` |
| `messy.pdf` | 150 DPI image, 2° skew, heavy speckle, a diagonal `RECEIVED` stamp, and a digital footer (`Scanned with MobileScan`) | 23 characters, all footer | `INV-0004` |

They are kept in `backend/tests/fixtures/pdfs/`.

## What worked and how slow

"Values found" counts the invoice number, PO number, SKUs, unit prices, line amounts and totals found exactly in the text.

| PDF | PyMuPDF text layer | Tesseract, final settings |
|---|---|---|
| Digital | 8/8 in about 10 ms | not needed |
| Scan | 0/8 | 8/8 in about 2 s |
| Messy | 0/14 | 6/14 in about 4 s |

Across the 30 samples, through `read_pdf_text`:

| Kind | PDFs | Values found | Average time |
|---|---|---|---|
| Digital | 20 | 259/259 | 0.01 s |
| Scan-style | 10 | 113/113 | 2.2 s |

## What failed

- **The messy PDF is mostly unreadable.** Tesseract got `Coco timber` for `Coco lumber`, dropped the subtotal value, and misread `PO-2026-0004`. In one setting it read the total as `66,55550`. These are the same kind of errors as the client's `BO,000`, so OCR alone can't be trusted. `feat/extraction-validation` has to catch them.
- **More DPI made it worse.** Rendering these 150 DPI scans at 300 DPI upscales the noise:

  | DPI | `--psm` | Values found on 10 scans | Average time |
  |---|---|---|---|
  | 150 | 6 | 113/113 | 1.6 s |
  | 200 | 6 | 113/113 | 2.1 s |
  | 200 | 3 | 113/113 | 2.3 s |
  | 300 | 3 | 103/113 | 4.0 s |
  | 300 | 6 | 41/113 | 5.1 s |

  We use 200 DPI and `--psm 6` (one uniform block, which suits a table). 200 rather than 150 leaves some headroom for real scans with smaller print. Recheck this on real samples, since they may be scanned at a higher resolution than ours.
- **OCR damages contact details too.** `+63 917 555 0622` came back as `463 917…`, `+63.917…` and `#63917 5550622`. A pattern looking only for `+63` would have sent these to the LLM, which is why `strip_pii` also removes any number after a phone label. An unlabelled number damaged like this will still get through.
- **A non-empty text layer doesn't mean the page is readable.** The messy PDF's 23-character footer would pass an "is there any text?" check.

## The threshold

Digital sample pages have 272 to 491 characters, and the footer has 23. `MIN_TEXT_CHARS = 100` sits between them. It is checked per page, because one scanned page can sit inside an otherwise digital PDF.

## Installing Tesseract

It is a system package, so `uv sync` won't install it.

- Local and CI on Debian or Ubuntu: `sudo apt-get install -y tesseract-ocr` (this pulls in the English data). Already added to `.github/workflows/ci.yml`.
- Production image (branch 69): add the same package to the Dockerfile.
- Invoices here are in English, so no other language pack is needed. Filipino text is untested.

## Other things to know

- **Licence:** PyMuPDF is AGPL 3.0 or a paid Artifex licence. The roadmap names it, but check this before deploying for a client, since AGPL has source-sharing terms for network services.
- **Size:** PyMuPDF 2.0 pulls in `onnxruntime` (63 MB) and `numpy`, which the production image will carry.
