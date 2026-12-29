import { useEffect, useState } from "react";
import { PageHeader } from "../components/ui/PageHeader";
import { api } from "../lib/api";
import { useAuth } from "../lib/auth";

type Counts = {
  residents: number;
  security: number;
  buildingManagers: number;
  buildings: number;
  units: number;
  activeInvitations: number;
  visitorsInside: number;
  visitorsToday: number;
  successfulAccessToday: number;
  rejectedAccessToday: number;
  overdueVisitors: number;
  organisationName: string | null;
};

export function AdminDashboard() {
  const { user } = useAuth();
  const [counts, setCounts] = useState<Counts | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api<Counts>("/dashboard/")
      .then(setCounts)
      .catch((err) => setError(err.message));
  }, []);

  if (error) return <p className="text-danger">{error}</p>;
  if (!counts) return <p className="text-muted">Loading…</p>;

  const cards = [
    ["Residents", counts.residents],
    ["Units", counts.units],
    ["Buildings", counts.buildings],
    ["Visitors today", counts.visitorsToday],
    ["Successful access today", counts.successfulAccessToday],
    ["Active invitations", counts.activeInvitations],
    ["Inside now", counts.visitorsInside],
    ["Overdue", counts.overdueVisitors],
    ["Security staff", counts.security],
    ["Building managers", counts.buildingManagers],
  ] as const;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Organisation overview"
        description={
          counts.organisationName ||
          user?.organisationName ||
          "Building portfolio activity for your organisation."
        }
      />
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
    </div>
  );
}
