import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { CheckCircle2 } from "lucide-react";
import GlassCard from "../ui/GlassCard";

function CustomTooltip({ active, payload }) {
  if (!active || !payload || !payload.length) return null;
  const item = payload[0].payload;
  return (
    <div className="rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs shadow-lg">
      <p className="font-mono font-semibold text-slate-900">{item.column_name}</p>
      <p className="mt-1 text-slate-600">
        Missing:{" "}
        <span className="font-mono font-semibold text-brand-teal">
          {item.missing_count.toLocaleString()} ({item.missing_pct}%)
        </span>
      </p>
    </div>
  );
}

export default function MissingValuesChart({ columns = [] }) {
  const missingCols = columns.filter((c) => c.missing_count > 0);

  return (
    <GlassCard className="p-6">
      <div className="flex items-center justify-between">
        <div>
          <h3 className="text-sm font-semibold text-slate-900">
            Missing Values by Column
          </h3>
          <p className="text-xs text-slate-500">
            Percentage of missing cells detected per column (unmodified)
          </p>
        </div>
        <span className="font-mono text-xs text-slate-500">
          {missingCols.length} / {columns.length} columns with nulls
        </span>
      </div>

      {missingCols.length === 0 ? (
        <div className="mt-4 flex items-center gap-2.5 rounded-lg border border-emerald-200 bg-brand-mint px-4 py-5 text-xs text-emerald-800">
          <CheckCircle2 className="h-4 w-4 shrink-0 text-brand-teal" />
          <span>
            Zero missing values detected across all {columns.length} columns.
          </span>
        </div>
      ) : (
        <div className="mt-5 h-64 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart
              data={missingCols}
              margin={{ top: 8, right: 16, left: 0, bottom: 20 }}
            >
              <CartesianGrid
                strokeDasharray="3 3"
                stroke="#E2E8F0"
                vertical={false}
              />
              <XAxis
                dataKey="column_name"
                tick={{ fill: "#64748B", fontSize: 11 }}
                axisLine={{ stroke: "#CBD5E1" }}
                tickLine={false}
                interval={0}
                angle={missingCols.length > 6 ? -25 : 0}
                textAnchor={missingCols.length > 6 ? "end" : "middle"}
              />
              <YAxis
                unit="%"
                domain={[0, 100]}
                tick={{ fill: "#64748B", fontSize: 11 }}
                axisLine={false}
                tickLine={false}
              />
              <Tooltip
                content={<CustomTooltip />}
                cursor={{ fill: "rgba(13, 122, 110, 0.08)" }}
              />
              <Bar
                dataKey="missing_pct"
                fill="#0D7A6E"
                radius={[6, 6, 0, 0]}
                maxBarSize={48}
              />
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}
    </GlassCard>
  );
}
