import { Suspense, lazy } from "react";
import Alert from "../../../components/Alert";
import { formatCurrency } from "../formatters";

// Plotly.js is large. Load the chart renderer only when a chart is shown.
const PlotlyRevenueTrend = lazy(() => import("./PlotlyRevenueTrend"));

const GRANULARITY_TEXT = {
  daily: "Daily totals of completed sales · UTC",
  weekly: "Weekly totals (week starts on Monday) · UTC",
  monthly: "Monthly totals of completed sales · UTC",
};

export default function RevenueTrendChart({ trend, loading, error, onRetry }) {
  const hasSales = trend ? trend.points.some((point) => point.orders > 0) : false;
  const totalRevenue = trend
    ? trend.points.reduce((sum, point) => sum + point.revenue, 0)
    : 0;

  return (
    <section className="rounded-3xl border border-line bg-card p-5 sm:p-6">
      <div className="flex flex-col gap-1 sm:flex-row sm:items-start sm:justify-between">
        <div>
          <h3 className="font-display text-lg font-semibold text-ink">Revenue trend</h3>
          <p className="mt-1 text-sm text-muted">
            {trend ? GRANULARITY_TEXT[trend.granularity] : "Completed sales over time"}
          </p>
        </div>
        {trend && hasSales && !loading && !error && (
          <div className="text-left sm:text-right">
            <p className="text-[10px] font-bold tracking-[0.16em] text-muted uppercase">
              Total
            </p>
            <p className="font-display text-lg font-semibold text-ink">
              {formatCurrency(totalRevenue)}
            </p>
          </div>
        )}
      </div>

      {loading && (
        <div
          className="mt-5 h-[300px] animate-pulse rounded-2xl bg-paper"
          aria-label="Loading revenue trend"
        />
      )}

      {!loading && error && (
        <div className="mt-5 space-y-3">
          <Alert>{error}</Alert>
          {onRetry && (
            <button type="button" className="btn-ghost" onClick={onRetry}>
              Try again
            </button>
          )}
        </div>
      )}

      {!loading && !error && trend && !hasSales && (
        <div className="mt-5 grid h-[260px] place-items-center rounded-2xl border border-dashed border-line bg-paper/60 px-6 text-center">
          <div>
            <p className="text-sm font-bold text-ink">No sales in this date range.</p>
            <p className="mt-1 text-xs text-muted">
              The chart appears when completed sales are recorded.
            </p>
          </div>
        </div>
      )}

      {!loading && !error && trend && hasSales && (
        <div className="mt-3">
          <Suspense
            fallback={
              <div
                className="h-[320px] animate-pulse rounded-2xl bg-paper"
                aria-label="Loading revenue chart"
              />
            }
          >
            <PlotlyRevenueTrend trend={trend} />
          </Suspense>
        </div>
      )}
    </section>
  );
}
