import { Menu, RefreshCw } from "lucide-react";
import { useLocation } from "react-router-dom";
import StatusBadge from "../ui/StatusBadge";

const ROUTE_META = {
  "/": {
    title: "Home",
    subtitle: "Your 4-step guide to smarter pricing and sales decisions",
  },
  "/data": {
    title: "Upload Sales Data",
    subtitle: "Import your CSV or Excel sales sheet and check data health",
  },
  "/forecast": {
    title: "Sales Forecast",
    subtitle: "See how many units and how much PKR revenue you are likely to make",
  },
  "/simulator": {
    title: "Price & Promo Simulator",
    subtitle: "Test price changes or discounts safely before launching to customers",
  },
  "/risk": {
    title: "Risk & Safety Check",
    subtitle: "Check worst-case revenue, best-case upside, and target shortfall risk",
  },
  "/optimizer": {
    title: "Best Price Finder",
    subtitle: "Automatically find the price and discount that maximize profit or sales",
  },
  "/history": {
    title: "Saved Plans & Reports",
    subtitle: "Compare saved scenarios side-by-side and download CSV or JSON reports",
  },
};

export default function Topbar({
  onMenuClick,
  healthState,
  onRefreshHealth,
}) {
  const { pathname } = useLocation();
  const meta = ROUTE_META[pathname] || ROUTE_META["/"];

  const badgeVariant =
    healthState.status === "online"
      ? "online"
      : healthState.status === "offline"
      ? "offline"
      : "neutral";

  const badgeLabel =
    healthState.status === "online"
      ? "System Ready"
      : healthState.status === "offline"
      ? "System Offline"
      : "Connecting...";

  return (
    <header className="sticky top-0 z-20 flex h-16 items-center justify-between border-b border-slate-200 bg-white/95 px-4 backdrop-blur-sm sm:px-6">
      <div className="flex items-center gap-3">
        <button
          type="button"
          onClick={onMenuClick}
          className="rounded-lg border border-slate-200 bg-white p-2 text-slate-600 hover:border-teal-600/40 hover:text-slate-900 lg:hidden"
          aria-label="Open navigation menu"
        >
          <Menu className="h-5 w-5" />
        </button>

        <div>
          <h1 className="text-base font-semibold tracking-tight text-slate-900 sm:text-lg">
            {meta.title}
          </h1>
          <p className="hidden text-xs text-slate-500 sm:block">
            {meta.subtitle}
          </p>
        </div>
      </div>

      <div className="flex items-center gap-2.5">
        <span className="hidden rounded-full border border-slate-200 bg-slate-50 px-2.5 py-1 font-mono text-[11px] font-semibold text-brand-teal sm:inline-block">
          PKR
        </span>
        <StatusBadge variant={badgeVariant} label={badgeLabel} />

        <button
          type="button"
          onClick={onRefreshHealth}
          disabled={healthState.loading}
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 transition-colors hover:border-teal-600/40 hover:bg-slate-50 hover:text-slate-900 disabled:opacity-50"
          title="Check connection"
        >
          <RefreshCw
            className={`h-3.5 w-3.5 text-brand-teal ${
              healthState.loading ? "animate-spin" : ""
            }`}
          />
          <span className="hidden sm:inline">Refresh</span>
        </button>
      </div>
    </header>
  );
}
