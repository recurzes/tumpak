// Money and quantities arrive as strings so they are never rounded through a float.
export const API_URL = import.meta.env.VITE_API_URL ?? "/api";

export type Status =
  | "queued"
  | "processing"
  | "extracted"
  | "extraction_failed"
  | "awaiting_receipt"
  | "exception"
  | "approved"
  | "rejected"
  | "duplicate";

export interface InvoiceSummary {
  id: number;
  vendor_name: string | null;
  invoice_number: string | null;
  po_number: string | null;
  invoice_date: string | null;
  subtotal: string | null;
  tax: string | null;
  total: string | null;
  status: Status;
  version: number;
  duplicate_of_id: number | null;
  created_at: string;
  reason_codes: string[];
}

export interface InvoiceLine {
  line_number: number;
  sku: string;
  description: string;
  quantity: string;
  unit_price: string;
  amount: string;
}

export interface POLine {
  line_number: number;
  sku: string;
  description: string;
  quantity: string;
  unit_price: string;
}

export interface Receipt {
  receipt_number: string;
  received_date: string;
  lines: { sku: string; quantity: string }[];
}

export interface MatchDetail {
  reason_code: string;
  sku: string | null;
  expected: string | null;
  actual: string | null;
}

export interface InvoiceDetail extends InvoiceSummary {
  lines: InvoiceLine[];
  purchase_order: { po_number: string; vendor_name: string; order_date: string; lines: POLine[] } | null;
  receipts: Receipt[];
  match_result: { outcome: string; details: MatchDetail[] } | null;
  decision: { action: string; note: string | null; reason: string | null; created_at: string } | null;
}

export interface AuditRow {
  id: number;
  created_at: string;
  actor: string;
  action: string;
  before: Record<string, unknown> | null;
  after: Record<string, unknown> | null;
}

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message);
  }
}

export interface Me {
  id: number;
  email: string;
  role: "reviewer" | "admin";
  tenant_id: number;
}

// localStorage so a refresh keeps the login; the token expires after 8 hours anyway.
const TOKEN_KEY = "tumpak.token";

export function getToken(): string | null {
  try {
    return localStorage.getItem(TOKEN_KEY);
  } catch {
    return null;
  }
}

export function setToken(token: string | null) {
  try {
    if (token) localStorage.setItem(TOKEN_KEY, token);
    else localStorage.removeItem(TOKEN_KEY);
  } catch {
    // Blocked storage: the login just won't survive a refresh.
  }
}

/** fetch with the login token. A 401 means the login is gone, so it's back to the login page. */
async function authFetch(path: string, init?: RequestInit): Promise<Response> {
  const headers = new Headers(init?.headers);
  const token = getToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  let response: Response;
  try {
    response = await fetch(API_URL + path, { ...init, headers });
  } catch {
    throw new ApiError("Can't reach the server. Check that the API is running.", 0);
  }
  if (response.status === 401 && path !== "/auth/login") {
    setToken(null);
    window.location.assign("/login");
  }
  return response;
}

export const api = <T>(path: string, init?: RequestInit) => request<T>(path, init).then((r) => r.body);

export async function request<T>(path: string, init?: RequestInit): Promise<{ status: number; body: T }> {
  const response = await authFetch(path, init);
  const body = await response.json().catch(() => null);
  if (!response.ok) {
    // FastAPI puts its message in `detail` (a list for validation errors); a dead proxy target has none.
    const detail = typeof body?.detail === "string" ? body.detail : body?.detail?.[0]?.msg;
    throw new ApiError(
      detail ?? `The server didn't answer properly (HTTP ${response.status}). Is the API running?`,
      response.status,
    );
  }
  return { status: response.status, body: body as T };
}

/** For files: links can't carry the login header, so they are fetched and handed over as a blob. */
export async function fetchBlob(path: string): Promise<Blob> {
  const response = await authFetch(path);
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new ApiError(
      typeof body?.detail === "string" ? body.detail : `Download failed (HTTP ${response.status})`,
      response.status,
    );
  }
  return response.blob();
}

export const postJson = <T>(path: string, data: unknown) =>
  api<T>(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
