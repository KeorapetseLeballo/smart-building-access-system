import { type FormEvent, useEffect, useState } from "react";
import { api } from "../lib/api";

type Building = { id: string; name: string; isActive: boolean };
type ManagedUser = {
  id: string;
  email: string;
  fullName: string;
  phone: string | null;
  isActive: boolean;
  buildingSecurity: { id: string; building: { id: string; name: string } }[];
};

const emptyForm = {
  email: "",
  password: "",
  fullName: "",
  phone: "",
  buildingIds: [] as string[],
  isActive: true,
};

export function SecurityStaffPage() {
  const [users, setUsers] = useState<ManagedUser[]>([]);
  const [buildings, setBuildings] = useState<Building[]>([]);
  const [form, setForm] = useState(emptyForm);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  async function load() {
    const [staff, buildingList] = await Promise.all([
      api<ManagedUser[]>("/users/?role=SECURITY"),
      api<Building[]>("/buildings/"),
    ]);
    setUsers(staff);
    setBuildings(buildingList.filter((b) => b.isActive));
  }

  useEffect(() => {
    load().catch((err) => setError(err.message));
  }, []);

  function toggleBuilding(id: string) {
    setForm((prev) => ({
      ...prev,
      buildingIds: prev.buildingIds.includes(id)
        ? prev.buildingIds.filter((b) => b !== id)
        : [...prev.buildingIds, id],
    }));
  }

  function startEdit(user: ManagedUser) {
    setEditingId(user.id);
    setForm({
      email: user.email,
      password: "",
      fullName: user.fullName,
      phone: user.phone ?? "",
      buildingIds: user.buildingSecurity.map((a) => a.building.id),
      isActive: user.isActive,
    });
    setMessage(null);
    setError(null);
  }

  function resetForm() {
    setEditingId(null);
    setForm(emptyForm);
  }

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setMessage(null);
    if (form.buildingIds.length === 0) {
      setError("Assign at least one building");
      return;
    }
    try {
      if (editingId) {
        const body: Record<string, unknown> = {
          email: form.email,
          fullName: form.fullName,
          phone: form.phone || null,
          isActive: form.isActive,
          buildingIds: form.buildingIds,
        };
        if (form.password) body.password = form.password;
        await api(`/users/${editingId}/`, { method: "PATCH", body: JSON.stringify(body) });
        setMessage(
          !form.isActive
            ? "Security account deactivated. Desk access ends immediately."
            : "Security staff updated.",
        );
      } else {
        await api("/users/", {
          method: "POST",
          body: JSON.stringify({
            email: form.email,
            password: form.password,
            fullName: form.fullName,
            phone: form.phone || null,
            role: "SECURITY",
            buildingIds: form.buildingIds,
          }),
        });
        setMessage("Security staff created.");
      }
      resetForm();
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed");
    }
  }

  return (
    <div className="grid gap-6 lg:grid-cols-[380px_1fr]">
      <form
        onSubmit={onSubmit}
        className="space-y-3 rounded-xl border border-grey bg-surface p-5"
      >
        <h2 className="font-semibold text-charcoal">
          {editingId ? "Edit security staff" : "Add security staff"}
        </h2>
        <input
          className="w-full rounded-md border border-grey px-3 py-3"
          placeholder="Full name"
          value={form.fullName}
          onChange={(e) => setForm({ ...form, fullName: e.target.value })}
          required
        />
        <input
          type="email"
          className="w-full rounded-md border border-grey px-3 py-3"
          placeholder="Email"
          value={form.email}
          onChange={(e) => setForm({ ...form, email: e.target.value })}
          required
        />
        <input
          type="password"
          className="w-full rounded-md border border-grey px-3 py-3"
          placeholder={editingId ? "New password (optional)" : "Password"}
          value={form.password}
          onChange={(e) => setForm({ ...form, password: e.target.value })}
          required={!editingId}
          minLength={8}
        />
        <input
          className="w-full rounded-md border border-grey px-3 py-3"
          placeholder="Phone"
          value={form.phone}
          onChange={(e) => setForm({ ...form, phone: e.target.value })}
        />
        <fieldset className="space-y-2 rounded-md border border-grey p-3">
          <legend className="px-1 text-sm font-medium text-charcoal">Buildings</legend>
          {buildings.map((b) => (
            <label key={b.id} className="flex items-center gap-2 text-sm text-charcoal">
              <input
                type="checkbox"
                checked={form.buildingIds.includes(b.id)}
                onChange={() => toggleBuilding(b.id)}
              />
              {b.name}
            </label>
          ))}
        </fieldset>
        {editingId ? (
          <label className="flex items-center gap-2 text-sm text-charcoal">
            <input
              type="checkbox"
              checked={form.isActive}
              onChange={(e) => setForm({ ...form, isActive: e.target.checked })}
            />
            Active account
          </label>
        ) : null}
        <div className="flex gap-2">
          <button
            type="submit"
            className="flex-1 rounded-md bg-bronze hover:bg-bronze-dark px-4 py-3 text-white"
          >
            {editingId ? "Save" : "Create"}
          </button>
          {editingId ? (
            <button
              type="button"
              className="rounded-md border border-grey px-4 py-3"
              onClick={resetForm}
            >
              Cancel
            </button>
          ) : null}
        </div>
      </form>

      <div className="space-y-3">
        {error ? <p className="text-sm text-red-600">{error}</p> : null}
        {message ? <p className="text-sm text-bronze">{message}</p> : null}
        {users.map((user) => (
          <div
            key={user.id}
            className="flex flex-wrap items-start justify-between gap-3 rounded-xl border border-grey bg-surface p-4"
          >
            <div>
              <p className="font-medium text-charcoal">{user.fullName}</p>
              <p className="text-sm text-muted">{user.email}</p>
              <p className="mt-1 text-sm text-muted">
                {user.buildingSecurity.map((a) => a.building.name).join(", ") ||
                  "No buildings"}
              </p>
              <p
                className={`mt-1 text-xs uppercase tracking-wide ${
                  user.isActive ? "text-bronze" : "text-amber-700"
                }`}
              >
                {user.isActive ? "Active" : "Inactive"}
              </p>
            </div>
            <button
              type="button"
              className="rounded-md border border-grey px-3 py-2 text-sm"
              onClick={() => startEdit(user)}
            >
              Edit
            </button>
          </div>
        ))}
      </div>
    </div>
  );
}
