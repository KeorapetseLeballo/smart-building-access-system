import { type FormEvent, useState } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import { BrandMark } from "../components/BrandMark";
import { homePathForRole, useAuth } from "../lib/auth";

export function LoginPage() {
  const { user, loading, login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("admin@gatepass.local");
  const [password, setPassword] = useState("Password123!");
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  if (!loading && user) {
    return <Navigate to={homePathForRole(user.role)} replace />;
  }

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setSaving(true);
    setError(null);
    try {
      const next = await login(email, password);
      navigate(homePathForRole(next.role), { replace: true });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Login failed");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-charcoal px-4">
      <form
        onSubmit={onSubmit}
        className="w-full max-w-md rounded-xl border border-grey bg-surface p-6"
      >
        <BrandMark
          tone="onLight"
          showTagline
          className="mb-4"
          markClassName="h-12 w-12"
        />
        <p className="mt-1 text-sm text-muted">
          Sign in to manage building access.
        </p>
        <label className="mt-6 block text-sm text-charcoal">
          Email
          <input
            className="mt-1 w-full rounded-md border border-grey px-3 py-3 text-base"
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
          />
        </label>
        <label className="mt-4 block text-sm text-charcoal">
          Password
          <input
            className="mt-1 w-full rounded-md border border-grey px-3 py-3 text-base"
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
          />
        </label>
        {error ? (
          <p className="mt-3 rounded-md bg-red-50 px-3 py-2 text-sm text-red-700">
            {error}
          </p>
        ) : null}
        <button
          type="submit"
          disabled={saving}
          className="mt-5 w-full rounded-md bg-bronze px-4 py-3 text-sm font-medium text-white hover:bg-bronze-dark disabled:opacity-60"
        >
          {saving ? "Signing in…" : "Sign in"}
        </button>
        <p className="mt-4 text-xs text-muted">
          Demo password Password123! — platform@gatepass.local /
          admin@gatepass.local / manager@gatepass.local /
          resident1@gatepass.local / security1@gatepass.local
        </p>
      </form>
    </div>
  );
}
