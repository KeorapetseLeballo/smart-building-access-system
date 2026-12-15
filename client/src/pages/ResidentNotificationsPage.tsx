import { useEffect, useState } from "react";
import { api } from "../lib/api";
import type { AppNotification } from "../types/notifications";

export function ResidentNotificationsPage() {
  const [items, setItems] = useState<AppNotification[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function load() {
    const list = await api<AppNotification[]>("/notifications/");
    setItems(list);
  }

  useEffect(() => {
    load().catch((err) => setError(err.message));
  }, []);

  async function markOne(id: string) {
    setBusy(true);
    setError(null);
    try {
      await api(`/notifications/${id}/read/`, { method: "POST", body: "{}" });
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed");
    } finally {
      setBusy(false);
    }
  }

  async function markAll() {
    setBusy(true);
    setError(null);
    try {
      await api("/notifications/read-all/", { method: "POST", body: "{}" });
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 className="font-semibold text-charcoal">Notifications</h2>
        <button
          type="button"
          disabled={busy || items.every((n) => n.readAt)}
          onClick={markAll}
          className="rounded-md border border-grey px-3 py-2 text-sm disabled:opacity-50"
        >
          Mark all read
        </button>
      </div>
      {error ? <p className="text-sm text-red-600">{error}</p> : null}
      {items.length === 0 ? (
        <p className="text-sm text-muted">No notifications yet.</p>
      ) : (
        <div className="space-y-3">
          {items.map((n) => (
            <button
              key={n.id}
              type="button"
              disabled={busy || !!n.readAt}
              onClick={() => markOne(n.id)}
              className={`w-full rounded-xl border p-4 text-left ${
                n.readAt
                  ? "border-grey bg-surface"
                  : "border-bronze/40 bg-offwhite"
              }`}
            >
              <p className="font-medium text-charcoal">{n.title}</p>
              <p className="mt-1 text-sm text-muted">{n.body}</p>
              <p className="mt-2 text-xs text-muted">
                {new Date(n.createdAt).toLocaleString()}
                {n.readAt ? "" : " · unread"}
              </p>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
