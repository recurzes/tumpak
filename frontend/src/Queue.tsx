import { useInfiniteQuery, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router";
import { api, fetchBlob, request, type InvoiceSummary } from "./api";
import { peso, reasonSentences } from "./format";
import { ErrorBanner, ReasonBadges, Skeleton, StatusTag } from "./ui";

// "All" isn't in the spec's four tabs: it's where queued, rejected and duplicate invoices show.
const TABS = [
  { key: "exception", label: "Exceptions" },
  { key: "awaiting_receipt", label: "Awaiting receipt" },
  { key: "approved", label: "Approved" },
  { key: "extraction_failed", label: "Failed" },
  { key: "all", label: "All" },
];

interface Page {
  items: InvoiceSummary[];
  next_cursor: string | null;
}

export function QueuePage() {
  const [params, setParams] = useSearchParams();
  const tab = TABS.find((t) => t.key === params.get("tab")) ?? TABS[0];
  const navigate = useNavigate();

  const invoices = useInfiniteQuery({
    queryKey: ["invoices", tab.key],
    queryFn: ({ pageParam }) => {
      const query = new URLSearchParams({ limit: "50" });
      if (tab.key !== "all") query.set("status", tab.key);
      if (pageParam) query.set("cursor", pageParam);
      return api<Page>(`/invoices?${query}`);
    },
    initialPageParam: null as string | null,
    getNextPageParam: (last) => last.next_cursor,
  });
  const rows = invoices.data?.pages.flatMap((p) => p.items) ?? [];

  return (
    <>
      <div className="toolbar">
        <div className="heading">
          <h1>Invoices</h1>
          <FailedCount />
        </div>
        <UploadButton />
      </div>
      <ExportPanel />

      <nav className="tabs" aria-label="Invoice status">
        {TABS.map((t) => (
          <button
            key={t.key}
            type="button"
            aria-current={t.key === tab.key ? "page" : undefined}
            onClick={() => setParams({ tab: t.key })}
          >
            {t.label}
          </button>
        ))}
      </nav>

      {invoices.isError && <ErrorBanner error={invoices.error} onRetry={() => invoices.refetch()} />}
      {invoices.isPending ? (
        <Skeleton lines={6} />
      ) : invoices.isSuccess && rows.length === 0 ? (
        <p className="empty">Nothing in {tab.label} right now.</p>
      ) : (
        rows.length > 0 && (
          <table className="queue">
            <thead>
              <tr>
                <th>Invoice</th>
                <th>Vendor</th>
                <th>PO</th>
                <th>Date</th>
                <th className="num">Total</th>
                <th>Status</th>
                <th>Why</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((inv) => (
                <tr key={inv.id} onClick={() => navigate(`/invoices/${inv.id}`)}>
                  <td>
                    <Link to={`/invoices/${inv.id}`}>{inv.invoice_number ?? `#${inv.id}`}</Link>
                  </td>
                  <td>{inv.vendor_name ?? "Unknown vendor"}</td>
                  <td>{inv.po_number ?? "—"}</td>
                  <td>{inv.invoice_date ?? "—"}</td>
                  <td className="num">{peso(inv.total)}</td>
                  <td>
                    <StatusTag status={inv.status} />
                  </td>
                  <td>
                    <ReasonBadges sentences={reasonSentences(inv.reason_codes)} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )
      )}
      {invoices.hasNextPage && (
        <button type="button" onClick={() => invoices.fetchNextPage()} disabled={invoices.isFetchingNextPage}>
          {invoices.isFetchingNextPage ? "Loading…" : "Load more"}
        </button>
      )}
    </>
  );
}

// Under ["invoices"], so an upload or a decision refreshes it with the list.
function FailedCount() {
  const counts = useQuery({
    queryKey: ["invoices", "counts"],
    queryFn: () => api<Record<string, number>>("/invoices/counts"),
  });
  const failed = counts.data?.extraction_failed ?? 0;
  if (!failed) return null;
  return (
    <Link className="failed-count" to="/?tab=extraction_failed">
      {failed} failed
    </Link>
  );
}

function UploadButton() {
  const queryClient = useQueryClient();
  const upload = useMutation({
    mutationFn: (file: File) => {
      const body = new FormData();
      body.append("file", file);
      return request<{ invoice_id: number }>("/invoices/upload", { method: "POST", body });
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["invoices"] }),
  });

  return (
    <div className="upload">
      <label className="button">
        {upload.isPending ? "Uploading…" : "Upload PDF"}
        <input
          type="file"
          accept="application/pdf"
          className="visually-hidden"
          disabled={upload.isPending}
          onChange={(e) => {
            const file = e.target.files?.[0];
            if (file) upload.mutate(file);
            e.target.value = "";
          }}
        />
      </label>
      {upload.isSuccess && (
        <span className="notice" role="status">
          {upload.data.status === 202 ? "Queued for reading as " : "Already received as "}
          <Link to={`/invoices/${upload.data.body.invoice_id}`}>invoice #{upload.data.body.invoice_id}</Link>. See the
          All tab.
        </span>
      )}
      {upload.isError && <ErrorBanner error={upload.error} />}
    </div>
  );
}

// The local calendar date, which the exports read as a Manila day.
const isoDate = (d: Date) => new Date(d.getTime() - d.getTimezoneOffset() * 60_000).toISOString().slice(0, 10);

function ExportPanel() {
  const today = new Date();
  const [from, setFrom] = useState(isoDate(new Date(today.getFullYear(), today.getMonth(), 1)));
  const [to, setTo] = useState(isoDate(today));
  const ready = from && to && from <= to;
  const [error, setError] = useState<Error | null>(null);
  const download = async (name: string) => {
    setError(null);
    try {
      const url = URL.createObjectURL(await fetchBlob(`/exports/${name}.csv?from=${from}&to=${to}`));
      const link = document.createElement("a");
      link.href = url;
      link.download = `${name}.csv`;
      link.click();
      setTimeout(() => URL.revokeObjectURL(url));
    } catch (e) {
      setError(e as Error);
    }
  };

  return (
    <fieldset className="exports">
      <legend>Export CSV (Manila dates, both days included)</legend>
      <label>
        From <input type="date" value={from} onChange={(e) => setFrom(e.target.value)} />
      </label>
      <label>
        To <input type="date" value={to} onChange={(e) => setTo(e.target.value)} />
      </label>
      {ready ? (
        <>
          <button type="button" onClick={() => download("approved")}>
            Approved invoices
          </button>
          <button type="button" onClick={() => download("audit")}>
            Audit log
          </button>
        </>
      ) : (
        <span className="hint">Pick a start date on or before the end date.</span>
      )}
      {error && <ErrorBanner error={error} />}
    </fieldset>
  );
}
