export default function Logo({ variant = "dark", compact = false }) {
  const light = variant === "light";
  return (
    <div className="flex items-center gap-2.5">
      <span
        className={`grid h-9 w-9 place-items-center rounded-xl ${
          light ? "bg-white/10 ring-1 ring-white/15" : "bg-brand text-white"
        }`}
      >
        <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" aria-hidden="true">
          <path
            d="M4 19V11M9.5 19V5M15 19v-9M20.5 19V8"
            stroke="currentColor"
            strokeWidth="2.4"
            strokeLinecap="round"
          />
        </svg>
      </span>
      {!compact && (
        <span
          className={`font-display text-xl font-semibold tracking-tight ${
            light ? "text-white" : "text-ink"
          }`}
        >
          Shoplytics
        </span>
      )}
    </div>
  );
}
