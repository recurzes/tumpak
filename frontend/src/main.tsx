import { QueryClient, QueryClientProvider, useQuery, useQueryClient } from "@tanstack/react-query";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { createBrowserRouter, Link, Navigate, Outlet, useNavigate } from "react-router";
import { RouterProvider } from "react-router/dom";
import { api, getToken, setToken, type Me } from "./api";
import { DetailPage } from "./Detail";
import { LoginPage } from "./Login";
import { QueuePage } from "./Queue";
import "./styles.css";

// One retry, so a stopped API shows its error in seconds rather than after a long backoff.
const queryClient = new QueryClient({ defaultOptions: { queries: { retry: 1 } } });

function Layout() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const loggedIn = getToken() !== null;
  const health = useQuery({
    queryKey: ["healthz"],
    queryFn: () => api<{ status: string }>("/healthz"),
    refetchInterval: 30_000,
  });
  const me = useQuery({ queryKey: ["me"], queryFn: () => api<Me>("/me"), enabled: loggedIn });

  if (!loggedIn) return <Navigate to="/login" replace />;
  const logout = () => {
    setToken(null);
    queryClient.clear();
    navigate("/login");
  };
  return (
    <>
      <header className="topbar">
        <Link to="/" className="brand">
          Tumpak
        </Link>
        <span className={health.isError ? "health down" : "health"} role="status">
          {health.isPending ? "Checking API…" : health.isError ? "API unreachable" : `API ${health.data.status}`}
        </span>
        <span className="user">
          {me.data && `${me.data.email} · ${me.data.role}`}
          <button type="button" onClick={logout}>
            Log out
          </button>
        </span>
      </header>
      <main>
        <Outlet />
      </main>
    </>
  );
}

const router = createBrowserRouter([
  { path: "/login", element: <LoginPage /> },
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
