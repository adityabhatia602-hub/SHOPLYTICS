import { useAuth } from "../../context/AuthContext";

const MODULES = [
  { name: "Sales Intelligence", description: "Revenue, orders and sales trends." },
  { name: "Product Intelligence", description: "Best sellers, margins and product rankings." },
  { name: "Inventory Intelligence", description: "Stock levels, alerts and adjustments." },
  { name: "Demand Forecasting", description: "Predict future demand for products." },
  { name: "Customer Intelligence", description: "Segments, retention and customer value." },
  { name: "Recommendations", description: "Actionable steps to improve the business." },
  { name: "Reports", description: "Generated reports ready to download." },
];

function formatDate(value) {
  if (!value) return "—";
  return new Date(value).toLocaleDateString(undefined, {
    day: "numeric",
    month: "long",
    year: "numeric",
  });
}

function InfoRow({ label, value }) {
  return (
    <div className="flex items-start justify-between gap-4 border-b border-line/70 py-3 last:border-b-0">
      <dt className="text-xs font-semibold tracking-wide text-muted uppercase">{label}</dt>
      <dd className="text-right text-sm font-semibold text-ink">{value || "—"}</dd>
    </div>
  );
}

export default function DashboardPage() {
  const { user } = useAuth();
  const business = user?.business;
  const firstName = user?.name?.split(" ")[0] || "there";

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <section className="animate-rise rounded-3xl bg-ink p-6 text-white sm:p-8">
        <div className="flex flex-col gap-6 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <p className="text-xs font-bold tracking-[0.2em] text-brand-soft/70 uppercase">
              Dashboard
            </p>
            <h2 className="mt-2 font-display text-3xl font-semibold tracking-tight sm:text-4xl">
              Welcome back, {firstName}.
            </h2>
            <p className="mt-3 max-w-xl text-sm leading-relaxed text-white/65">
              This is your Shoplytics foundation. Your account and business are connected to the
              backend through secure REST APIs. Analytics modules will appear here as they are
              built.
            </p>
          </div>
          <div className="inline-flex items-center gap-2 self-start rounded-full border border-white/10 bg-white/5 px-3.5 py-1.5 text-xs font-semibold text-white/80 sm:self-auto">
            <span className="h-2 w-2 rounded-full bg-emerald-400" />
            Authenticated session active
          </div>
        </div>
      </section>

      <section className="grid gap-5 md:grid-cols-2">
        <article className="rounded-3xl border border-line bg-card p-6">
          <div className="mb-3 flex items-center justify-between">
            <h3 className="font-display text-lg font-semibold text-ink">Business profile</h3>
            <span className="rounded-full bg-brand-soft px-2.5 py-1 text-[10px] font-bold tracking-wider text-brand-dark uppercase">
              Active
            </span>
          </div>
          <dl>
            <InfoRow label="Business" value={business?.business_name} />
            <InfoRow label="Type" value={business?.business_type || "Not specified"} />
            <InfoRow label="Location" value={business?.location || "Not specified"} />
            <InfoRow label="Created" value={formatDate(business?.created_at)} />
          </dl>
        </article>

        <article className="rounded-3xl border border-line bg-card p-6">
          <div className="mb-3 flex items-center justify-between">
            <h3 className="font-display text-lg font-semibold text-ink">Account</h3>
            <span className="rounded-full bg-amber-soft px-2.5 py-1 text-[10px] font-bold tracking-wider text-amber uppercase">
              Verified API data
            </span>
          </div>
          <dl>
            <InfoRow label="Name" value={user?.name} />
            <InfoRow label="Email" value={user?.email} />
            <InfoRow label="Member since" value={formatDate(user?.created_at)} />
            <InfoRow label="Data source" value="GET /api/v1/auth/me" />
          </dl>
        </article>
      </section>

      <section className="rounded-3xl border border-line bg-card p-6 sm:p-7">
        <div className="mb-5 flex flex-col gap-1 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h3 className="font-display text-lg font-semibold text-ink">Intelligence modules</h3>
            <p className="mt-1 text-sm text-muted">
              Planned modules for the next development stages. They are not active yet.
            </p>
          </div>
          <span className="self-start rounded-full border border-line px-2.5 py-1 text-[10px] font-bold tracking-wider text-muted uppercase sm:self-auto">
            Roadmap
          </span>
        </div>

        <ul className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {MODULES.map((module) => (
            <li
              key={module.name}
              className="rounded-2xl border border-dashed border-line bg-paper/60 p-4"
            >
              <div className="flex items-center justify-between gap-2">
                <p className="text-sm font-bold text-ink">{module.name}</p>
                <span className="rounded-full bg-white px-2 py-0.5 text-[9px] font-bold tracking-wider text-muted uppercase ring-1 ring-line">
                  Planned
                </span>
              </div>
              <p className="mt-1.5 text-xs leading-relaxed text-muted">{module.description}</p>
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}
