export function PlaceholderPage({ title }: { title: string }) {
  return (
    <div className="rounded-xl border border-grey bg-surface p-6">
      <h2 className="text-lg font-semibold text-charcoal">{title}</h2>
      <p className="mt-2 text-sm text-muted">
        Wired in a later slice of the Django + Vite migration.
      </p>
    </div>
  );
}
