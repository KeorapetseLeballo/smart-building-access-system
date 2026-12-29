export type Column<T> = {
  key: string;
  header: string;
  render: (row: T) => React.ReactNode;
  className?: string;
};

export function DataTable<T extends { id: string }>({
  columns,
  rows,
  loading,
  error,
  emptyMessage = "No results.",
  search,
  onSearchChange,
}: {
  columns: Column<T>[];
  rows: T[];
  loading?: boolean;
  error?: string | null;
  emptyMessage?: string;
  search?: string;
  onSearchChange?: (value: string) => void;
}) {
  return (
    <div className="overflow-hidden rounded-xl border border-grey bg-surface">
      {onSearchChange ? (
        <div className="border-b border-grey p-3">
          <input
            className="w-full rounded-md border border-grey px-3 py-2 text-sm"
            placeholder="Search…"
            value={search ?? ""}
            onChange={(e) => onSearchChange(e.target.value)}
          />
        </div>
      ) : null}
      {error ? <p className="p-4 text-sm text-danger">{error}</p> : null}
      {loading ? <p className="p-4 text-sm text-muted">Loading…</p> : null}
      {!loading && !error && rows.length === 0 ? (
        <p className="p-4 text-sm text-muted">{emptyMessage}</p>
      ) : null}
      {!loading && rows.length > 0 ? (
        <div className="overflow-x-auto">
          <table className="min-w-full text-left text-sm">
            <thead className="bg-offwhite text-muted">
              <tr>
                {columns.map((col) => (
                  <th key={col.key} className="px-4 py-3 font-medium">
                    {col.header}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-grey">
              {rows.map((row) => (
                <tr key={row.id} className="hover:bg-offwhite/80">
                  {columns.map((col) => (
                    <td key={col.key} className={`px-4 py-3 ${col.className ?? ""}`}>
                      {col.render(row)}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
    </div>
  );
}
