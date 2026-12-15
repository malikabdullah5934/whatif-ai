import {
  Area,
  CartesianGrid,
  ComposedChart,
  Legend,
  Line,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import GlassCard from "../ui/GlassCard";
import StatusBadge from "../ui/StatusBadge";
import { formatPKR, formatPKRCompact } from "../../utils/formatters";

function FrontierTooltip({ active, payload }) {
  if (!active || !payload || !payload.length) return null;
  const pt = payload[0].payload;
  return (
    <div className="rounded-lg border border-slate-200 bg-white px-3.5 py-2.5 text-xs shadow-lg">
      <div className="flex items-center justify-between gap-4 border-b border-slate-200 pb-1.5">
        <span className="font-mono font-semibold text-slate-900">
          Price {pt.price_change_pct > 0 ? "+" : ""}
          {pt.price_change_pct}%
        </span>
        <span
          className={`font-mono text-[10px] font-semibold uppercase ${
            pt.feasible ? "text-emerald-600" : "text-rose-600"
          }`}
        >
          {pt.feasible ? "Safe" : "Breaks Rule"}
        </span>
      </div>
      <div className="mt-1.5 space-y-1 font-mono text-[11px]">
        <p className="text-slate-600">
          Final Price: {formatPKR(pt.effective_price)}
        </p>
        <p className="text-slate-600">
          Expected Sales: {Math.round(pt.units).toLocaleString()} units
        </p>
        <p className="font-semibold text-brand-teal">
          Revenue: {formatPKR(pt.revenue)}
        </p>
        {pt.profit !== null && pt.profit !== undefined && (
          <p className="font-semibold text-emerald-600">
            Profit: {formatPKR(pt.profit)} ({Number(pt.margin_pct).toFixed(1)}%
            margin)
          </p>
        )}
      </div>
    </div>
  );
}

export default function SensitivityFrontierChart({
  frontier = [],
  optimalPriceChangePct = null,
  frontierDiscountPct = 0,
  hasProfit = false,
}) {
  return (
    <GlassCard accent="teal" className="p-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h3 className="text-sm font-semibold text-slate-900">
            How Price Changes Affect Revenue{hasProfit ? " & Profit" : ""}
          </h3>
          <p className="text-xs text-slate-500">
            Comparing different price levels while keeping discount at{" "}
            {Number(frontierDiscountPct).toFixed(1)}%
          </p>
        </div>
        <StatusBadge variant="online" label="Best Price Curve" />
      </div>

      {frontier.length === 0 ? (
        <div className="mt-4 rounded-lg border border-slate-200 bg-slate-50 px-4 py-8 text-center text-xs text-slate-500">
          No price comparison points available for this run.
        </div>
      ) : (
        <div className="mt-5 h-72 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <ComposedChart
              data={frontier}
              margin={{ top: 12, right: 20, left: 10, bottom: 12 }}
            >
              <defs>
                <linearGradient id="frontierRevGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#0D7A6E" stopOpacity={0.22} />
                  <stop offset="95%" stopColor="#0D7A6E" stopOpacity={0.0} />
                </linearGradient>
              </defs>
              <CartesianGrid
                strokeDasharray="3 3"
                stroke="#E2E8F0"
                vertical={false}
              />
              <XAxis
                dataKey="price_change_pct"
                type="number"
                domain={["dataMin", "dataMax"]}
                tick={{ fill: "#64748B", fontSize: 11 }}
                axisLine={{ stroke: "#CBD5E1" }}
                tickLine={false}
                tickFormatter={(v) => `${v > 0 ? "+" : ""}${v}%`}
              />
              <YAxis
                tick={{ fill: "#64748B", fontSize: 11 }}
                axisLine={false}
                tickLine={false}
                tickFormatter={(v) => formatPKRCompact(v)}
              />
              <Tooltip content={<FrontierTooltip />} />
              <Legend wrapperStyle={{ fontSize: "12px", color: "#475569" }} />
              <ReferenceLine
                x={0}
                stroke="#94A3B8"
                strokeDasharray="4 4"
                label={{
                  value: "Current Price",
                  position: "insideTopLeft",
                  fill: "#64748B",
                  fontSize: 10,
                }}
              />
              {optimalPriceChangePct !== null &&
                optimalPriceChangePct !== undefined && (
                  <ReferenceLine
                    x={optimalPriceChangePct}
                    stroke="#7C3AED"
                    strokeWidth={2}
                    label={{
                      value: `Best (${optimalPriceChangePct > 0 ? "+" : ""}${optimalPriceChangePct}%)`,
                      position: "top",
                      fill: "#6D28D9",
                      fontSize: 11,
                    }}
                  />
                )}
              <Area
                type="monotone"
                dataKey="revenue"
                name="Projected Revenue (PKR)"
                stroke="#0D7A6E"
                strokeWidth={2}
                fill="url(#frontierRevGrad)"
              />
              {hasProfit && (
                <Line
                  type="monotone"
                  dataKey="profit"
                  name="Projected Profit (PKR)"
                  stroke="#059669"
                  strokeWidth={2.5}
                  dot={{ r: 3, fill: "#059669" }}
                />
              )}
            </ComposedChart>
          </ResponsiveContainer>
        </div>
      )}
    </GlassCard>
  );
}
