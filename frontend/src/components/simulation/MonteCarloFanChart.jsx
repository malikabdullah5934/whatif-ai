import { useState } from "react";
import {
  Area,
  CartesianGrid,
  ComposedChart,
  Legend,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import GlassCard from "../ui/GlassCard";
import StatusBadge from "../ui/StatusBadge";
import { formatPKR, formatPKRCompact } from "../../utils/formatters";

function FanTooltip({ active, payload, label, mode }) {
  if (!active || !payload || !payload.length) return null;
  const row = payload[0].payload;
  const isRev = mode === "revenue";
  const fmt = (v) =>
    v === null || v === undefined
      ? "—"
      : isRev
      ? formatPKR(v)
      : `${Number(v).toLocaleString(undefined, { maximumFractionDigits: 1 })} units`;

  return (
    <div className="rounded-lg border border-slate-200 bg-white px-3.5 py-2.5 text-xs shadow-lg">
      <p className="font-mono font-semibold text-slate-900">{label}</p>
      <div className="mt-1.5 space-y-1 font-mono text-[11px]">
        <p className="text-violet-600">
          Best-Case: {fmt(isRev ? row.p90_revenue : row.p90_units)}
        </p>
        <p className="font-semibold text-brand-teal">
          Expected: {fmt(isRev ? row.p50_revenue : row.p50_units)}
        </p>
        <p className="text-amber-600">
          Conservative: {fmt(isRev ? row.p10_revenue : row.p10_units)}
        </p>
        <p className="border-t border-slate-200 pt-1 text-slate-600">
          Current Plan: {fmt(isRev ? row.baseline_revenue : row.baseline_units)}
        </p>
      </div>
    </div>
  );
}

export default function MonteCarloFanChart({ fanSeries = [], hasRevenue = true }) {
  const [mode, setMode] = useState(hasRevenue ? "revenue" : "units");
  const activeMode = hasRevenue ? mode : "units";

  const chartData = fanSeries.map((pt) => {
    const p10 = activeMode === "revenue" ? pt.p10_revenue : pt.p10_units;
    const p90 = activeMode === "revenue" ? pt.p90_revenue : pt.p90_units;
    return {
      ...pt,
      band_base: p10,
      band_spread:
        p10 !== null && p90 !== null
          ? Math.max(0, Number((p90 - p10).toFixed(2)))
          : 0,
    };
  });

  return (
    <GlassCard accent="teal" className="p-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h3 className="text-sm font-semibold text-slate-900">
            Expected Sales Range (Conservative to Best-Case)
          </h3>
          <p className="text-xs text-slate-500">
            Shaded area shows the realistic range of daily outcomes compared to
            keeping your current prices
          </p>
        </div>

        <div className="flex items-center gap-2">
          <StatusBadge variant="online" label="Risk Simulation" />
          {hasRevenue && (
            <div className="inline-flex rounded-lg border border-slate-200 bg-slate-50 p-0.5 text-xs">
              <button
                type="button"
                onClick={() => setMode("revenue")}
                className={`rounded-md px-2.5 py-1 font-medium transition-colors ${
                  activeMode === "revenue"
                    ? "bg-brand-teal text-white shadow-sm"
                    : "text-slate-600 hover:text-slate-900"
                }`}
              >
                Revenue (PKR)
              </button>
              <button
                type="button"
                onClick={() => setMode("units")}
                className={`rounded-md px-2.5 py-1 font-medium transition-colors ${
                  activeMode === "units"
                    ? "bg-brand-teal text-white shadow-sm"
                    : "text-slate-600 hover:text-slate-900"
                }`}
              >
                Units
              </button>
            </div>
          )}
        </div>
      </div>

      <div className="mt-5 h-80 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <ComposedChart
            data={chartData}
            margin={{ top: 10, right: 20, left: 10, bottom: 12 }}
          >
            <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
            <XAxis
              dataKey="date"
              tick={{ fill: "#64748B", fontSize: 11 }}
              axisLine={{ stroke: "#CBD5E1" }}
              tickLine={false}
              minTickGap={20}
            />
            <YAxis
              tick={{ fill: "#64748B", fontSize: 11 }}
              axisLine={false}
              tickLine={false}
              tickFormatter={(v) =>
                activeMode === "revenue" ? formatPKRCompact(v) : v
              }
            />
            <Tooltip content={<FanTooltip mode={activeMode} />} />
            <Legend wrapperStyle={{ fontSize: "12px", paddingTop: "8px", color: "#475569" }} />
            <Area
              type="monotone"
              dataKey="band_base"
              stackId="fan"
              stroke="none"
              fill="transparent"
              legendType="none"
              isAnimationActive={false}
            />
            <Area
              type="monotone"
              dataKey="band_spread"
              name="Realistic Range (Conservative–Best)"
              stackId="fan"
              stroke="none"
              fill="rgba(13, 122, 110, 0.14)"
              isAnimationActive={false}
            />
            <Line
              type="monotone"
              dataKey={activeMode === "revenue" ? "baseline_revenue" : "baseline_units"}
              name="Current Plan"
              stroke="#64748B"
              strokeWidth={2}
              strokeDasharray="5 4"
              dot={false}
            />
            <Line
              type="monotone"
              dataKey={activeMode === "revenue" ? "p50_revenue" : "p50_units"}
              name="New Scenario (Expected)"
              stroke="#0D7A6E"
              strokeWidth={2.5}
              dot={{ r: 2.5, fill: "#0D7A6E" }}
            />
          </ComposedChart>
        </ResponsiveContainer>
      </div>
    </GlassCard>
  );
}
