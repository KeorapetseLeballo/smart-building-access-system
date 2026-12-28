import { type FormEvent, useEffect, useState } from "react";
import { api } from "../lib/api";
import { useAuth } from "../lib/auth";

type Building = {
  id: string;
  name: string;
  address: string;
  isActive: boolean;
  accessPolicy?: {
    maxInvitationsPerDay: number;
    deliveryValidityMinutes: number;
    maxVisitorStayDays?: number;
  };
  residentsCount?: number;
};

export function BuildingsPage() {
  const { user } = useAuth();
  const canCreate =
    user?.role === "ADMIN" || user?.role === "PLATFORM_SUPER_ADMIN";
  const [buildings, setBuildings] = useState<Building[]>([]);
  const [name, setName] = useState("");
  const [address, setAddress] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [policyBuildingId, setPolicyBuildingId] = useState<string | null>(null);
  const [maxInvites, setMaxInvites] = useState("5");
  const [deliveryMins, setDeliveryMins] = useState("20");
  const [maxStayDays, setMaxStayDays] = useState("7");

  async function load() {
    const data = await api<Building[]>("/buildings/");
    setBuildings(data);
  }

  useEffect(() => {
    load().catch((err) => setError(err.message));
  }, []);

  async function onCreate(event: FormEvent) {
    event.preventDefault();
    setError(null);
    try {
      await api("/buildings/", {
        method: "POST",
        body: JSON.stringify({ name, address }),
      });
      setName("");
      setAddress("");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed");
    }
  }

  async function savePolicy(event: FormEvent) {
    event.preventDefault();
    if (!policyBuildingId) return;
    setError(null);
    try {
      await api(`/buildings/${policyBuildingId}/access-policy/`, {
        method: "PATCH",
        body: JSON.stringify({
          maxInvitationsPerDay: Number(maxInvites),
          deliveryValidityMinutes: Number(deliveryMins),
          maxVisitorStayDays: Number(maxStayDays),
        }),
      });
      setPolicyBuildingId(null);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed");
    }
  }

  return (
    <div
      className={`grid gap-6 ${canCreate ? "lg:grid-cols-[360px_1fr]" : ""}`}
    >
      {canCreate && (
        <form
          onSubmit={onCreate}
          className="space-y-3 rounded-xl border border-grey bg-surface p-5"
        >
          <h2 className="font-semibold text-charcoal">Add building</h2>
          <input
            className="w-full rounded-md border border-grey px-3 py-3"
            placeholder="Name"
            value={name}
            onChange={(e) => setName(e.target.value)}
            required
          />
          <input
            className="w-full rounded-md border border-grey px-3 py-3"
            placeholder="Address"
            value={address}
            onChange={(e) => setAddress(e.target.value)}
            required
          />
          <button
            type="submit"
            className="w-full rounded-md bg-bronze hover:bg-bronze-dark px-4 py-3 text-white"
          >
            Create
          </button>
        </form>
      )}

      <div className="space-y-3">
        {error ? <p className="text-sm text-red-600">{error}</p> : null}
        {buildings.map((building) => (
          <div
            key={building.id}
            className="rounded-xl border border-grey bg-surface p-4"
          >
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <p className="font-medium text-charcoal">{building.name}</p>
                <p className="text-sm text-muted">{building.address}</p>
                <p className="mt-1 text-xs text-muted">
                  Daily invites{" "}
                  {building.accessPolicy?.maxInvitationsPerDay ?? "—"} · Delivery{" "}
                  {building.accessPolicy?.deliveryValidityMinutes ?? "—"}m · Max
                  stay {building.accessPolicy?.maxVisitorStayDays ?? "—"}d ·
                  Residents {building.residentsCount ?? 0}
                </p>
              </div>
              <button
                type="button"
                className="rounded-md border border-grey px-3 py-2 text-sm"
                onClick={() => {
                  setPolicyBuildingId(building.id);
                  setMaxInvites(
                    String(building.accessPolicy?.maxInvitationsPerDay ?? 5),
                  );
                  setDeliveryMins(
                    String(building.accessPolicy?.deliveryValidityMinutes ?? 20),
                  );
                  setMaxStayDays(
                    String(building.accessPolicy?.maxVisitorStayDays ?? 7),
                  );
                }}
              >
                Edit policy
              </button>
            </div>
          </div>
        ))}
      </div>

      {policyBuildingId ? (
        <form
          onSubmit={savePolicy}
          className="fixed inset-x-4 bottom-4 z-50 space-y-3 rounded-xl border border-grey bg-surface p-4 sm:inset-x-auto sm:right-6 sm:w-96"
        >
          <h3 className="font-semibold">Access policy</h3>
          <label className="block text-sm">
            Max invitations / day
            <input
              className="mt-1 w-full rounded-md border border-grey px-3 py-2"
              type="number"
              value={maxInvites}
              onChange={(e) => setMaxInvites(e.target.value)}
            />
          </label>
          <label className="block text-sm">
            Delivery validity (minutes)
            <input
              className="mt-1 w-full rounded-md border border-grey px-3 py-2"
              type="number"
              value={deliveryMins}
              onChange={(e) => setDeliveryMins(e.target.value)}
            />
          </label>
          <label className="block text-sm">
            Max visitor stay (days)
            <input
              className="mt-1 w-full rounded-md border border-grey px-3 py-2"
              type="number"
              min={1}
              value={maxStayDays}
              onChange={(e) => setMaxStayDays(e.target.value)}
            />
          </label>
          <div className="flex gap-2">
            <button
              type="submit"
              className="rounded-md bg-bronze hover:bg-bronze-dark px-4 py-2 text-white"
            >
              Save
            </button>
            <button
              type="button"
              className="rounded-md bg-grey px-4 py-2"
              onClick={() => setPolicyBuildingId(null)}
            >
              Cancel
            </button>
          </div>
        </form>
      ) : null}
    </div>
  );
}
