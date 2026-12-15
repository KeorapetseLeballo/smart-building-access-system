import { useEffect, useState } from "react";
import { api } from "../lib/api";

type Counts = {
  residents: number;
  security: number;
  buildings: number;
  activeInvitations: number;
  visitorsInside: number;
  overdueVisitors: number;
};

export function AdminDashboard() {
  const [counts, setCounts] = useState<Counts | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api<Counts>("/dashboard/")
      .then(setCounts)
      .catch((err) => setError(err.message));
  }, []);

  if (error) return <p className="text-red-600">{error}</p>;
  if (!counts) return <p className="text-muted">Loading…</p>;

  const cards = [
    ["Residents", counts.residents],
    ["Security", counts.security],
    ["Buildings", counts.buildings],
    ["Active invitations", counts.activeInvitations],
    ["Visitors inside", counts.visitorsInside],
    ["Overdue visitors", counts.overdueVisitors],
  ] as const;

  return (
    <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
      {cards.map(([label, value]) => (
        <div
          key={label}
          className="rounded-xl border border-grey bg-surface p-5"
        >
          <p className="text-sm text-muted">{label}</p>
          <p className="mt-2 text-3xl font-semibold text-charcoal">{value}</p>
        </div>
      ))}
    </div>
  );
}
