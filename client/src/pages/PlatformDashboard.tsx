import { type FormEvent, useEffect, useState } from "react";
import { PageHeader } from "../components/ui/PageHeader";
import { DataTable } from "../components/ui/DataTable";
import { useToast } from "../components/ui/ToastProvider";
import { api } from "../lib/api";

type Organisation = {
  id: string;
  name: string;
  isActive: boolean;
};

export function PlatformDashboard() {
  const { push } = useToast();
  const [orgs, setOrgs] = useState<Organisation[]>([]);
  const [name, setName] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [creating, setCreating] = useState(false);

  async function refresh() {
    setLoading(true);
    try {
      const data = await api<Organisation[]>("/organisations/");
      setOrgs(data);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void refresh();
  }, []);

  async function onCreate(event: FormEvent) {
    event.preventDefault();
    if (creating) return;
    setCreating(true);
    try {
      await api("/organisations/", {
        method: "POST",
        body: JSON.stringify({ name }),
      });
      setName("");
      push("Organisation created", "success");
      await refresh();
    } catch (err) {
      push(err instanceof Error ? err.message : "Failed", "error");
    } finally {
      setCreating(false);
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Platform"
        description="Manage organisations across the GatePass portfolio."
      />
      <form
        onSubmit={onCreate}
        className="flex flex-wrap items-end gap-3 rounded-xl border border-grey bg-surface p-4"
      >
        <label className="min-w-[16rem] flex-1 text-sm">
          New organisation
          <input
            className="mt-1 w-full rounded-md border border-grey px-3 py-2"
            value={name}
            onChange={(e) => setName(e.target.value)}
            required
          />
        </label>
        <button
          type="submit"
          disabled={creating}
          className="rounded-md bg-bronze px-4 py-2 text-white hover:bg-bronze-dark disabled:opacity-60"
        >
          {creating ? "Creating…" : "Create"}
        </button>
      </form>
      <DataTable
        columns={[
          { key: "name", header: "Name", render: (r) => r.name },
          {
            key: "active",
            header: "Status",
            render: (r) => (r.isActive ? "Active" : "Inactive"),
          },
        ]}
        rows={orgs}
        loading={loading}
        error={error}
        emptyMessage="No organisations yet."
      />
    </div>
  );
}
