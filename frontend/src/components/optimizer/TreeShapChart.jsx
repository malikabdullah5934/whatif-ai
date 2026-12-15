import { useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import GlassCard from "../ui/GlassCard";
import StatusBadge from "../ui/StatusBadge";
import { getFriendlyFeatureLabel } from "../../utils/formatters";

function ShapTooltip({ active, payload }) {
  if (!active || !payload || !payload.length) return null;
  const item = payload[0].payload;
  const val = Number(item.mean_shap_value);
  return (
    <div className="rounded-lg border border-slate-200 bg-white px-3.5 py-2.5 text-xs shadow-lg">
      <p className="font-semibold text-slate-900">{item.friendlyLabel}</p>
      <p className="mt-1 font-mono text-[11px] text-slate-500">
        Average Value: {Number(item.mean_feature_value).toFixed(2)}
      </p>
      <p
        className={`mt-1 font-mono text-xs font-semibold ${
          val > 0
            ? "text-emerald-600"
            : val < 0
            ? "text-rose-600"
            : "text-slate-600"
        }`}
      >
        Sales Impact: {val > 0 ? "+" : ""}
        {val.toFixed(2)} units/day ({Number(item.share_pct).toFixed(1)}% share)
      </p>
    </div>
  );
}

export default function TreeShapChart({
  optimalExplanation = null,
  baselineExplanation = null,
}) {
  const [viewMode, setViewMode] = useState(
    optimalExplanation ? "optimal" : "baseline"
  );

  const activeExp =
    viewMode === "optimal" && optimalExplanation
      ? optimalExplanation
      : baselineExplanation || optimalExplanation;

  const attributions = (activeExp?.attributions || [])
    .slice(0, 10)
    .map((item) => ({
      ...item,
      friendlyLabel: getFriendlyFeatureLabel(item.feature),
    }));

  return (
    <GlassCard className="p-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h3 className="text-sm font-semibold text-slate-900">
            Why the AI Recommends This (Key Sales Drivers)
          </h3>
          <p className="text-xs text-slate-500">
            Green bars boost daily sales; red bars pull sales down
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {optimalExplanation && baselineExplanation && (
            <div className="inline-flex rounded-lg border border-slate-200 bg-slate-50 p-0.5 text-[11px]">
              <button
                type="button"
                onClick={() => setViewMode("optimal")}
                className={`rounded-md px-2.5 py-1 font-medium transition-colors ${
                  viewMode === "optimal"
                    ? "bg-brand-teal text-white shadow-sm"
                    : "text-slate-600 hover:text-slate-900"
                }`}
              >
                Recommended Price
              </button>
              <button
                type="button"
                onClick={() => setViewMode("baseline")}
                className={`rounded-md px-2.5 py-1 font-medium transition-colors ${
                  viewMode === "baseline"
                    ? "bg-brand-teal text-white shadow-sm"
                    : "text-slate-600 hover:text-slate-900"
                }`}
              >
                Current Price
              </button>
            </div>
          )}
          <StatusBadge variant="online" label="Key Sales Drivers" />
        </div>
      </div>

      {!activeExp || attributions.length === 0 ? (
        <div className="mt-4 rounded-lg border border-slate-200 bg-slate-50 px-4 py-8 text-center text-xs text-slate-500">
          Sales drivers will appear after you run Best Price Finder.
        </div>
      ) : (
        <>
          <div className="mt-4 grid grid-cols-1 gap-2.5 rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs sm:grid-cols-3">
            <div>
              <span className="text-[11px] text-slate-500">
                Starting Baseline
              </span>
              <p className="font-mono font-semibold text-slate-900">
                {Number(activeExp.base_value_units_per_step).toFixed(1)} units/day
              </p>
            </div>
            <div>
              <span className="text-[11px] text-slate-500">
                Final Predicted Sales
              </span>
              <p className="font-mono font-semibold text-brand-teal">
                {Number(activeExp.reconstructed_units_per_step).toFixed(1)} units/day
              </p>
            </div>
            <div>
              <span className="text-[11px] text-slate-500">
                Explanation Accuracy
              </span>
              <p className="font-mono font-semibold text-emerald-600">
                Exact (err {Number(activeExp.additivity_error).toFixed(4)})
              </p>
            </div>
          </div>

          <div className="mt-4 h-80 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={attributions}
                layout="vertical"
                margin={{ top: 8, right: 24, left: 20, bottom: 8 }}
              >
                <CartesianGrid
                  strokeDasharray="3 3"
                  stroke="#E2E8F0"
                  horizontal={false}
                />
                <XAxis
                  type="number"
                  tick={{ fill: "#64748B", fontSize: 11 }}
                  axisLine={{ stroke: "#CBD5E1" }}
                  tickLine={false}
                  tickFormatter={(v) => `${v > 0 ? "+" : ""}${v.toFixed(1)}`}
                />
                <YAxis
                  type="category"
                  dataKey="friendlyLabel"
                  width={165}
                  tick={{ fill: "#334155", fontSize: 11 }}
                  axisLine={false}
                  tickLine={false}
                />
                <Tooltip
                  content={<ShapTooltip />}
                  cursor={{ fill: "rgba(13, 122, 110, 0.08)" }}
                />
                <ReferenceLine x={0} stroke="#94A3B8" strokeWidth={1.5} />
                <Bar dataKey="mean_shap_value" radius={[4, 4, 4, 4]} maxBarSize={22}>
                  {attributions.map((entry) => (
                    <Cell
                      key={entry.feature}
                      fill={
                        entry.mean_shap_value > 1e-6
                          ? "#059669"
                          : entry.mean_shap_value < -1e-6
                          ? "#E11D48"
                          : "#94A3B8"
                      }
                    />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </>
      )}
    </GlassCard>
  );
}
