import { QueryClient, QueryClientProvider, useQuery } from "@tanstack/react-query";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { createBrowserRouter, Link, Outlet } from "react-router";
import { RouterProvider } from "react-router/dom";
import { api } from "./api";
import { DetailPage } from "./Detail";
import { QueuePage } from "./Queue";
import "./styles.css";

// One retry, so a stopped API shows its error in seconds rather than after a long backoff.
const queryClient = new QueryClient({ defaultOptions: { queries: { retry: 1 } } });

function Layout() {
  const health = useQuery({
    queryKey: ["healthz"],
    queryFn: () => api<{ status: string }>("/healthz"),
    refetchInterval: 30_000,
  });
  return (
    <>
      <header className="topbar">
        <Link to="/" className="brand">
          Tumpak
        </Link>
        <span className={health.isError ? "health down" : "health"} role="status">
          {health.isPending ? "Checking API…" : health.isError ? "API unreachable" : `API ${health.data.status}`}
        </span>
      </header>
      <main>
        <Outlet />
      </main>
    </>
  );
}

const router = createBrowserRouter([
  {
    element: <Layout />,
    children: [
      { path: "/", element: <QueuePage /> },
      { path: "/invoices/:id", element: <DetailPage /> },
    ],
  },
]);

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <RouterProvider router={router} />
    </QueryClientProvider>
  </StrictMode>,
);
