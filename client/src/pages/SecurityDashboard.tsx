import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../lib/api";
import {
  getRememberedBuildingId,
  rememberBuildingId,
} from "../lib/buildingFilter";

type Metrics = {
  buildings: { id: string; name: string }[];
  selectedBuildingId: string | null;
  visitorsInside: number;
  entriesToday: number;
  exitsToday: number;
  overdueCount: number;
  recentActivity: {
    id: string;
    eventType: string;
    eventTimestamp: string;
    visitor: { fullName: string };
    building: { name: string };
  }[];
};

export function SecurityDashboard() {
  const [buildingId, setBuildingId] = useState(getRememberedBuildingId);
  const [metrics, setMetrics] = useState<Metrics | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const qs = buildingId ? `?buildingId=${encodeURIComponent(buildingId)}` : "";
    api<Metrics>(`/security/metrics/${qs}`)
      .then(setMetrics)
      .catch((err) => setError(err.message));
  }, [buildingId]);

  function onBuildingChange(value: string) {
    setBuildingId(value);
    rememberBuildingId(value);
  }

  if (error) return <p className="text-red-600">{error}</p>;
  if (!metrics) return <p className="text-muted">Loading…</p>;

  const cards = [
    ["Inside now", metrics.visitorsInside, "/security/inside"],
    ["Entries today", metrics.entriesToday, "/security/verify"],
    ["Exits today", metrics.exitsToday, "/security/inside"],
    ["Overdue", metrics.overdueCount, "/security/overdue"],
  ] as const;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center gap-3">
        <label className="text-sm text-muted">Building filter</label>
        <select
          className="rounded-md border border-grey px-3 py-3"
          value={buildingId}
          onChange={(e) => onBuildingChange(e.target.value)}
        >
          <option value="">All assigned buildings</option>
          {metrics.buildings.map((b) => (
            <option key={b.id} value={b.id}>
              {b.name}
            </option>
          ))}
        </select>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {cards.map(([label, value, to]) => (
          <Link
            key={label}
            to={to}
            className="rounded-xl border border-grey bg-surface p-5 transition hover:border-bronze"
          >
            <p className="text-sm text-muted">{label}</p>
            <p className="mt-2 text-3xl font-semibold text-charcoal">{value}</p>
          </Link>
        ))}
      </div>

      <section className="rounded-xl border border-grey bg-surface p-5">
        <h2 className="font-semibold text-charcoal">Recent activity</h2>
        <ul className="mt-4 divide-y divide-grey">
          {metrics.recentActivity.length === 0 ? (
            <li className="py-3 text-sm text-muted">No activity yet</li>
          ) : (
            metrics.recentActivity.map((event) => (
              <li key={event.id} className="flex flex-wrap justify-between gap-2 py-3 text-sm">
                <span>
                  <span className="font-medium">{event.visitor.fullName}</span>
                  {" · "}
                  {event.eventType}
                  {" · "}
                  {event.building.name}
                </span>
                <span className="text-muted">
                  {new Date(event.eventTimestamp).toLocaleString()}
                </span>
              </li>
            ))
          )}
        </ul>
      </section>
    </div>
  );
}
