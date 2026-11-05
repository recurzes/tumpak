import type { InvoiceDetail, MatchDetail, Status } from "./api";

export const STATUS_LABEL: Record<Status, string> = {
  queued: "Queued",
  processing: "Reading",
  extracted: "Read, not matched yet",
  extraction_failed: "Couldn't read",
  awaiting_receipt: "Awaiting receipt",
  exception: "Needs review",
  approved: "Approved",
  rejected: "Rejected",
  duplicate: "Duplicate",
};

export const peso = (value: string | null) => (value == null ? "—" : `₱${value}`);

const percent = (actual: string, expected: string) => {
  const change = ((Number(actual) - Number(expected)) / Number(expected)) * 100;
  return `${Math.abs(change).toFixed(1)}% ${change >= 0 ? "above" : "below"}`;
};

// Used when the match details aren't at hand, such as in the queue list.
const GENERIC: Record<string, string> = {
  PRICE_OVER_TOLERANCE: "A price is above the PO",
  QTY_OVER_RECEIVED: "Billed more than was received",
  TOTAL_OVER_TOLERANCE: "Subtotal doesn't match the PO",
  DUPLICATE: "Same invoice was already received",
  PO_NOT_FOUND: "PO number isn't in the system",
  VENDOR_UNKNOWN: "Vendor isn't in the vendor list",
  EXTRACTION_UNRELIABLE: "Couldn't read the invoice reliably",
  NO_RECEIPT: "No goods receipt yet",
};

function fromDetail(d: MatchDetail): string {
  if (d.reason_code === "PRICE_OVER_TOLERANCE") {
    if (d.expected == null) return `${d.sku} isn't on the PO`;
    return `${d.sku}: price ${peso(d.actual)} is ${percent(d.actual!, d.expected)} PO price ${peso(d.expected)}`;
  }
  if (d.reason_code === "QTY_OVER_RECEIVED") {
    return `${d.sku}: billed ${d.actual}, only ${d.expected} received`;
  }
  if (d.reason_code === "TOTAL_OVER_TOLERANCE") {
    return `Subtotal ${peso(d.actual)} is ${percent(d.actual!, d.expected!)} the PO value ${peso(d.expected)}`;
  }
  return GENERIC[d.reason_code] ?? "Needs a look";
}

/** One sentence per match detail, or one per code when a code has no details. Never a raw code. */
export function reasonSentences(
  codes: string[],
  invoice?: Pick<InvoiceDetail, "match_result" | "po_number" | "duplicate_of_id">,
): string[] {
  const details = invoice?.match_result?.details ?? [];
  return codes.flatMap((code) => {
    const own = details.filter((d) => d.reason_code === code);
    if (own.length) return own.map(fromDetail);
    if (code === "PO_NOT_FOUND" && invoice) {
      return [invoice.po_number ? `PO ${invoice.po_number} isn't in the system` : "Invoice has no PO number"];
    }
    if (code === "DUPLICATE" && invoice?.duplicate_of_id) {
      return [`Same invoice was already received as #${invoice.duplicate_of_id}`];
    }
    return [GENERIC[code] ?? "Needs a look"];
  });
}

export interface ComparedLine {
  sku: string;
  description: string;
  invoiceQty?: string;
  invoicePrice?: string;
  amount?: string;
  poQty?: string;
  poPrice?: string;
  receivedQty: string;
  priceFlag: boolean;
  qtyFlag: boolean;
}

/**
 * Invoice lines beside PO lines by SKU (a PO lists each SKU once), then PO lines not billed.
 * Flags come only from the match details, so the screen can't disagree with the engine.
 */
export function compareLines(invoice: Pick<InvoiceDetail, "lines" | "purchase_order" | "receipts" | "match_result">): ComparedLine[] {
  const po = new Map((invoice.purchase_order?.lines ?? []).map((l) => [l.sku, l]));
  const received = new Map<string, number>();
  for (const receipt of invoice.receipts) {
    for (const l of receipt.lines) received.set(l.sku, (received.get(l.sku) ?? 0) + Number(l.quantity));
  }
  const flagged = (code: string) =>
    new Set((invoice.match_result?.details ?? []).filter((d) => d.reason_code === code).map((d) => d.sku));
  const priceFlags = flagged("PRICE_OVER_TOLERANCE");
  const qtyFlags = flagged("QTY_OVER_RECEIVED");

  const row = (sku: string, description: string) => ({
    sku,
    description,
    poQty: po.get(sku)?.quantity,
    poPrice: po.get(sku)?.unit_price,
    receivedQty: String(received.get(sku) ?? 0),
    priceFlag: priceFlags.has(sku),
    qtyFlag: qtyFlags.has(sku),
  });
  const billed = invoice.lines.map((l) => ({
    ...row(l.sku, l.description),
    invoiceQty: l.quantity,
    invoicePrice: l.unit_price,
    amount: l.amount,
  }));
  const billedSkus = new Set(invoice.lines.map((l) => l.sku));
  const notBilled = [...po.values()].filter((l) => !billedSkus.has(l.sku)).map((l) => row(l.sku, l.description));
  return [...billed, ...notBilled];
}
