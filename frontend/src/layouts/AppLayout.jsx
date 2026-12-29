import { useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import Logo from "../components/Logo";
import { useAuth } from "../context/AuthContext";

const NAV_SECTIONS = [
  {
    label: "Overview",
    items: [{ label: "Dashboard", to: "/", icon: "▦", ready: true }],
  },
  {
    label: "Intelligence modules",
    items: [
      { label: "Sales", icon: "↗", ready: false },
      { label: "Products", icon: "◈", ready: false },
      { label: "Inventory", icon: "▤", ready: false },
      { label: "Forecasting", icon: "◔", ready: false },
      { label: "Customers", icon: "◎", ready: false },
      { label: "Recommendations", icon: "✦", ready: false },
      { label: "Reports", icon: "▧", ready: false },
    ],
  },
];

function initials(name = "") {
  return name
    .split(" ")
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0].toUpperCase())
    .join("");
}

function SidebarContent({ onNavigate }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [loggingOut, setLoggingOut] = useState(false);

  async function handleLogout() {
    setLoggingOut(true);
    await logout();
    navigate("/login", { replace: true });
  }

  return (
    <div className="flex h-full flex-col">
      <div className="px-5 pt-6 pb-5">
        <Logo variant="light" />
        <p className="mt-3 truncate text-xs text-white/45">
          {user?.business?.business_name || "Your workspace"}
        </p>
      </div>

      <nav className="flex-1 space-y-6 overflow-y-auto px-3 py-2" aria-label="Main navigation">
        {NAV_SECTIONS.map((section) => (
          <div key={section.label}>
            <p className="px-3 pb-2 text-[10px] font-bold tracking-[0.18em] text-white/35 uppercase">
              {section.label}
            </p>
            <ul className="space-y-1">
              {section.items.map((item) =>
                item.ready ? (
                  <li key={item.label}>
                    <NavLink
                      to={item.to}
                      end
                      onClick={onNavigate}
                      className={({ isActive }) =>
                        `flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-semibold transition ${
                          isActive
                            ? "bg-brand text-white shadow-lg shadow-brand/20"
                            : "text-white/70 hover:bg-white/5 hover:text-white"
                        }`
                      }
                    >
                      <span aria-hidden="true" className="w-4 text-center text-base">
                        {item.icon}
                      </span>
                      {item.label}
                    </NavLink>
                  </li>
                ) : (
                  <li key={item.label}>
                    <div
                      aria-disabled="true"
                      title="This module is planned for a later stage"
                      className="flex cursor-default items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium text-white/35"
                    >
                      <span aria-hidden="true" className="w-4 text-center text-base">
                        {item.icon}
                      </span>
                      <span className="flex-1">{item.label}</span>
                      <span className="rounded-full bg-white/5 px-2 py-0.5 text-[9px] font-bold tracking-wider text-white/40 uppercase">
                        Soon
                      </span>
                    </div>
                  </li>
                ),
              )}
            </ul>
          </div>
        ))}
      </nav>

      <div className="border-t border-white/10 p-4">
        <div className="flex items-center gap-3">
          <span className="grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-brand/30 text-xs font-bold text-white">
            {initials(user?.name) || "S"}
          </span>
          <div className="min-w-0 flex-1">
            <p className="truncate text-sm font-semibold text-white">{user?.name}</p>
            <p className="truncate text-xs text-white/45">{user?.email}</p>
          </div>
        </div>
        <button
          type="button"
          onClick={handleLogout}
          disabled={loggingOut}
          className="mt-3 w-full rounded-xl border border-white/10 px-3 py-2 text-xs font-semibold text-white/70 transition hover:border-white/25 hover:bg-white/5 hover:text-white disabled:opacity-50"
        >
          {loggingOut ? "Signing out..." : "Sign out"}
        </button>
      </div>
    </div>
  );
}

export default function AppLayout() {
  const { user } = useAuth();
  const [mobileOpen, setMobileOpen] = useState(false);
  const today = new Date().toLocaleDateString(undefined, {
    weekday: "short",
    day: "numeric",
    month: "short",
  });

  return (
    <div className="min-h-screen bg-paper lg:flex">
      <aside className="fixed inset-y-0 left-0 z-30 hidden w-64 bg-ink lg:block">
        <SidebarContent />
      </aside>

      {mobileOpen && (
        <div className="fixed inset-0 z-40 lg:hidden">
          <button
            type="button"
            aria-label="Close navigation"
            className="absolute inset-0 bg-ink/60 backdrop-blur-sm"
            onClick={() => setMobileOpen(false)}
          />
          <aside className="absolute inset-y-0 left-0 w-72 bg-ink shadow-2xl">
            <SidebarContent onNavigate={() => setMobileOpen(false)} />
          </aside>
        </div>
      )}

      <div className="flex min-w-0 flex-1 flex-col lg:pl-64">
        <header className="sticky top-0 z-20 border-b border-line/80 bg-paper/85 backdrop-blur">
          <div className="flex items-center justify-between gap-4 px-4 py-3.5 sm:px-8">
            <div className="flex items-center gap-3">
              <button
                type="button"
                onClick={() => setMobileOpen(true)}
                aria-label="Open navigation"
                className="grid h-9 w-9 place-items-center rounded-xl border border-line bg-card text-ink lg:hidden"
              >
                <span className="text-lg leading-none">☰</span>
              </button>
              <div>
                <p className="text-[10px] font-bold tracking-[0.18em] text-muted uppercase">
                  Workspace
                </p>
                <h1 className="truncate text-sm font-bold text-ink sm:text-base">
                  {user?.business?.business_name || "Shoplytics"}
                </h1>
              </div>
            </div>
            <div className="flex items-center gap-2.5">
              <span className="hidden rounded-full border border-line bg-card px-3 py-1.5 text-xs font-medium text-muted sm:inline-block">
                {today}
              </span>
              <span className="grid h-9 w-9 place-items-center rounded-xl bg-brand text-xs font-bold text-white">
                {initials(user?.name) || "S"}
              </span>
            </div>
          </div>
        </header>

        <main className="flex-1 px-4 py-6 sm:px-8 sm:py-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
