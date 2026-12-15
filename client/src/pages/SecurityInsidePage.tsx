import { useEffect, useState } from "react";
import { api } from "../lib/api";
import {
  getRememberedBuildingId,
  rememberBuildingId,
} from "../lib/buildingFilter";

type Row = {
  invitationId: string;
  visitor: { fullName: string; phone: string | null };
  building: { id: string; name: string };
  resident: { fullName: string; unitNumber: string | null };
  expiresAt: string;
  isOverdue: boolean;
};

type Building = { id: string; name: string };

export function SecurityInsidePage() {
  const [buildingId, setBuildingId] = useState(getRememberedBuildingId);
  const [buildings, setBuildings] = useState<Building[]>([]);
  const [items, setItems] = useState<Row[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<string | null>(null);

  async function load() {
    const qs = buildingId ? `?buildingId=${encodeURIComponent(buildingId)}` : "";
    const [list, metrics] = await Promise.all([
      api<{ items: Row[] }>(`/security/inside/${qs}`),
      api<{ buildings: Building[] }>(`/security/metrics/`),
    ]);
    setItems(list.items);
    setBuildings(metrics.buildings);
  }

  useEffect(() => {
    load().catch((err) => setError(err.message));
  }, [buildingId]);

  async function recordExit(invitationId: string) {
    setBusyId(invitationId);
    setError(null);
    try {
      await api(`/security/invitations/${invitationId}/exit/`, {
        method: "POST",
        body: JSON.stringify({}),
      });
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Exit failed");
    } finally {
      setBusyId(null);
    }
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-3">
        <h2 className="font-semibold text-charcoal">Currently inside</h2>
        <select
          className="rounded-md border border-grey px-3 py-3"
          value={buildingId}
          onChange={(e) => {
            setBuildingId(e.target.value);
            rememberBuildingId(e.target.value);
          }}
        >
          <option value="">All assigned</option>
          {buildings.map((b) => (
            <option key={b.id} value={b.id}>
              {b.name}
            </option>
          ))}
        </select>
      </div>
      {error ? <p className="text-sm text-red-600">{error}</p> : null}
      <div className="space-y-3">
        {items.length === 0 ? (
          <p className="text-sm text-muted">No visitors inside</p>
        ) : (
          items.map((row) => (
            <div
              key={row.invitationId}
              className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-grey bg-surface p-4"
            >
              <div>
                <p className="font-medium text-charcoal">{row.visitor.fullName}</p>
                <p className="text-sm text-muted">
                  {row.building.name} · {row.resident.fullName}
                  {row.resident.unitNumber ? ` · ${row.resident.unitNumber}` : ""}
                </p>
                <p
                  className={`text-xs ${
                    row.isOverdue ? "text-amber-700" : "text-muted"
                  }`}
                >
                  Expires {new Date(row.expiresAt).toLocaleString()}
                  {row.isOverdue ? " · overdue" : ""}
                </p>
              </div>
              {row.isOverdue ? (
                <button
                  type="button"
                  disabled={busyId === row.invitationId}
                  className="rounded-md bg-charcoal px-4 py-3 text-sm text-white disabled:opacity-60"
                  onClick={() => recordExit(row.invitationId)}
                >
                  Record exit
                </button>
              ) : (
                <p className="text-xs text-muted">
                  Confirm leave on Verify with guest code
                </p>
              )}
            </div>
          ))
        )}
      </div>
    </div>
  );
}
