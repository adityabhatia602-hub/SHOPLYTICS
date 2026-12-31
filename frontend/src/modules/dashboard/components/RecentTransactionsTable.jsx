import Alert from "../../../components/Alert";
import { formatCurrency, formatDateTime } from "../formatters";

const STATUS_STYLES = {
  completed: "bg-brand-soft text-brand-dark",
  cancelled: "bg-danger-soft text-danger",
  voided: "bg-amber-soft text-amber",
};

function StatusBadge({ status }) {
  const style = STATUS_STYLES[status] || "bg-paper text-muted ring-1 ring-line";
  return (
    <span
      className={`inline-flex rounded-full px-2.5 py-1 text-[10px] font-bold tracking-wider uppercase ${style}`}
    >
      {status}
    </span>
  );
}

export default function RecentTransactionsTable({
  data,
  loading,
  error,
  onRetry,
  onPageChange,
}) {
  const items = data?.items || [];
  const total = data?.total || 0;
  const limit = data?.limit || 10;
  const offset = data?.offset || 0;
  const firstItem = total === 0 ? 0 : offset + 1;
  const lastItem = Math.min(offset + items.length, total);
  const hasPrevious = offset > 0;
  const hasNext = offset + limit < total;

  return (
    <section className="rounded-3xl border border-line bg-card p-5 sm:p-6">
      <div className="flex flex-col gap-1 sm:flex-row sm:items-start sm:justify-between">
        <div>
          <h3 className="font-display text-lg font-semibold text-ink">
            Recent transactions
          </h3>
          <p className="mt-1 text-sm text-muted">
            Latest sales first. Times are shown in UTC. Cancelled and voided sales stay visible
            for reference.
          </p>
        </div>
        {!loading && !error && data && (
          <span className="self-start rounded-full bg-paper px-2.5 py-1 text-[10px] font-bold tracking-wider text-muted uppercase ring-1 ring-line">
            {total} {total === 1 ? "transaction" : "transactions"}
          </span>
        )}
      </div>

      {loading && (
        <div className="mt-5 space-y-2" aria-label="Loading transactions">
          {Array.from({ length: 5 }).map((_, index) => (
            <div key={index} className="h-11 animate-pulse rounded-xl bg-paper" />
          ))}
        </div>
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

      {!loading && !error && data && total === 0 && (
        <div className="mt-5 grid place-items-center rounded-2xl border border-dashed border-line bg-paper/60 px-6 py-12 text-center">
          <div>
            <p className="text-sm font-bold text-ink">
              No transactions in this date range.
            </p>
            <p className="mt-1 text-xs text-muted">Sales appear here when they are recorded.</p>
          </div>
        </div>
      )}

      {!loading && !error && data && total > 0 && (
        <>
          <div className="mt-4 overflow-x-auto">
            <table className="w-full min-w-[720px] text-left text-sm">
              <thead>
                <tr className="border-b border-line text-[10px] font-bold tracking-[0.14em] text-muted uppercase">
                  <th scope="col" className="py-2.5 pr-4 font-bold">Order ID</th>
                  <th scope="col" className="py-2.5 pr-4 font-bold">Date (UTC)</th>
                  <th scope="col" className="py-2.5 pr-4 font-bold">Customer</th>
                  <th scope="col" className="py-2.5 pr-4 text-right font-bold">Total</th>
                  <th scope="col" className="py-2.5 pr-4 font-bold">Payment</th>
                  <th scope="col" className="py-2.5 font-bold">Status</th>
                </tr>
              </thead>
              <tbody>
                {items.map((item) => (
                  <tr key={item.sale_id} className="border-b border-line/60 last:border-b-0">
                    <td
                      className="py-3 pr-4 font-mono text-xs font-semibold text-ink"
                      title={item.sale_id}
                    >
                      #{item.sale_id.slice(0, 8).toUpperCase()}
                    </td>
                    <td className="py-3 pr-4 text-xs text-ink-soft">
                      {formatDateTime(item.sale_date)}
                    </td>
                    <td className="py-3 pr-4 text-xs text-ink-soft">
                      {item.customer_name || <span className="text-muted">Guest</span>}
                    </td>
                    <td className="py-3 pr-4 text-right text-sm font-semibold text-ink">
                      {formatCurrency(item.total_amount)}
                    </td>
                    <td className="py-3 pr-4 text-xs text-muted">
                      {item.payment_status || "Not recorded"}
                    </td>
                    <td className="py-3">
                      <StatusBadge status={item.status} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="mt-4 flex flex-col gap-3 border-t border-line/70 pt-4 sm:flex-row sm:items-center sm:justify-between">
            <p className="text-xs text-muted">
              Showing {firstItem}–{lastItem} of {total}
            </p>
            <div className="flex items-center gap-2">
              <button
                type="button"
                className="btn-ghost disabled:cursor-not-allowed disabled:opacity-50"
                disabled={!hasPrevious}
                onClick={() => onPageChange(offset / limit - 1)}
              >
                Previous
              </button>
              <button
                type="button"
                className="btn-ghost disabled:cursor-not-allowed disabled:opacity-50"
                disabled={!hasNext}
                onClick={() => onPageChange(offset / limit + 1)}
              >
                Next
              </button>
            </div>
          </div>
        </>
      )}
    </section>
  );
}
