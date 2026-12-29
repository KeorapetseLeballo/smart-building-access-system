import { type FormEvent, useState } from "react";
import { PageHeader } from "../components/ui/PageHeader";
import { StatusBadge } from "../components/ui/StatusBadge";
import { useToast } from "../components/ui/ToastProvider";
import { useResidentPortal } from "../hooks/useResidentPortal";
import { api } from "../lib/api";

function todayIso() {
  return new Date().toISOString().slice(0, 10);
}

export function ResidentDashboard() {
  const { metrics, invitations, error, setError, loading, refresh } =
    useResidentPortal();
  const { push } = useToast();
  const [code, setCode] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const [visitorName, setVisitorName] = useState("");
  const [visitorPhone, setVisitorPhone] = useState("");
  const [visitStartDate, setVisitStartDate] = useState(todayIso);
  const [visitEndDate, setVisitEndDate] = useState(todayIso);

  const [driverName, setDriverName] = useState("Delivery driver");
  const [deliveryType, setDeliveryType] = useState<"DELIVERY" | "UBER">("DELIVERY");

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
    setBusy(true);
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
      push("Visitor invitation created", "success");
      await refresh();
    } catch (err) {
      const message = err instanceof Error ? err.message : "Failed";
      setError(message);
      push(message, "error");
    } finally {
      setBusy(false);
    }
  }

  async function createDelivery(event: FormEvent) {
    event.preventDefault();
    if (!metrics?.buildings[0]) return;
    setBusy(true);
    setError(null);
    try {
      const result = await api<{ code: string }>("/invitations/", {
        method: "POST",
        body: JSON.stringify({
          kind: "delivery",
          buildingId: metrics.buildings[0].id,
          invitationType: deliveryType,
          driverName,
        }),
      });
      setCode(result.code);
      push("Delivery access code created", "success");
      await refresh();
    } catch (err) {
      const message = err instanceof Error ? err.message : "Failed";
      setError(message);
      push(message, "error");
    } finally {
      setBusy(false);
    }
  }

  async function copyCode() {
    if (!code) return;
    try {
      await navigator.clipboard.writeText(code);
      push("Code copied", "success");
    } catch {
      push("Could not copy automatically. Copy the visible code manually.", "error");
    }
  }

  const deliveryMins = metrics?.buildings[0]?.deliveryValidityMinutes ?? 20;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Welcome"
        description="Invite visitors or create short-lived delivery access for your unit."
      />

      {error ? <p className="text-sm text-danger">{error}</p> : null}
      {loading ? <p className="text-sm text-muted">Loading…</p> : null}

      {code ? (
        <div className="rounded-xl border border-grey border-l-4 border-l-bronze bg-offwhite p-4">
          <p className="text-sm text-muted">Share this code once</p>
          <p className="mt-2 font-mono text-3xl tracking-widest text-charcoal">
            {code}
          </p>
          <button
            type="button"
            className="mt-3 rounded-md border border-grey px-3 py-2 text-sm"
            onClick={() => void copyCode()}
          >
            Copy code
          </button>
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

      <div className="grid gap-4 lg:grid-cols-2">
        <form
          onSubmit={createInvite}
          className="space-y-3 rounded-xl border border-grey bg-surface p-5"
        >
          <h2 className="font-semibold">Invite a visitor</h2>
          <label className="block text-sm">
            Visitor name
            <input
              className="mt-1 w-full rounded-md border border-grey px-3 py-3"
              value={visitorName}
              onChange={(e) => setVisitorName(e.target.value)}
              required
            />
          </label>
          <label className="block text-sm">
            Guest mobile
            <input
              className="mt-1 w-full rounded-md border border-grey px-3 py-3"
              placeholder="082 123 4567"
              value={visitorPhone}
              onChange={(e) => setVisitorPhone(e.target.value)}
              inputMode="tel"
              required
            />
          </label>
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
            Max stay {metrics?.buildings[0]?.maxVisitorStayDays ?? 7} days.
          </p>
          <button
            type="submit"
            disabled={busy}
            className="w-full rounded-md bg-bronze px-4 py-3 text-white hover:bg-bronze-dark disabled:opacity-60"
          >
            Generate visitor code
          </button>
        </form>

        <form
          onSubmit={createDelivery}
          className="space-y-3 rounded-xl border border-grey bg-surface p-5"
        >
          <h2 className="font-semibold">Delivery / ride-share access</h2>
          <label className="block text-sm">
            Type
            <select
              className="mt-1 w-full rounded-md border border-grey px-3 py-3"
              value={deliveryType}
              onChange={(e) =>
                setDeliveryType(e.target.value as "DELIVERY" | "UBER")
              }
            >
              <option value="DELIVERY">Delivery</option>
              <option value="UBER">Ride-share</option>
            </select>
          </label>
          <label className="block text-sm">
            Driver name (optional)
            <input
              className="mt-1 w-full rounded-md border border-grey px-3 py-3"
              value={driverName}
              onChange={(e) => setDriverName(e.target.value)}
            />
          </label>
          <p className="text-xs text-muted">
            Code expires in about {deliveryMins} minutes.
          </p>
          <button
            type="submit"
            disabled={busy}
            className="w-full rounded-md border border-bronze px-4 py-3 text-bronze hover:bg-info-bg disabled:opacity-60"
          >
            Generate temporary code
          </button>
        </form>
      </div>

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
              <div className="flex flex-wrap items-center justify-between gap-2">
                <p className="font-medium">{inv.visitor.fullName}</p>
                <StatusBadge status={inv.status} />
              </div>
              {inv.visitor.phone ? (
                <p className="text-sm text-muted">{inv.visitor.phone}</p>
              ) : null}
              <p className="text-sm text-muted">
                {inv.building.name} · {inv.invitationType.replaceAll("_", " ")}
              </p>
              <p className="text-xs text-muted">
                Valid from {new Date(inv.validFrom).toLocaleString()} · Expires{" "}
                {new Date(inv.expiresAt).toLocaleString()}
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
