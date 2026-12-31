import { formatChangePercent } from "../formatters";

function TrendBadge({ changePercent }) {
  if (changePercent === null || changePercent === undefined) {
    return (
      <span className="inline-flex items-center rounded-full bg-paper px-2 py-0.5 text-[11px] font-semibold text-muted ring-1 ring-line">
        No comparison data
      </span>
    );
  }

  const positive = changePercent > 0;
  const negative = changePercent < 0;
  const styles = positive
    ? "bg-brand-soft text-brand-dark"
    : negative
      ? "bg-danger-soft text-danger"
      : "bg-paper text-muted ring-1 ring-line";

  return (
    <span className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[11px] font-bold ${styles}`}>
      <span aria-hidden="true">{positive ? "▲" : negative ? "▼" : "→"}</span>
      {formatChangePercent(changePercent)}
    </span>
  );
}

export default function KpiCard({
  title,
  value,
  kpi,
  formatter = (item) => item,
  hint,
}) {
  const hasValue = value !== null && value !== undefined;

  return (
    <article className="flex flex-col rounded-3xl border border-line bg-card p-5">
      <p className="text-[10px] font-bold tracking-[0.16em] text-muted uppercase">{title}</p>
      <p className="mt-2 font-display text-2xl font-semibold tracking-tight text-ink sm:text-[1.7rem]">
        {hasValue ? formatter(value) : "—"}
      </p>

      <div className="mt-3 flex flex-wrap items-center gap-2">
        {kpi?.comparison_available ? (
          <TrendBadge changePercent={kpi.change_percent} />
        ) : (
          <TrendBadge changePercent={null} />
        )}
      </div>

      {kpi?.comparison_available &&
        kpi.previous_value !== null &&
        kpi.previous_value !== undefined && (
          <p className="mt-1.5 text-[11px] text-muted">
            Previous period: {formatter(kpi.previous_value)}
          </p>
        )}

      {hint && <p className="mt-2 text-xs leading-relaxed text-muted">{hint}</p>}
    </article>
  );
}
