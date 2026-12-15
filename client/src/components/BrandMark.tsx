type BrandMarkProps = {
  variant?: "mark" | "lockup";
  tone?: "onDark" | "onLight";
  className?: string;
  markClassName?: string;
  showTagline?: boolean;
};

/** Original GatePass brand mark — Enigma-inspired palette, not a third-party logo. */
export function BrandMark({
  variant = "lockup",
  tone = "onLight",
  className = "",
  markClassName = "h-10 w-10",
  showTagline = false,
}: BrandMarkProps) {
  const onDark = tone === "onDark";

  const mark = (
    <svg
      viewBox="0 0 48 48"
      className={`shrink-0 ${markClassName}`}
      aria-hidden={variant === "lockup"}
      role={variant === "mark" ? "img" : undefined}
    >
      {variant === "mark" ? <title>GatePass</title> : null}
      <rect
        width="48"
        height="48"
        rx="10"
        fill={onDark ? "#A88958" : "#242424"}
      />
      <path
        d="M14 36V16.5L24 10l10 6.5V36h-6.5V24.5h-7V36H14Z"
        fill={onDark ? "#242424" : "#A88958"}
      />
      <circle cx="24" cy="19.5" r="2.75" fill="#F8F8F6" />
      <path
        d="M24 22.25v5.25"
        stroke="#F8F8F6"
        strokeWidth="2"
        strokeLinecap="round"
      />
    </svg>
  );

  if (variant === "mark") {
    return <div className={className}>{mark}</div>;
  }

  return (
    <div className={`flex items-center gap-3 ${className}`}>
      {mark}
      <div className="min-w-0">
        <p
          className={`truncate text-sm font-semibold tracking-wide ${
            onDark ? "text-white" : "text-charcoal"
          }`}
        >
          GatePass
        </p>
        {showTagline ? (
          <p
            className={`truncate text-xs ${
              onDark ? "text-white/55" : "text-muted"
            }`}
          >
            Smart Building Access
          </p>
        ) : null}
      </div>
    </div>
  );
}
