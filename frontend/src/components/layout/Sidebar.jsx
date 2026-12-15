import { NavLink } from "react-router-dom";
import {
  Activity,
  Database,
  History,
  LayoutDashboard,
  ShieldAlert,
  SlidersHorizontal,
  Sparkles,
  TrendingUp,
  X,
} from "lucide-react";

export const NAV_ITEMS = [
  {
    section: "Getting Started",
    items: [
      { to: "/", label: "Home", icon: LayoutDashboard, end: true },
      { to: "/data", label: "1. Upload Sales Data", icon: Database },
      { to: "/forecast", label: "2. Sales Forecast", icon: TrendingUp },
    ],
  },
  {
    section: "Simulate & Decide",
    items: [
      { to: "/simulator", label: "3. Price & Promo Simulator", icon: SlidersHorizontal },
      { to: "/risk", label: "Risk & Safety Check", icon: ShieldAlert },
      { to: "/optimizer", label: "4. Best Price Finder", icon: Sparkles },
      { to: "/history", label: "Saved Plans & Reports", icon: History },
    ],
  },
];

export default function Sidebar({ isOpen, onClose }) {
  return (
    <>
      {isOpen && (
        <div
          className="fixed inset-0 z-30 bg-slate-900/30 backdrop-blur-sm lg:hidden"
          onClick={onClose}
          aria-hidden="true"
        />
      )}

      <aside
        className={`fixed inset-y-0 left-0 z-40 flex w-64 flex-col border-r border-slate-200 bg-white transition-transform duration-200 lg:static lg:translate-x-0 ${
          isOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        {/* Brand Header */}
        <div className="flex h-16 items-center justify-between border-b border-slate-200 px-5">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-brand-teal text-white shadow-sm">
              <Activity className="h-5 w-5" />
            </div>
            <div>
              <p className="text-sm font-semibold tracking-tight text-slate-900">
                WhatIf <span className="text-brand-teal">AI</span>
              </p>
              <p className="text-[11px] font-medium text-slate-500">
                Smart Pricing &amp; Sales
              </p>
            </div>
          </div>

          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100 hover:text-slate-900 lg:hidden"
            aria-label="Close navigation menu"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Navigation Sections */}
        <nav className="flex-1 space-y-6 overflow-y-auto px-3 py-5">
          {NAV_ITEMS.map((group) => (
            <div key={group.section}>
              <p className="mb-2 px-3 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                {group.section}
              </p>
              <ul className="space-y-1">
                {group.items.map(({ to, label, icon: Icon, end }) => (
                  <li key={to}>
                    <NavLink
                      to={to}
                      end={end}
                      onClick={onClose}
                      className={({ isActive }) =>
                        `flex items-center gap-3 rounded-lg border px-3 py-2.5 text-sm font-medium transition-colors duration-150 ${
                          isActive
                            ? "border-emerald-200 bg-brand-mint text-brand-teal"
                            : "border-transparent text-slate-600 hover:bg-slate-50 hover:text-slate-900"
                        }`
                      }
                    >
                      {({ isActive }) => (
                        <>
                          <Icon
                            className={`h-4 w-4 shrink-0 ${
                              isActive ? "text-brand-teal" : "text-slate-400"
                            }`}
                          />
                          <span>{label}</span>
                        </>
                      )}
                    </NavLink>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </nav>

        {/* Footer Currency & Status */}
        <div className="border-t border-slate-200 p-4">
          <div className="rounded-lg border border-emerald-200 bg-brand-mint/70 p-3">
            <div className="flex items-center justify-between text-xs">
              <span className="font-medium text-slate-700">Currency</span>
              <span className="font-mono text-[11px] font-semibold text-brand-emerald">
                PKR (Rs)
              </span>
            </div>
            <p className="mt-1 text-[11px] leading-relaxed text-slate-600">
              Follow steps 1 → 4 above to upload sales, forecast demand, and
              find your best price.
            </p>
          </div>
        </div>
      </aside>
    </>
  );
}
