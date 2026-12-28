import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { PageHeader } from "../components/ui/PageHeader";
import { api } from "../lib/api";

type Counts = {
  residents: number;
  units: number;
  visitorsToday: number;
  successfulAccessToday: number;
  activeInvitations: number;
  overdueVisitors: number;
  buildings: number;
};

type Building = { id: string; name: string; address: string };

export function ManagerDashboard() {
  const [counts, setCounts] = useState<Counts | null>(null);
  const [buildings, setBuildings] = useState<Building[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([api<Counts>("/dashboard/"), api<Building[]>("/buildings/")])
      .then(([c, b]) => {
        setCounts(c);
        setBuildings(b);
      })
      .catch((err) => setError(err.message));
  }, []);

  if (error) return <p className="text-danger">{error}</p>;
  if (!counts) return <p className="text-muted">Loading…</p>;

  const cards = [
    ["Residents", counts.residents],
    ["Units", counts.units],
    ["Visitors today", counts.visitorsToday],
    ["Successful access", counts.successfulAccessToday],
    ["Active invitations", counts.activeInvitations],
    ["Overdue", counts.overdueVisitors],
  ] as const;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Building manager"
        description="Metrics and operations for your assigned buildings."
      />
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
        {cards.map(([label, value]) => (
          <div key={label} className="rounded-xl border border-grey bg-surface p-5">
            <p className="text-sm text-muted">{label}</p>
            <p className="mt-2 text-3xl font-semibold">{value}</p>
          </div>
        ))}
      </div>
      <section className="rounded-xl border border-grey bg-surface p-5">
        <div className="flex items-center justify-between">
          <h3 className="font-semibold">Assigned buildings</h3>
          <Link to="/manager/buildings" className="text-sm text-bronze">
            Manage
          </Link>
        </div>
        <ul className="mt-4 divide-y divide-grey">
          {buildings.map((b) => (
            <li key={b.id} className="py-3">
              <p className="font-medium">{b.name}</p>
              <p className="text-sm text-muted">{b.address}</p>
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}
