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
import { formatPKR } from "../../utils/formatters";

const SEGMENT_LABELS = {
  train: "Past Sales",
  validation: "Accuracy Check",
  future: "Future Forecast",
};

function ForecastTooltip({ active, payload, label }) {
  if (!active || !payload || !payload.length) return null;
  const row = payload[0].payload;
  return (
    <div className="rounded-lg border border-slate-200 bg-white px-3.5 py-2.5 text-xs shadow-lg">
      <div className="flex items-center justify-between gap-4">
        <span className="font-mono font-semibold text-slate-900">{label}</span>
        <span className="font-mono text-[10px] font-semibold uppercase tracking-wider text-brand-teal">
          {SEGMENT_LABELS[row.segment] || row.segment}
        </span>
      </div>
      <div className="mt-1.5 space-y-1 font-mono text-[11px]">
        {row.actual_units !== null && row.actual_units !== undefined && (
          <p className="text-brand-teal">
            Actual Sales:{" "}
            {Number(row.actual_units).toLocaleString(undefined, {
              maximumFractionDigits: 1,
            })}{" "}
            units
          </p>
        )}
        {row.validation_pred !== null && row.validation_pred !== undefined && (
          <p className="text-blue-600">
            AI Test Prediction:{" "}
            {Number(row.validation_pred).toLocaleString(undefined, {
              maximumFractionDigits: 1,
            })}{" "}
            units
          </p>
        )}
        {row.future_pred !== null && row.future_pred !== undefined && (
          <p className="text-violet-600">
            Future Forecast:{" "}
            {Number(row.future_pred).toLocaleString(undefined, {
              maximumFractionDigits: 1,
            })}{" "}
            units
          </p>
        )}
        {row.predicted_revenue !== null && row.predicted_revenue !== undefined && (
          <p className="font-semibold text-slate-800">
            Est. Revenue: {formatPKR(row.predicted_revenue)}
          </p>
        )}
      </div>
    </div>
  );
}

export default function ForecastChart({ points = [] }) {
  const chartData = points.map((pt) => ({
    forecast_date: pt.forecast_date,
    segment: pt.segment,
    actual_units: pt.actual_units,
    validation_pred: pt.segment === "validation" ? pt.predicted_units : null,
    future_pred: pt.segment === "future" ? pt.predicted_units : null,
    predicted_revenue: pt.predicted_revenue,
  }));

  return (
    <GlassCard accent="teal" className="p-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h3 className="text-sm font-semibold text-slate-900">
            Past Sales &amp; Future Forecast
          </h3>
          <p className="text-xs text-slate-500">
            Your actual sales history, how well the AI matched recent days, and
            expected future demand
          </p>
        </div>
        <StatusBadge variant="online" label="AI Sales Forecast" />
      </div>

      <div className="mt-5 h-80 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart
            data={chartData}
            margin={{ top: 10, right: 20, left: 4, bottom: 12 }}
          >
            <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
            <XAxis
              dataKey="forecast_date"
              tick={{ fill: "#64748B", fontSize: 11 }}
              axisLine={{ stroke: "#CBD5E1" }}
              tickLine={false}
              minTickGap={24}
            />
            <YAxis
              tick={{ fill: "#64748B", fontSize: 11 }}
              axisLine={false}
              tickLine={false}
            />
            <Tooltip content={<ForecastTooltip />} />
            <Legend wrapperStyle={{ fontSize: "12px", paddingTop: "8px", color: "#475569" }} />
            <Line
              type="monotone"
              dataKey="actual_units"
              name="Actual Sales"
              stroke="#0D7A6E"
              strokeWidth={2}
              dot={false}
              connectNulls={false}
            />
            <Line
              type="monotone"
              dataKey="validation_pred"
              name="AI Accuracy Check"
              stroke="#2563EB"
              strokeWidth={2}
              strokeDasharray="5 4"
              dot={false}
              connectNulls={false}
            />
            <Line
              type="monotone"
              dataKey="future_pred"
              name="Future Forecast"
              stroke="#7C3AED"
              strokeWidth={2.5}
              dot={{ r: 2.5, fill: "#7C3AED" }}
              connectNulls={false}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </GlassCard>
  );
}
