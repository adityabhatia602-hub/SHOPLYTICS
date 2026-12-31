import { useCallback, useEffect, useMemo, useState } from "react";
import Alert from "../../components/Alert";
import { useAuth } from "../../context/AuthContext";
import { getApiErrorMessage } from "../../services/api";
import dashboardService from "../../services/dashboardService";
import DateRangeFilter from "./components/DateRangeFilter";
import KpiCard from "./components/KpiCard";
import RecentTransactionsTable from "./components/RecentTransactionsTable";
import RevenueTrendChart from "./components/RevenueTrendChart";
import { buildPresetRange } from "./dateRanges";
import { formatCurrency, formatNumber, formatPercent } from "./formatters";

const PAGE_SIZE = 10;

function KpiSkeleton() {
  return (
    <div className="rounded-3xl border border-line bg-card p-5">
      <div className="h-3 w-24 animate-pulse rounded-full bg-paper" />
      <div className="mt-4 h-8 w-32 animate-pulse rounded-lg bg-paper" />
      <div className="mt-4 h-4 w-28 animate-pulse rounded-full bg-paper" />
    </div>
  );
}

export default function DashboardPage() {
  const { user } = useAuth();
  const business = user?.business;
  const firstName = user?.name?.split(" ")[0] || "there";

  const [range, setRange] = useState(() => ({
    preset: "last30",
    ...buildPresetRange("last30"),
  }));
  const [page, setPage] = useState(0);
  const [reloadKey, setReloadKey] = useState(0);

  const [overview, setOverview] = useState(null);
  const [trend, setTrend] = useState(null);
  const [transactions, setTransactions] = useState(null);

  const [loadingOverview, setLoadingOverview] = useState(true);
  const [loadingTrend, setLoadingTrend] = useState(true);
  const [loadingTransactions, setLoadingTransactions] = useState(true);

  const [errors, setErrors] = useState({});

  const startDate = range.startDate;
  const endDate = range.endDate;
  const retry = useCallback(() => setReloadKey((key) => key + 1), []);

  useEffect(() => {
    let active = true;
    setLoadingOverview(true);
    setLoadingTrend(true);
    setErrors((previous) => ({ ...previous, overview: null, trend: null }));

    dashboardService
      .overview({ start_date: startDate, end_date: endDate })
      .then((data) => {
        if (active) setOverview(data);
      })
      .catch((error) => {
        if (active) {
          setErrors((previous) => ({
            ...previous,
            overview: getApiErrorMessage(error, "Could not load the dashboard overview."),
          }));
        }
      })
      .finally(() => {
        if (active) setLoadingOverview(false);
      });

    dashboardService
      .revenueTrend({ start_date: startDate, end_date: endDate })
      .then((data) => {
        if (active) setTrend(data);
      })
      .catch((error) => {
        if (active) {
          setErrors((previous) => ({
            ...previous,
            trend: getApiErrorMessage(error, "Could not load the revenue trend."),
          }));
        }
      })
      .finally(() => {
        if (active) setLoadingTrend(false);
      });

    return () => {
      active = false;
    };
  }, [startDate, endDate, reloadKey]);

  useEffect(() => {
    let active = true;
    setLoadingTransactions(true);
    setErrors((previous) => ({ ...previous, transactions: null }));

    dashboardService
      .recentTransactions({
        start_date: startDate,
        end_date: endDate,
        limit: PAGE_SIZE,
        offset: page * PAGE_SIZE,
      })
      .then((data) => {
        if (active) setTransactions(data);
      })
      .catch((error) => {
        if (active) {
          setErrors((previous) => ({
            ...previous,
            transactions: getApiErrorMessage(error, "Could not load recent transactions."),
          }));
        }
      })
      .finally(() => {
        if (active) setLoadingTransactions(false);
      });

    return () => {
      active = false;
    };
  }, [startDate, endDate, page, reloadKey]);

  function handleRangeChange(nextRange) {
    setRange(nextRange);
    setPage(0);
  }

  const kpiCards = useMemo(() => {
    if (!overview) return [];
    return [
      {
        title: "Total revenue",
        value: overview.total_revenue.value,
        kpi: overview.total_revenue,
        formatter: formatCurrency,
        hint: "Completed sales in the selected range.",
      },
      {
        title: "Total orders",
        value: overview.total_orders.value,
        kpi: overview.total_orders,
        formatter: formatNumber,
        hint: "Completed sales only.",
      },
      {
        title: "Average order value",
        value: overview.average_order_value.value,
        kpi: overview.average_order_value,
        formatter: formatCurrency,
        hint: "Revenue divided by completed orders.",
      },
      {
        title: "Gross profit",
        value: overview.gross_profit.value,
        kpi: overview.gross_profit,
        formatter: formatCurrency,
        hint: "Revenue minus cost of goods sold, using the unit cost saved on each sale item.",
      },
      {
        title: "Gross profit margin",
        value: overview.gross_profit_margin.value,
        kpi: overview.gross_profit_margin,
        formatter: formatPercent,
        hint: "Gross profit divided by revenue.",
      },
    ];
  }, [overview]);

  const costDataIncomplete =
    overview && overview.has_sales && overview.cost_data && !overview.cost_data.has_complete_cost_data;

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <section className="animate-rise rounded-3xl bg-ink p-6 text-white sm:p-8">
        <div className="flex flex-col gap-6 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <p className="text-xs font-bold tracking-[0.2em] text-brand-soft/70 uppercase">
              Business overview
            </p>
            <h2 className="mt-2 font-display text-3xl font-semibold tracking-tight sm:text-4xl">
              Welcome back, {firstName}.
            </h2>
            <p className="mt-3 max-w-xl text-sm leading-relaxed text-white/65">
              {business?.business_name
                ? `This is how ${business.business_name} is performing for the selected date range.`
                : "This is how your business is performing for the selected date range."}{" "}
              Figures come from your recorded sales. Use the date range below to change the
              period.
            </p>
          </div>
          <div className="inline-flex items-center gap-2 self-start rounded-full border border-white/10 bg-white/5 px-3.5 py-1.5 text-xs font-semibold text-white/80 sm:self-auto">
            <span className="h-2 w-2 rounded-full bg-emerald-400" />
            Live business data
          </div>
        </div>
      </section>

      <DateRangeFilter range={range} onChange={handleRangeChange} />

      {loadingOverview && (
        <section
          className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5"
          aria-label="Loading key metrics"
        >
          {Array.from({ length: 5 }).map((_, index) => (
            <KpiSkeleton key={index} />
          ))}
        </section>
      )}

      {!loadingOverview && errors.overview && (
        <section className="rounded-3xl border border-line bg-card p-6">
          <Alert>{errors.overview}</Alert>
          <button type="button" className="btn-ghost mt-3" onClick={retry}>
            Try again
          </button>
        </section>
      )}

      {!loadingOverview && !errors.overview && overview && (
        <>
          <section
            className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5"
            aria-label="Key performance indicators"
          >
            {kpiCards.map((card) => (
              <KpiCard key={card.title} {...card} />
            ))}
          </section>

          {!overview.has_sales && (
            <Alert variant="info">
              No completed sales are recorded for this date range. The values stay at zero
              until sales are added.
            </Alert>
          )}

          {costDataIncomplete && (
            <Alert variant="info">
              Cost data is missing for {overview.cost_data.orders_missing_cost_data} completed
              order(s). Gross profit assumes zero cost for those items.
            </Alert>
          )}
        </>
      )}

      <RevenueTrendChart
        trend={trend}
        loading={loadingTrend}
        error={errors.trend}
        onRetry={retry}
      />

      <RecentTransactionsTable
        data={transactions}
        loading={loadingTransactions}
        error={errors.transactions}
        onRetry={retry}
        onPageChange={setPage}
      />
    </div>
  );
}
