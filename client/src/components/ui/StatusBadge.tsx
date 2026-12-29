const STYLES: Record<string, string> = {
  success: "bg-success-bg text-success",
  warning: "bg-warning-bg text-warning",
  danger: "bg-danger-bg text-danger",
  info: "bg-info-bg text-info",
  neutral: "bg-grey text-muted",
};

const STATUS_MAP: Record<string, keyof typeof STYLES> = {
  ACTIVE: "success",
  PENDING: "warning",
  ENTERED: "info",
  COMPLETED: "neutral",
  EXPIRED: "danger",
  CANCELLED: "danger",
};

export function StatusBadge({ status }: { status: string }) {
  const tone = STATUS_MAP[status] ?? "neutral";
  return (
    <span
      className={`inline-flex rounded-md px-2 py-0.5 text-xs font-medium uppercase tracking-wide ${STYLES[tone]}`}
    >
      {status.replaceAll("_", " ")}
    </span>
  );
}
