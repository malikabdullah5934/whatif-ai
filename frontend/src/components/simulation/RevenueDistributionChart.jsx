import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import GlassCard from "../ui/GlassCard";
import StatusBadge from "../ui/StatusBadge";
import { formatPKR, formatPKRCompact } from "../../utils/formatters";

function DistTooltip({ active, payload }) {
  if (!active || !payload || !payload.length) return null;
  const bin = payload[0].payload;
  return (
    <div className="rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs shadow-lg">
      <p className="font-mono font-semibold text-slate-900">
        {formatPKR(bin.bin_start)} – {formatPKR(bin.bin_end)}
      </p>
      <p className="mt-1 font-mono font-semibold text-brand-teal">
        {bin.count.toLocaleString()} simulated outcomes ({bin.pct}% chance)
      </p>
    </div>
  );
}

export default function RevenueDistributionChart({
  histogram = [],
  nSimulations = 0,
}) {
  return (
    <GlassCard className="p-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h3 className="text-sm font-semibold text-slate-900">
            Possible Revenue Outcomes (PKR)
          </h3>
          <p className="text-xs text-slate-500">
            How likely each total revenue outcome is across{" "}
            {nSimulations.toLocaleString()} simulated futures
          </p>
        </div>
        <StatusBadge variant="online" label="Risk Simulation" />
      </div>

      {histogram.length === 0 ? (
        <div className="mt-4 rounded-lg border border-slate-200 bg-slate-50 px-4 py-8 text-center text-xs text-slate-500">
          Revenue distribution is unavailable because your uploaded file does
          not include a selling price column.
        </div>
      ) : (
        <div className="mt-5 h-72 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart
              data={histogram}
              margin={{ top: 8, right: 16, left: 4, bottom: 20 }}
            >
              <CartesianGrid
                strokeDasharray="3 3"
                stroke="#E2E8F0"
                vertical={false}
              />
              <XAxis
                dataKey="bin_start"
                tick={{ fill: "#64748B", fontSize: 10 }}
                axisLine={{ stroke: "#CBD5E1" }}
                tickLine={false}
                interval={2}
                tickFormatter={(v) => formatPKRCompact(v)}
              />
              <YAxis
                unit="%"
                tick={{ fill: "#64748B", fontSize: 11 }}
                axisLine={false}
                tickLine={false}
              />
              <Tooltip
                content={<DistTooltip />}
                cursor={{ fill: "rgba(13, 122, 110, 0.08)" }}
              />
              <Bar
                dataKey="pct"
                fill="#0D7A6E"
                radius={[4, 4, 0, 0]}
                maxBarSize={32}
              />
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}
    </GlassCard>
  );
}
