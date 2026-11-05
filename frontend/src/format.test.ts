import { expect, test } from "vitest";
import { compareLines, reasonSentences } from "./format";

const CODES = [
  "PRICE_OVER_TOLERANCE",
  "QTY_OVER_RECEIVED",
  "TOTAL_OVER_TOLERANCE",
  "DUPLICATE",
  "PO_NOT_FOUND",
  "VENDOR_UNKNOWN",
  "EXTRACTION_UNRELIABLE",
  "NO_RECEIPT",
];

test("every reason code becomes a sentence without the raw code", () => {
  for (const code of CODES) {
    const [sentence] = reasonSentences([code]);
    expect(sentence).toBeTruthy();
    expect(sentence).not.toContain(code);
    expect(sentence).not.toBe("Needs a look");
  }
});

test("sentences use the match details", () => {
  const invoice = {
    po_number: "PO-1",
    duplicate_of_id: null,
    match_result: {
      outcome: "exception",
      details: [
        { reason_code: "PRICE_OVER_TOLERANCE", sku: "A", expected: "100.00", actual: "103.40" },
        { reason_code: "PRICE_OVER_TOLERANCE", sku: "Z", expected: null, actual: "5.00" },
        { reason_code: "QTY_OVER_RECEIVED", sku: "B", expected: "8", actual: "10" },
        { reason_code: "TOTAL_OVER_TOLERANCE", sku: null, expected: "1000.00", actual: "950.00" },
      ],
    },
  };
  expect(reasonSentences(["PRICE_OVER_TOLERANCE", "QTY_OVER_RECEIVED", "TOTAL_OVER_TOLERANCE"], invoice)).toEqual([
    "A: price ₱103.40 is 3.4% above PO price ₱100.00",
    "Z isn't on the PO",
    "B: billed 10, only 8 received",
    "Subtotal ₱950.00 is 5.0% below the PO value ₱1000.00",
  ]);
  expect(reasonSentences(["PO_NOT_FOUND"], { ...invoice, match_result: null })).toEqual(["PO PO-1 isn't in the system"]);
});

test("lines align by SKU and flags come from the details", () => {
  const rows = compareLines({
    lines: [
      { line_number: 1, sku: "B", description: "Bolt", quantity: "10", unit_price: "2.00", amount: "20.00" },
      { line_number: 2, sku: "X", description: "Extra", quantity: "1", unit_price: "5.00", amount: "5.00" },
    ],
    purchase_order: {
      po_number: "PO-1",
      vendor_name: "V",
      order_date: "2026-11-01",
      lines: [
        { line_number: 1, sku: "A", description: "Nut", quantity: "5", unit_price: "1.00" },
        { line_number: 2, sku: "B", description: "Bolt", quantity: "10", unit_price: "2.00" },
      ],
    },
    receipts: [
      { receipt_number: "R1", received_date: "2026-11-02", lines: [{ sku: "B", quantity: "5" }] },
      { receipt_number: "R2", received_date: "2026-11-03", lines: [{ sku: "B", quantity: "3.000" }] },
    ],
    match_result: { outcome: "exception", details: [{ reason_code: "QTY_OVER_RECEIVED", sku: "B", expected: "8", actual: "10" }] },
  });
  expect(rows.map((r) => [r.sku, r.invoiceQty, r.poQty, r.receivedQty, r.qtyFlag, r.priceFlag])).toEqual([
    ["B", "10", "10", "8", true, false],
    ["X", "1", undefined, "0", false, false],
    ["A", undefined, "5", "0", false, false],
  ]);
});
