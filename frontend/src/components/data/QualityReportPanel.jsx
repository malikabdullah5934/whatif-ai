import {
  AlertTriangle,
  Calendar,
  CheckCircle2,
  Copy,
  Info,
  Package,
  Rows3,
  ShieldAlert,
  Store,
  XCircle,
} from "lucide-react";
import GlassCard from "../ui/GlassCard";
import StatusBadge from "../ui/StatusBadge";

function scoreAccent(score) {
  if (score >= 85) return "text-brand-teal";
  if (score >= 65) return "text-amber-600";
  return "text-rose-600";
}

function warningStyle(severity) {
  if (severity === "error") {
    return {
      border: "border-rose-200 bg-rose-50 text-rose-800",
      icon: XCircle,
      iconColor: "text-rose-600",
    };
  }
  if (severity === "warning") {
    return {
      border: "border-amber-200 bg-amber-50 text-amber-800",
      icon: AlertTriangle,
      iconColor: "text-amber-600",
    };
  }
  return {
    border: "border-emerald-200 bg-brand-mint text-slate-700",
    icon: Info,
    iconColor: "text-brand-teal",
  };
}

export default function QualityReportPanel({ profile }) {
  if (!profile) return null;

  const components = profile.score_breakdown?.components || {};
  const breakdownRows = [
    { key: "completeness", label: "Completeness", data: components.completeness },
    { key: "uniqueness", label: "Uniqueness", data: components.uniqueness },
    {
      key: "numeric_validity",
      label: "Numeric Validity",
      data: components.numeric_validity,
    },
    {
      key: "date_validity",
      label: "Date Validity",
      data: components.date_validity,
    },
  ].filter((item) => item.data);

  const dateRangeText =
    profile.date_range?.min && profile.date_range?.max
      ? `${profile.date_range.min} → ${profile.date_range.max}`
      : "Not Detected";

  return (
    <div className="space-y-6">
      {/* Core Profiling KPI Strip */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <GlassCard accent="emerald" className="p-5">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium uppercase tracking-wider text-slate-500">
              Data Quality Score
            </span>
            <StatusBadge
              variant={profile.status === "ready" ? "online" : "pending"}
              label={profile.status}
            />
          </div>
          <p
            className={`mt-3 font-mono text-3xl font-semibold ${scoreAccent(
              profile.quality_score
            )}`}
          >
            {profile.quality_score.toFixed(1)}
            <span className="text-base text-slate-400"> / 100</span>
          </p>
          <p className="mt-1 text-xs text-slate-500">
            Transparent weighted score across 4 dimensions
          </p>
        </GlassCard>

        <GlassCard className="p-5">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium uppercase tracking-wider text-slate-500">
              Rows &amp; Columns
            </span>
            <Rows3 className="h-4 w-4 text-brand-teal" />
          </div>
          <p className="mt-3 font-mono text-2xl font-semibold text-slate-900">
            {profile.total_rows.toLocaleString()}
            <span className="ml-2 text-sm font-normal text-slate-500">
              × {profile.total_columns} cols
            </span>
          </p>
          <p className="mt-1 text-xs text-slate-500">
            Missing cells:{" "}
            <span className="font-mono font-medium text-slate-700">
              {profile.total_missing_cells.toLocaleString()} ({profile.missing_pct}%)
            </span>
          </p>
        </GlassCard>

        <GlassCard className="p-5">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium uppercase tracking-wider text-slate-500">
              Duplicates &amp; Invalid Values
            </span>
            <Copy className="h-4 w-4 text-violet-600" />
          </div>
          <p className="mt-3 font-mono text-2xl font-semibold text-slate-900">
            {profile.duplicate_rows.toLocaleString()}
            <span className="ml-2 text-sm font-normal text-slate-500">
              duplicates
            </span>
          </p>
          <p className="mt-1 text-xs text-slate-500">
            Invalid numeric:{" "}
            <span className="font-mono font-medium text-slate-700">
              {profile.invalid_numeric_cells}
            </span>{" "}
            · Invalid date:{" "}
            <span className="font-mono font-medium text-slate-700">
              {profile.invalid_date_cells}
            </span>
          </p>
        </GlassCard>

        <GlassCard className="p-5">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium uppercase tracking-wider text-slate-500">
              Retail Coverage
            </span>
            <Package className="h-4 w-4 text-brand-teal" />
          </div>
          <div className="mt-3 space-y-1.5 text-xs">
            <div className="flex items-center justify-between">
              <span className="flex items-center gap-1.5 text-slate-500">
                <Package className="h-3.5 w-3.5 text-brand-teal" />
                Unique Products
              </span>
              <span className="font-mono font-medium text-slate-900">
                {profile.unique_products !== null
                  ? profile.unique_products.toLocaleString()
                  : "Not Detected"}
              </span>
            </div>
            <div className="flex items-center justify-between">
              <span className="flex items-center gap-1.5 text-slate-500">
                <Store className="h-3.5 w-3.5 text-violet-600" />
                Unique Stores
              </span>
              <span className="font-mono font-medium text-slate-900">
                {profile.unique_stores !== null
                  ? profile.unique_stores.toLocaleString()
                  : "Not Detected"}
              </span>
            </div>
            <div className="flex items-center justify-between">
              <span className="flex items-center gap-1.5 text-slate-500">
                <Calendar className="h-3.5 w-3.5 text-emerald-600" />
                Date Range
              </span>
              <span className="font-mono text-[11px] font-medium text-slate-700">
                {dateRangeText}
              </span>
            </div>
          </div>
        </GlassCard>
      </div>

      {/* Transparent Score Breakdown + Warnings */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <GlassCard className="p-6">
          <h3 className="text-sm font-semibold text-slate-900">
            Transparent Quality Score Calculation
          </h3>
          <p className="mt-1 font-mono text-[11px] text-slate-500">
            {profile.score_breakdown?.formula}
          </p>

          <div className="mt-4 space-y-3.5">
            {breakdownRows.map(({ key, label, data }) => (
              <div key={key} className="space-y-1">
                <div className="flex items-center justify-between text-xs">
                  <span className="font-medium text-slate-700">
                    {label}{" "}
                    <span className="font-mono text-[11px] text-slate-400">
                      (weight {Math.round(data.weight * 100)}%)
                    </span>
                  </span>
                  <span className="font-mono font-semibold text-brand-teal">
                    {Number(data.score).toFixed(1)}%
                  </span>
                </div>
                <div className="h-2 w-full overflow-hidden rounded-full bg-slate-100">
                  <div
                    className="h-full rounded-full bg-brand-teal"
                    style={{ width: `${Math.min(100, Math.max(0, data.score))}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </GlassCard>

        <GlassCard className="p-6">
          <div className="flex items-center justify-between">
            <h3 className="flex items-center gap-2 text-sm font-semibold text-slate-900">
              <ShieldAlert className="h-4 w-4 text-amber-600" />
              Validation Warnings
            </h3>
            <span className="font-mono text-xs text-slate-500">
              {profile.warnings?.length || 0} item(s)
            </span>
          </div>

          {profile.warnings && profile.warnings.length > 0 ? (
            <ul className="mt-4 max-h-60 space-y-2.5 overflow-y-auto pr-1">
              {profile.warnings.map((w, idx) => {
                const style = warningStyle(w.severity);
                const Icon = style.icon;
                return (
                  <li
                    key={`${w.code}-${w.column || idx}`}
                    className={`flex items-start gap-2.5 rounded-lg border px-3.5 py-2.5 text-xs ${style.border}`}
                  >
                    <Icon className={`mt-0.5 h-4 w-4 shrink-0 ${style.iconColor}`} />
                    <div>
                      <p className="font-medium">{w.message}</p>
                      <p className="mt-0.5 font-mono text-[10px] uppercase tracking-wider opacity-75">
                        {w.code}
                        {w.column ? ` · ${w.column}` : ""}
                      </p>
                    </div>
                  </li>
                );
              })}
            </ul>
          ) : (
            <div className="mt-4 flex items-center gap-2.5 rounded-lg border border-emerald-200 bg-brand-mint px-4 py-3 text-xs text-emerald-800">
              <CheckCircle2 className="h-4 w-4 shrink-0 text-brand-teal" />
              <span>
                No validation warnings detected. All columns passed completeness,
                type, and duplicate checks.
              </span>
            </div>
          )}
        </GlassCard>
      </div>
    </div>
  );
}
