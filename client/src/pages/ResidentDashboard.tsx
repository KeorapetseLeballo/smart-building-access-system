import { type FormEvent, useEffect, useState } from "react";
import { api } from "../lib/api";

type Metrics = {
  activeInvitations: number;
  visitorsInside: number;
  invitationsRemainingToday: number;
  dailyCap: number;
  buildings: Array<{
    id: string;
    name: string;
    unitNumber: string;
    maxVisitorStayDays?: number;
  }>;
};

type Invitation = {
  id: string;
  status: string;
  invitationType: string;
  visitor: { fullName: string; phone: string | null };
  building: { name: string };
  validFrom: string;
  expiresAt: string;
};

function todayIso() {
  return new Date().toISOString().slice(0, 10);
}

export function ResidentDashboard() {
  const [metrics, setMetrics] = useState<Metrics | null>(null);
  const [invitations, setInvitations] = useState<Invitation[]>([]);
  const [code, setCode] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [visitorName, setVisitorName] = useState("");
  const [visitorPhone, setVisitorPhone] = useState("");
  const [visitStartDate, setVisitStartDate] = useState(todayIso);
  const [visitEndDate, setVisitEndDate] = useState(todayIso);

  async function refresh() {
    const [m, list] = await Promise.all([
      api<Metrics>("/resident/metrics/"),
      api<Invitation[]>("/invitations/?scope=active"),
    ]);
    setMetrics(m);
    setInvitations(list);
  }

  useEffect(() => {
    refresh().catch((err) => setError(err.message));
  }, []);

  async function createInvite(event: FormEvent) {
    event.preventDefault();
    if (!metrics?.buildings[0]) return;
    setError(null);
    if (visitEndDate < visitStartDate) {
      setError("End date must be on or after start date");
      return;
    }
    const maxDays = metrics.buildings[0].maxVisitorStayDays ?? 7;
    const start = new Date(`${visitStartDate}T00:00:00`);
    const end = new Date(`${visitEndDate}T00:00:00`);
    const stayDays =
      Math.floor((end.getTime() - start.getTime()) / (24 * 60 * 60 * 1000)) + 1;
    if (stayDays > maxDays) {
      setError(`Stay cannot exceed ${maxDays} days for this building`);
      return;
    }
    try {
      const result = await api<{ code: string }>("/invitations/", {
        method: "POST",
        body: JSON.stringify({
          buildingId: metrics.buildings[0].id,
          visitorFullName: visitorName,
          visitorPhone,
          visitStartDate,
          visitEndDate,
        }),
      });
      setCode(result.code);
      setVisitorName("");
      setVisitorPhone("");
      await refresh();
    } catch (err) {
      const message = err instanceof Error ? err.message : "Failed";
      setError(
        /permission|only residents/i.test(message)
          ? "This action needs a resident login. Sign out and use resident1@gatepass.local (Password123!)."
          : message,
      );
    }
  }

  return (
    <div className="space-y-6">
      {error ? <p className="text-sm text-red-600">{error}</p> : null}
      {code ? (
        <div className="rounded-xl border border-grey border-l-4 border-l-bronze bg-offwhite p-4">
          <p className="text-sm text-muted">Share this code once</p>
          <p className="mt-2 font-mono text-3xl tracking-widest text-charcoal">
            {code}
          </p>
        </div>
      ) : null}

      <div className="grid gap-4 sm:grid-cols-3">
        <Stat label="Active" value={metrics?.activeInvitations ?? "—"} />
        <Stat label="Inside" value={metrics?.visitorsInside ?? "—"} />
        <Stat
          label="Remaining today"
          value={metrics?.invitationsRemainingToday ?? "—"}
        />
      </div>

      <form
        onSubmit={createInvite}
        className="space-y-3 rounded-xl border border-grey bg-surface p-5"
      >
        <h2 className="font-semibold">Create visitor invitation</h2>
        <input
          className="w-full rounded-md border border-grey px-3 py-3"
          placeholder="Visitor name"
          value={visitorName}
          onChange={(e) => setVisitorName(e.target.value)}
          required
        />
        <input
          className="w-full rounded-md border border-grey px-3 py-3"
          placeholder="Guest mobile (e.g. 082 123 4567)"
          value={visitorPhone}
          onChange={(e) => setVisitorPhone(e.target.value)}
          inputMode="tel"
          required
        />
        <div className="grid gap-3 sm:grid-cols-2">
          <label className="block text-sm">
            Start date
            <input
              className="mt-1 w-full rounded-md border border-grey px-3 py-3"
              type="date"
              value={visitStartDate}
              onChange={(e) => setVisitStartDate(e.target.value)}
              required
            />
          </label>
          <label className="block text-sm">
            End date
            <input
              className="mt-1 w-full rounded-md border border-grey px-3 py-3"
              type="date"
              value={visitEndDate}
              onChange={(e) => setVisitEndDate(e.target.value)}
              required
            />
          </label>
        </div>
        <p className="text-xs text-muted">
          Max stay {metrics?.buildings[0]?.maxVisitorStayDays ?? 7} days. Code
          expires after midnight on the end date.
        </p>
        <button
          type="submit"
          className="w-full rounded-md bg-bronze hover:bg-bronze-dark px-4 py-3 text-white"
        >
          Generate code
        </button>
      </form>

      <div className="space-y-3">
        <h2 className="font-semibold">Active invitations</h2>
        {invitations.length === 0 ? (
          <p className="text-sm text-muted">None yet.</p>
        ) : (
          invitations.map((inv) => (
            <div
              key={inv.id}
              className="rounded-xl border border-grey bg-surface p-4"
            >
              <p className="font-medium">{inv.visitor.fullName}</p>
              {inv.visitor.phone ? (
                <p className="text-sm text-muted">{inv.visitor.phone}</p>
              ) : null}
              <p className="text-sm text-muted">
                {inv.building.name} · {inv.status} · {inv.invitationType}
              </p>
              <p className="text-xs text-muted">
                {new Date(inv.validFrom).toLocaleDateString()} –{" "}
                {new Date(inv.expiresAt).toLocaleDateString()}
              </p>
            </div>
          ))
        )}
      </div>
    </div>
  );
}

function Stat({ label, value }: { label: string; value: string | number }) {
  return (
    <div className="rounded-xl border border-grey bg-surface p-4">
      <p className="text-sm text-muted">{label}</p>
      <p className="mt-2 text-2xl font-semibold">{value}</p>
    </div>
  );
}
