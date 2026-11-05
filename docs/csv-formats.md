# CSV formats

How to get purchase orders and goods receipts into Tumpak without an ERP integration.

## The rules for both files

- Save as **CSV UTF-8**. Excel's "CSV UTF-8 (Comma delimited)" works; its byte-order mark is fine.
- The first row is the header. Column names must match exactly. Column order doesn't matter, and extra columns are ignored.
- **One row per line item.** A PO with 4 lines is 4 rows that repeat the PO number, vendor and date.
- Dates are `YYYY-MM-DD`, for example `2026-01-05`.
- Numbers use a dot for decimals and no thousands separator: `1250.50`, not `1,250.50`.
- **All or nothing.** If any row is wrong, nothing is imported. The response lists every bad row by its spreadsheet row number (the header is row 1).
- **Importing the same file again is safe.** Rows are matched on their numbers, so a second import updates rather than adds.
- For now, imports only work from the server itself (localhost).

## Purchase orders

`POST /admin/imports/purchase-orders`, with the file as the multipart field `file`.

| Column | Required | Example | Notes |
|---|---|---|---|
| `po_number` | yes | `PO-2026-0001` | Unique per company. Rows with the same number make one PO. |
| `vendor_name` | yes | `Bagong Araw Trading` | Must be a known vendor, by name or alias. Case and extra spaces don't matter. |
| `order_date` | yes | `2026-01-05` | Must be the same on every row of a PO. |
| `line_number` | yes | `1` | Whole number above 0, unique within the PO. |
| `sku` | yes | `SKU-1001` | Unique within the PO. Receipts and invoices are matched to PO lines by SKU. |
| `description` | yes | `Portland cement 40kg` | |
| `quantity` | yes | `120` | Above 0, up to 3 decimal places. |
| `unit_price` | yes | `245.5000` | 0 or more, up to 4 decimal places, before tax. |

```csv
po_number,vendor_name,order_date,line_number,sku,description,quantity,unit_price
PO-2026-0001,Bagong Araw Trading,2026-01-05,1,SKU-1001,Portland cement 40kg,120,245.50
PO-2026-0001,Bagong Araw Trading,2026-01-05,2,SKU-1005,Common wire nail 2 in,40,85.00
```

**Importing a PO again:** the PO's vendor and date are updated, and each line is updated by `line_number`. Lines left out of the file are **kept**, since receipts may already point at them. A SKU can't move to a different line number once stored.

## Goods receipts

`POST /admin/imports/receipts`, with the file as the multipart field `file`.

| Column | Required | Example | Notes |
|---|---|---|---|
| `receipt_number` | yes | `GRN-2026-0001` | Unique per company. Rows with the same number make one receipt. |
| `po_number` | yes | `PO-2026-0001` | Must already be imported. Same on every row of a receipt. |
| `received_date` | yes | `2026-01-08` | Same on every row of a receipt. |
| `sku` | yes | `SKU-1001` | Must be on that PO, once per receipt. |
| `quantity` | yes | `60` | Above 0, up to 3 decimal places. The quantity received in this delivery. |

```csv
receipt_number,po_number,received_date,sku,quantity
GRN-2026-0001,PO-2026-0001,2026-01-08,SKU-1001,60
GRN-2026-0001,PO-2026-0001,2026-01-08,SKU-1005,40
GRN-2026-0002,PO-2026-0001,2026-01-10,SKU-1001,60
```

Partial deliveries are separate receipts. Quantities across all receipts of a PO add up.

**Importing a receipt again** updates its quantities instead of adding them, so received quantities never double. A receipt number can't move to a different PO.

**Late receipts:** invoices waiting for a receipt on any PO in the file are matched again once the import is saved.

## Responses

Success (`200`):

```json
{"imported_rows": 3, "rematches_queued": 1}
```

`rematches_queued` appears on receipt imports only.

Rejected (`422`), nothing saved:

```json
{"errors": [
  {"row": 3, "error": "quantity: Input should be greater than 0"},
  {"row": 5, "error": "Unknown PO 'PO-9999'"}
]}
```

`row` is `null` for problems with the whole file, such as it not being UTF-8.
