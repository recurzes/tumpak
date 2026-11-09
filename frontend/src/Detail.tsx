import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router";
import { api, ApiError, fetchBlob, postJson, type AuditRow, type InvoiceDetail, type Status } from "./api";
import { compareLines, peso, reasonSentences, STATUS_LABEL } from "./format";
import { ErrorBanner, ReasonBadges, Skeleton, StatusTag } from "./ui";

function PdfButton({ id }: { id: number }) {
  const [error, setError] = useState<Error | null>(null);
  const open = async () => {
    // Opened before the fetch, while it still counts as the click, so popup blockers allow it.
    const tab = window.open("", "_blank");
    try {
      const blob = await fetchBlob(`/invoices/${id}/document`);
      if (tab) tab.location.href = URL.createObjectURL(blob);
    } catch (e) {
      tab?.close();
      setError(e as Error);
    }
  };
  return (
    <>
      <button type="button" onClick={open}>
        Open original PDF
      </button>
      {error && <ErrorBanner error={error} />}
    </>
  );
}

export function DetailPage() {
  const id = useParams().id!;
  const invoice = useQuery({ queryKey: ["invoice", id], queryFn: () => api<InvoiceDetail>(`/invoices/${id}`) });

  if (invoice.isPending) return <Skeleton lines={8} />;
  if (invoice.isError)
    return (
      <>
        <Link to="/">← Back to queue</Link>
        <ErrorBanner error={invoice.error} onRetry={() => invoice.refetch()} />
      </>
    );

  const inv = invoice.data;
  const totalFlag = inv.match_result?.details.some((d) => d.reason_code === "TOTAL_OVER_TOLERANCE");
  return (
    <>
      <Link to="/">← Back to queue</Link>
      <header className="detail-head">
        <h1>
          {inv.vendor_name ?? "Unknown vendor"} · {inv.invoice_number ?? `Invoice #${inv.id}`}
        </h1>
        <StatusTag status={inv.status} />
        <PdfButton id={inv.id} />
      </header>
      <ReasonBadges sentences={reasonSentences(inv.reason_codes, inv)} />

      <div className="columns">
        <section className="card">
          <h2>Invoice</h2>
          <dl>
            <dt>Date</dt>
            <dd>{inv.invoice_date ?? "—"}</dd>
            <dt>PO number</dt>
            <dd>{inv.po_number ?? "—"}</dd>
            <dt>Subtotal</dt>
            <dd className={totalFlag ? "flag" : undefined}>
              {totalFlag && <span className="flag-mark">⚠ Out of tolerance: </span>}
              {peso(inv.subtotal)}
            </dd>
            <dt>Tax</dt>
            <dd>{peso(inv.tax)}</dd>
            <dt>Total</dt>
            <dd>{peso(inv.total)}</dd>
          </dl>
        </section>
        <section className="card">
          <h2>Purchase order and receipts</h2>
          {inv.purchase_order ? (
            <dl>
              <dt>PO</dt>
              <dd>{inv.purchase_order.po_number}</dd>
              <dt>Vendor</dt>
              <dd>{inv.purchase_order.vendor_name}</dd>
              <dt>Ordered</dt>
              <dd>{inv.purchase_order.order_date}</dd>
              <dt>Receipts</dt>
              <dd>
                {inv.receipts.length
                  ? inv.receipts.map((r) => `${r.receipt_number} (${r.received_date})`).join(", ")
                  : "None yet"}
              </dd>
            </dl>
          ) : (
            <p className="empty">{inv.po_number ? `No PO ${inv.po_number} in the system.` : "No PO number on this invoice."}</p>
          )}
        </section>
      </div>

      <LineComparison invoice={inv} />
      <DecisionPanel invoice={inv} />
      <AuditPanel id={id} />
    </>
  );
}

function LineComparison({ invoice }: { invoice: InvoiceDetail }) {
  const rows = compareLines(invoice);
  if (!rows.length) return <p className="empty">No lines were read from this invoice.</p>;
  const cell = (value: string | undefined, flag: boolean) => (
    <td className={flag ? "num flag" : "num"}>
      {flag && <span className="flag-mark">⚠ Out of tolerance: </span>}
      {value ?? "—"}
    </td>
  );
  return (
    <section>
      <h2>Lines</h2>
      <table className="lines">
        <thead>
          <tr>
            <th colSpan={2} />
            <th colSpan={3}>Invoice</th>
            <th colSpan={3}>PO and receipts</th>
          </tr>
          <tr>
            <th>SKU</th>
            <th>Description</th>
            <th className="num">Qty</th>
            <th className="num">Unit price</th>
            <th className="num">Amount</th>
            <th className="num">Ordered</th>
            <th className="num">Unit price</th>
            <th className="num">Received</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.sku}>
              <td>{r.sku}</td>
              <td>{r.description}</td>
              {cell(r.invoiceQty, r.qtyFlag)}
              {cell(r.invoicePrice, r.priceFlag)}
              {cell(r.amount, false)}
              {cell(r.poQty, false)}
              {cell(r.poPrice, false)}
              {cell(r.receivedQty, false)}
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}

function DecisionPanel({ invoice }: { invoice: InvoiceDetail }) {
  const queryClient = useQueryClient();
  const navigate = useNavigate();
  const [note, setNote] = useState("");
  const [reason, setReason] = useState("");
  const [conflict, setConflict] = useState(false);

  const decide = useMutation({
    mutationFn: (action: "approve" | "reject") =>
      postJson(`/invoices/${invoice.id}/${action}`, {
        version: invoice.version,
        note: note.trim() || null,
        ...(action === "reject" && { reason: reason.trim() }),
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["invoices"] });
      queryClient.invalidateQueries({ queryKey: ["invoice", String(invoice.id)] });
      navigate("/");
    },
    onError: (error) => {
      // Someone else decided first: show what they did instead of a dead form.
      if (error instanceof ApiError && error.status === 409) {
        setConflict(true);
        queryClient.invalidateQueries({ queryKey: ["invoice", String(invoice.id)] });
        queryClient.invalidateQueries({ queryKey: ["audit", String(invoice.id)] });
      }
    },
  });

  const conflictBanner = conflict && (
    <div className="banner warning" role="alert">
      Someone already decided this. The invoice has been reloaded below.
    </div>
  );

  if (invoice.decision) {
    const d = invoice.decision;
    return (
      <section className="card">
        {conflictBanner}
        <h2>Decision</h2>
        <p>
          {d.action === "approve" ? "Approved" : "Rejected"} on {manila(d.created_at)}
          {d.reason && <> · Reason: {d.reason}</>}
          {d.note && <> · Note: {d.note}</>}
        </p>
      </section>
    );
  }
  if (invoice.status !== "exception") return conflictBanner || null;

  const busy = decide.isPending;
  return (
    <section className="card">
      {conflictBanner}
      <h2>Decide</h2>
      {decide.isError && !conflict && <ErrorBanner error={decide.error} />}
      <label className="field">
        Note (optional)
        <textarea value={note} onChange={(e) => setNote(e.target.value)} rows={2} />
      </label>
      <label className="field">
        Reason for rejecting (needed to reject)
        <input value={reason} onChange={(e) => setReason(e.target.value)} />
      </label>
      <div className="actions">
        <button type="button" className="primary" disabled={busy} onClick={() => decide.mutate("approve")}>
          Approve
        </button>
        <button type="button" disabled={busy || !reason.trim()} onClick={() => decide.mutate("reject")}>
          Reject
        </button>
      </div>
    </section>
  );
}

const manila = (iso: string) => new Date(iso).toLocaleString("en-PH", { timeZone: "Asia/Manila" });
const statusLabel = (value: unknown) => STATUS_LABEL[value as Status] ?? String(value);
const OUTCOME: Record<string, string> = {
  clean: "all checks passed",
  exception: "found problems",
  awaiting_receipt: "waiting for a goods receipt",
};

function describe(row: AuditRow): string {
  const after = row.after ?? {};
  if (row.action === "status_changed") {
    const codes = (after.reason_codes as string[] | undefined) ?? (after.reason_code ? [after.reason_code as string] : []);
    const why = reasonSentences(codes).join("; ");
    return `${statusLabel(row.before?.status)} → ${statusLabel(after.status)}${why ? ` (${why})` : ""}`;
  }
  if (row.action === "matched") return `Matched against PO and receipts: ${OUTCOME[after.outcome as string] ?? after.outcome}`;
  if (row.action === "decided") {
    const parts = [after.action === "approve" ? "Approved" : "Rejected"];
    if (after.reason) parts.push(`reason: ${after.reason}`);
    if (after.note) parts.push(`note: ${after.note}`);
    return parts.join(" · ");
  }
  return row.action.replaceAll("_", " ");
}

function AuditPanel({ id }: { id: string }) {
  const audit = useQuery({ queryKey: ["audit", id], queryFn: () => api<AuditRow[]>(`/invoices/${id}/audit`) });
  return (
    <section>
      <h2>History</h2>
      {audit.isPending ? (
        <Skeleton />
      ) : audit.isError ? (
        <ErrorBanner error={audit.error} onRetry={() => audit.refetch()} />
      ) : audit.data.length === 0 ? (
        <p className="empty">No events recorded yet.</p>
      ) : (
        <ol className="timeline">
          {audit.data.map((row) => (
            <li key={row.id}>
              <time dateTime={row.created_at}>{manila(row.created_at)}</time>
              <strong>{row.actor === "system" ? "System" : row.actor === "reviewer" ? "Reviewer" : row.actor}</strong>
              <span>{describe(row)}</span>
            </li>
          ))}
        </ol>
      )}
    </section>
  );
}
