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
import { getFriendlyFeatureLabel } from "../../utils/formatters";

function ImportanceTooltip({ active, payload }) {
  if (!active || !payload || !payload.length) return null;
  const item = payload[0].payload;
  return (
    <div className="rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs shadow-lg">
      <p className="font-semibold text-slate-900">{item.friendlyLabel}</p>
      <p className="mt-1 font-mono font-semibold text-brand-teal">
        Influence on Sales: {(item.importance * 100).toFixed(1)}%
      </p>
    </div>
  );
}

export default function FeatureImportanceChart({ featureImportance = [] }) {
  const topFeatures = featureImportance.slice(0, 10).map((item) => ({
    ...item,
    friendlyLabel: getFriendlyFeatureLabel(item.feature),
    importance_pct: Number((item.importance * 100).toFixed(2)),
  }));

  return (
    <GlassCard className="p-6">
      <div className="flex items-center justify-between">
        <div>
          <h3 className="text-sm font-semibold text-slate-900">
            What Influences Your Sales Most
          </h3>
          <p className="text-xs text-slate-500">
            Top factors the AI used to predict daily demand (prices, discounts,
            and recent trends)
          </p>
        </div>
        <span className="font-mono text-xs text-slate-500">Top Factors</span>
      </div>

      <div className="mt-4 h-72 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart
            data={topFeatures}
            layout="vertical"
            margin={{ top: 4, right: 20, left: 20, bottom: 4 }}
          >
            <CartesianGrid
              strokeDasharray="3 3"
              stroke="#E2E8F0"
              horizontal={false}
            />
            <XAxis
              type="number"
              unit="%"
              tick={{ fill: "#64748B", fontSize: 11 }}
              axisLine={{ stroke: "#CBD5E1" }}
              tickLine={false}
            />
            <YAxis
              type="category"
              dataKey="friendlyLabel"
              width={150}
              tick={{ fill: "#334155", fontSize: 11 }}
              axisLine={false}
              tickLine={false}
            />
            <Tooltip
              content={<ImportanceTooltip />}
              cursor={{ fill: "rgba(13, 122, 110, 0.08)" }}
            />
            <Bar
              dataKey="importance_pct"
              fill="#0D7A6E"
              radius={[0, 6, 6, 0]}
              barSize={16}
            />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </GlassCard>
  );
}
