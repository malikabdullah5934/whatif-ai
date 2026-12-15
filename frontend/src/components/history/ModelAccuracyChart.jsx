import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import GlassCard from "../ui/GlassCard";
import StatusBadge from "../ui/StatusBadge";

function AccuracyTooltip({ active, payload }) {
  if (!active || !payload || !payload.length) return null;
  const pt = payload[0].payload;
  return (
    <div className="rounded-lg border border-slate-200 bg-white px-3.5 py-2.5 text-xs shadow-lg">
      <p className="border-b border-slate-200 pb-1.5 font-semibold text-slate-900">
        {pt.dataset_name || "Sales File"} ({pt.horizon_days}d)
      </p>
      <div className="mt-1.5 space-y-1 font-mono text-[11px]">
        <p className="font-semibold text-brand-teal">
          AI Avg Error: ±{Number(pt.mae).toFixed(1)} units
        </p>
        <p className="text-violet-600">
          Simple Baseline Error: ±{Number(pt.baseline_mae).toFixed(1)} units
        </p>
        <p className="font-semibold text-emerald-600">
          Pattern Match: {Math.max(0, Math.round(pt.r2_score * 100))}%
        </p>
      </div>
    </div>
  );
}

export default function ModelAccuracyChart({ trend = [] }) {
  const chartData = trend.map((item, idx) => ({
    ...item,
    runLabel: `Forecast #${idx + 1}`,
  }));

  return (
    <GlassCard className="p-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h3 className="text-sm font-semibold text-slate-900">
            Forecast Accuracy Over Time
          </h3>
          <p className="text-xs text-slate-500">
            Average daily unit error across your saved forecasts (lower is
            better)
          </p>
        </div>
        <StatusBadge variant="online" label="AI Sales Forecast" />
      </div>

      {chartData.length === 0 ? (
        <div className="mt-4 rounded-lg border border-slate-200 bg-slate-50 px-4 py-8 text-center text-xs text-slate-500">
          No saved forecasts yet. Build a Sales Forecast first to track accuracy.
        </div>
      ) : (
        <div className="mt-5 h-72 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart
              data={chartData}
              margin={{ top: 10, right: 16, left: 4, bottom: 8 }}
            >
              <CartesianGrid
                strokeDasharray="3 3"
                stroke="#E2E8F0"
                vertical={false}
              />
              <XAxis
                dataKey="runLabel"
                tick={{ fill: "#64748B", fontSize: 11 }}
                axisLine={{ stroke: "#CBD5E1" }}
                tickLine={false}
              />
              <YAxis
                tick={{ fill: "#64748B", fontSize: 11 }}
                axisLine={false}
                tickLine={false}
              />
              <Tooltip content={<AccuracyTooltip />} />
              <Legend wrapperStyle={{ fontSize: "12px", color: "#475569" }} />
              <Line
                type="monotone"
                dataKey="mae"
                name="AI Avg Error (Units)"
                stroke="#0D7A6E"
                strokeWidth={2.5}
                dot={{ r: 4, fill: "#0D7A6E" }}
              />
              <Line
                type="monotone"
                dataKey="baseline_mae"
                name="Simple Baseline Error"
                stroke="#7C3AED"
                strokeWidth={2}
                strokeDasharray="5 5"
                dot={{ r: 3, fill: "#7C3AED" }}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
      )}
    </GlassCard>
  );
}
