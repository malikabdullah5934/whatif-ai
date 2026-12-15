import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import GlassCard from "../ui/GlassCard";
import StatusBadge from "../ui/StatusBadge";
import { formatPKR, formatPKRCompact } from "../../utils/formatters";

function CompareTooltip({ active, payload, label }) {
  if (!active || !payload || !payload.length) return null;
  return (
    <div className="rounded-lg border border-slate-200 bg-white px-3.5 py-2.5 text-xs shadow-lg">
      <p className="border-b border-slate-200 pb-1.5 font-semibold text-slate-900">
        {label}
      </p>
      <div className="mt-1.5 space-y-1 font-mono text-[11px]">
        {payload.map((entry) => (
          <p key={entry.dataKey} style={{ color: entry.color }} className="font-semibold">
            {entry.name}: {formatPKR(entry.value)}
          </p>
        ))}
      </div>
    </div>
  );
}

export default function ScenarioComparisonChart({ scenarios = [] }) {
  const chartData = scenarios.map((s) => ({
    name: s.name.length > 22 ? `${s.name.slice(0, 20)}…` : s.name,
    p10: s.p10_revenue ?? 0,
    p50: s.p50_revenue ?? 0,
    p90: s.p90_revenue ?? 0,
  }));

  return (
    <GlassCard accent="teal" className="p-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h3 className="text-sm font-semibold text-slate-900">
            Side-by-Side Scenario Comparison (PKR)
          </h3>
          <p className="text-xs text-slate-500">
            Comparing Conservative, Expected, and Best-Case revenue across{" "}
            {scenarios.length} selected scenarios
          </p>
        </div>
        <StatusBadge variant="online" label="Risk Simulation" />
      </div>

      {scenarios.length < 2 ? (
        <div className="mt-4 rounded-lg border border-slate-200 bg-slate-50 px-4 py-8 text-center text-xs text-slate-500">
          Tick at least 2 saved scenarios in the table below to compare them
          side-by-side.
        </div>
      ) : (
        <>
          <div className="mt-5 h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={chartData}
                margin={{ top: 10, right: 16, left: 10, bottom: 8 }}
              >
                <CartesianGrid
                  strokeDasharray="3 3"
                  stroke="#E2E8F0"
                  vertical={false}
                />
                <XAxis
                  dataKey="name"
                  tick={{ fill: "#334155", fontSize: 11 }}
                  axisLine={{ stroke: "#CBD5E1" }}
                  tickLine={false}
                />
                <YAxis
                  tick={{ fill: "#64748B", fontSize: 11 }}
                  axisLine={false}
                  tickLine={false}
                  tickFormatter={(v) => formatPKRCompact(v)}
                />
                <Tooltip
                  content={<CompareTooltip />}
                  cursor={{ fill: "rgba(13, 122, 110, 0.08)" }}
                />
                <Legend wrapperStyle={{ fontSize: "12px", color: "#475569" }} />
                <Bar
                  dataKey="p10"
                  name="Conservative"
                  fill="#D97706"
                  radius={[4, 4, 0, 0]}
                  maxBarSize={28}
                />
                <Bar
                  dataKey="p50"
                  name="Expected"
                  fill="#0D7A6E"
                  radius={[4, 4, 0, 0]}
                  maxBarSize={28}
                />
                <Bar
                  dataKey="p90"
                  name="Best-Case"
                  fill="#2563EB"
                  radius={[4, 4, 0, 0]}
                  maxBarSize={28}
                />
              </BarChart>
            </ResponsiveContainer>
          </div>

          <div className="mt-5 overflow-x-auto border-t border-slate-200 pt-4">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 text-[11px] uppercase tracking-wider text-slate-500">
                  <th className="pb-2 pr-4">Scenario</th>
                  <th className="pb-2 pr-4">Price &amp; Discount</th>
                  <th className="pb-2 pr-4">Expected Revenue</th>
                  <th className="pb-2 pr-4">Worst-Case Floor</th>
                  <th className="pb-2 pr-4">Expected Profit</th>
                  <th className="pb-2">Beat Current Plan</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 font-mono">
                {scenarios.map((s) => (
                  <tr key={s.id}>
                    <td className="py-2 pr-4 font-sans font-medium text-slate-900">
                      {s.name}
                    </td>
                    <td className="py-2 pr-4 text-slate-600">
                      Price {s.price_change_pct > 0 ? "+" : ""}
                      {s.price_change_pct}% · Disc {s.target_discount_pct}%
                    </td>
                    <td className="py-2 pr-4 font-semibold text-brand-teal">
                      {formatPKR(s.p50_revenue)}
                    </td>
                    <td className="py-2 pr-4 text-amber-700">
                      {formatPKR(s.var_95_revenue)}
                    </td>
                    <td className="py-2 pr-4 font-semibold text-emerald-600">
                      {s.unit_cost !== null && s.unit_cost !== undefined
                        ? formatPKR(s.p50_profit)
                        : "Cost Not Entered"}
                    </td>
                    <td className="py-2 text-slate-700">
                      {s.prob_beat_baseline !== null &&
                      s.prob_beat_baseline !== undefined
                        ? `${Number(s.prob_beat_baseline).toFixed(1)}%`
                        : "N/A"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </GlassCard>
  );
}
