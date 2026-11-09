import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useNavigate } from "react-router";
import { postJson, setToken } from "./api";
import { ErrorBanner } from "./ui";

export function LoginPage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const login = useMutation({
    mutationFn: (credentials: { email: string; password: string }) =>
      postJson<{ access_token: string }>("/auth/login", credentials),
    onSuccess: (body) => {
      setToken(body.access_token);
      // Nothing cached from a previous login may show for this one.
      queryClient.clear();
      navigate("/", { replace: true });
    },
  });

  return (
    <main className="login">
      <form
        className="card"
        onSubmit={(e) => {
          e.preventDefault();
          const form = new FormData(e.currentTarget);
          login.mutate({ email: String(form.get("email")), password: String(form.get("password")) });
        }}
      >
        <h1>Log in to Tumpak</h1>
        <label className="field">
          Email
          <input name="email" type="email" autoComplete="username" required />
        </label>
        <label className="field">
          Password
          <input name="password" type="password" autoComplete="current-password" required />
        </label>
        {login.isError && <ErrorBanner error={login.error} />}
        <button className="primary" type="submit" disabled={login.isPending}>
          {login.isPending ? "Logging in…" : "Log in"}
        </button>
      </form>
    </main>
  );
}
