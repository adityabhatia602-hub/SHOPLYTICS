import createPlotlyComponent from "react-plotly.js/factory";
import Plotly from "plotly.js-dist-min";
import Alert from "../../../components/Alert";
import { CURRENCY_SYMBOL, formatCurrency } from "../formatters";

const Plot = createPlotlyComponent(Plotly);

const GRANULARITY_TEXT = {
  daily: "Daily totals of completed sales · UTC",
  weekly: "Weekly totals (week starts on Monday) · UTC",
  monthly: "Monthly totals of completed sales · UTC",
};

const TICK_FORMATS = {
  daily: "%d %b",
  weekly: "%d %b",
  monthly: "%b %Y",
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
          <Plot
            data={[
              {
                type: "scatter",
                mode: "lines+markers",
                x: trend.points.map((point) => point.bucket_start),
                y: trend.points.map((point) => point.revenue),
                name: "Revenue",
                line: { color: "#0f7b63", width: 2.5 },
                marker: { color: "#0f7b63", size: 5 },
                fill: "tozeroy",
                fillcolor: "rgba(15, 123, 99, 0.10)",
                hovertemplate: `%{x|%d %b %Y}<br>Revenue: ${CURRENCY_SYMBOL}%{y:,.2f}<extra></extra>`,
              },
            ]}
            layout={{
              margin: { t: 16, r: 12, b: 44, l: 72 },
              paper_bgcolor: "rgba(0,0,0,0)",
              plot_bgcolor: "rgba(0,0,0,0)",
              font: {
                family: "Manrope, ui-sans-serif, system-ui, sans-serif",
                color: "#6b7a75",
                size: 12,
              },
              xaxis: {
                type: "date",
                showgrid: false,
                linecolor: "#e4e0d6",
                tickformat: TICK_FORMATS[trend.granularity],
                automargin: true,
              },
              yaxis: {
                gridcolor: "#ece8de",
                zeroline: false,
                rangemode: "tozero",
                tickprefix: CURRENCY_SYMBOL,
                tickformat: ",.0f",
                automargin: true,
              },
              hovermode: "x",
              showlegend: false,
            }}
            config={{ displayModeBar: false, responsive: true }}
            style={{ width: "100%", height: "320px" }}
            useResizeHandler
          />
        </div>
      )}
    </section>
  );
}
