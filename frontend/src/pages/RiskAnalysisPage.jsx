import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  ArrowRight,
  BarChart3,
  CheckCircle2,
  Info,
  RefreshCw,
  ShieldAlert,
  TrendingDown,
  TrendingUp,
} from "lucide-react";
import GlassCard from "../components/ui/GlassCard";
import StatusBadge from "../components/ui/StatusBadge";
import InfoTip from "../components/ui/InfoTip";
import RevenueDistributionChart from "../components/simulation/RevenueDistributionChart";
import { getSimulation, listSimulations } from "../services/simulationService";
import { formatPKR, formatSignedPct } from "../utils/formatters";

function formatPct(val, { signed = false, decimals = 1 } = {}) {
  if (val === null || val === undefined || Number.isNaN(Number(val))) {
    return "N/A";
  }
  const num = Number(val);
  const prefix = signed && num > 0 ? "+" : "";
  return `${prefix}${num.toFixed(decimals)}%`;
}

function formatCalibrationMethod(method) {
  switch (method) {
    case "empirical_residual_bootstrap":
      return "Based on Your Actual Past Sales Swings";
    case "normal_residual_std":
      return "Standard Bell-Curve Sales Swings";
    case "zero_residual_variance":
      return "Exact Line (No Past Swings Detected)";
    default:
      return method || "Standard";
  }
}

export default function RiskAnalysisPage() {
  const [runs, setRuns] = useState([]);
  const [selectedId, setSelectedId] = useState("");
  const [detail, setDetail] = useState(null);
  const [loadingList, setLoadingList] = useState(true);
  const [loadingDetail, setLoadingDetail] = useState(false);
  const [error, setError] = useState(null);

  const loadRuns = useCallback(async () => {
    setLoadingList(true);
    setError(null);
    try {
      const res = await listSimulations({ limit: 30, offset: 0 });
      const items = res.items || [];
      setRuns(items);
      if (items.length > 0) {
        setSelectedId((prev) =>
          prev && items.some((r) => r.id === prev) ? prev : items[0].id
        );
      } else {
        setSelectedId("");
        setDetail(null);
      }
    } catch (err) {
      setError(
        err?.response?.data?.detail ||
          err.message ||
          "Failed to load saved scenarios."
      );
    } finally {
      setLoadingList(false);
    }
  }, []);

  useEffect(() => {
    loadRuns();
  }, [loadRuns]);

  useEffect(() => {
    if (!selectedId) {
      setDetail(null);
      return;
    }
    let cancelled = false;
    setLoadingDetail(true);
    setError(null);
    getSimulation(selectedId)
      .then((data) => {
        if (!cancelled) setDetail(data);
      })
      .catch((err) => {
        if (!cancelled) {
          setError(
            err?.response?.data?.detail ||
              err.message ||
              "Failed to load scenario risk details."
          );
        }
      })
      .finally(() => {
        if (!cancelled) setLoadingDetail(false);
      });
    return () => {
      cancelled = true;
    };
  }, [selectedId]);

  const result = detail?.result || {};
  const warnings = Array.isArray(result.warnings) ? result.warnings : [];
  const hasTarget =
    detail?.revenue_target !== null && detail?.revenue_target !== undefined;
  const hasCost =
    detail?.unit_cost !== null && detail?.unit_cost !== undefined;

  const p10VsBaseline =
    detail?.baseline_total_revenue && detail?.p10_revenue !== null
      ? ((detail.p10_revenue - detail.baseline_total_revenue) /
          detail.baseline_total_revenue) *
        100
      : null;

  return (
    <div className="space-y-6">
      {/* Header & Simulation Selector */}
      <GlassCard accent="teal" className="p-6">
        <div className="flex flex-col justify-between gap-4 lg:flex-row lg:items-center">
          <div className="space-y-1.5">
            <div className="flex flex-wrap items-center gap-2.5">
              <span className="font-mono text-xs font-semibold uppercase tracking-widest text-brand-teal">
                Downside &amp; Target Safety
              </span>
              <StatusBadge variant="online" label="Risk Simulation" />
            </div>
            <h2 className="text-2xl font-semibold tracking-tight text-slate-900">
              Risk &amp; Safety Check
            </h2>
            <p className="max-w-2xl text-sm text-slate-600">
              Before changing prices, check your worst-case PKR revenue floor,
              best-case upside, and the risk of missing your sales target.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            {runs.length > 0 && (
              <select
                value={selectedId}
                onChange={(e) => setSelectedId(e.target.value)}
                aria-label="Select saved scenario"
                className="min-w-[240px] rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs text-slate-900 focus:border-brand-teal focus:outline-none focus:ring-2 focus:ring-brand-teal/15"
              >
                {runs.map((run) => (
                  <option key={run.id} value={run.id}>
                    {run.name} ({run.horizon_days}d ·{" "}
                    {run.n_simulations.toLocaleString()} futures)
                  </option>
                ))}
              </select>
            )}
            <button
              type="button"
              onClick={loadRuns}
              disabled={loadingList}
              className="inline-flex items-center gap-2 rounded-lg border border-slate-200 bg-white px-3.5 py-2 text-xs font-medium text-slate-700 transition-colors hover:border-brand-teal hover:bg-slate-50 hover:text-slate-900 disabled:opacity-50"
            >
              <RefreshCw
                className={`h-3.5 w-3.5 text-brand-teal ${loadingList ? "animate-spin" : ""}`}
              />
              <span>Refresh</span>
            </button>
            <Link
              to="/simulator"
              className="inline-flex items-center gap-2 rounded-lg bg-brand-teal px-4 py-2 text-xs font-semibold text-white transition-colors hover:bg-brand-teal-hover"
            >
              <span>Test New Scenario</span>
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>
        </div>
      </GlassCard>

      {error && (
        <div className="flex items-start gap-3 rounded-lg border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
          <p>{error}</p>
        </div>
      )}

      {/* Empty State */}
      {!loadingList && runs.length === 0 && (
        <GlassCard className="p-10 text-center">
          <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-xl border border-emerald-200 bg-brand-mint">
            <ShieldAlert className="h-6 w-6 text-brand-teal" />
          </div>
          <h3 className="mt-4 text-base font-semibold text-slate-900">
            No Scenarios Tested Yet
          </h3>
          <p className="mx-auto mt-1.5 max-w-md text-xs leading-relaxed text-slate-500">
            Test a price or discount idea in the Price &amp; Promo Simulator
            first. Every tested scenario appears here so you can check its
            safety and downside risk.
          </p>
          <Link
            to="/simulator"
            className="mt-5 inline-flex items-center gap-2 rounded-lg bg-brand-teal px-4 py-2 text-xs font-semibold text-white transition-colors hover:bg-brand-teal-hover"
          >
            <span>Open Price &amp; Promo Simulator</span>
            <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </GlassCard>
      )}

      {/* Loading Detail */}
      {loadingDetail && (
        <GlassCard className="p-8 text-center text-xs text-slate-500">
          Loading risk metrics...
        </GlassCard>
      )}

      {/* Active Risk Analysis Content */}
      {!loadingDetail && detail && (
        <>
          {/* Downside Risk KPI Strip */}
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <GlassCard className="p-5">
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium uppercase tracking-wider text-slate-500">
                  Worst-Case Floor (95%)
                  <InfoTip text="In 95 out of 100 simulated futures, your total PKR revenue stays above this safety floor." />
                </span>
                <ShieldAlert className="h-4 w-4 text-rose-600" />
              </div>
              <p className="mt-3 font-mono text-xl font-semibold text-slate-900">
                {formatPKR(detail.var_95_revenue)}
              </p>
              <p className="mt-1 text-xs text-slate-500">
                95% chance revenue stays above this
              </p>
            </GlassCard>

            <GlassCard className="p-5">
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium uppercase tracking-wider text-slate-500">
                  Conservative Revenue
                  <InfoTip text="A cautious low-end estimate (10th percentile) if sales are slower than usual." />
                </span>
                <TrendingDown className="h-4 w-4 text-amber-600" />
              </div>
              <p className="mt-3 font-mono text-xl font-semibold text-slate-900">
                {formatPKR(detail.p10_revenue)}
              </p>
              <p className="mt-1 text-xs text-slate-500">
                {p10VsBaseline !== null
                  ? `${formatPct(p10VsBaseline, { signed: true })} vs. current plan`
                  : "Low-end estimate"}
              </p>
            </GlassCard>

            <GlassCard accent="emerald" className="p-5">
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium uppercase tracking-wider text-slate-500">
                  Best-Case Revenue
                  <InfoTip text="An optimistic high-end estimate (90th percentile) if customer demand is strong." />
                </span>
                <TrendingUp className="h-4 w-4 text-emerald-600" />
              </div>
              <p className="mt-3 font-mono text-xl font-semibold text-brand-teal">
                {formatPKR(detail.p90_revenue)}
              </p>
              <p className="mt-1 text-xs text-slate-500">
                Expected: {formatPKR(detail.p50_revenue)}
              </p>
            </GlassCard>

            <GlassCard
              accent={
                hasTarget && detail.prob_shortfall !== null
                  ? detail.prob_shortfall > 35
                    ? "purple"
                    : "teal"
                  : "default"
              }
              className="p-5"
            >
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium uppercase tracking-wider text-slate-500">
                  Target Miss Risk
                  <InfoTip text="Chance that total revenue falls below the Sales Goal you entered in the Simulator." />
                </span>
                <BarChart3 className="h-4 w-4 text-brand-teal" />
              </div>
              <p className="mt-3 font-mono text-xl font-semibold text-slate-900">
                {hasTarget && detail.prob_shortfall !== null
                  ? formatPct(detail.prob_shortfall)
                  : "No Goal Set"}
              </p>
              <p className="mt-1 text-xs text-slate-500">
                {hasTarget
                  ? `Chance revenue is under ${formatPKR(detail.revenue_target)}`
                  : "Set a Sales Goal in Simulator to score"}
              </p>
            </GlassCard>
          </div>

          {/* Revenue Distribution Histogram */}
          <RevenueDistributionChart
            histogram={result.revenue_histogram || []}
            nSimulations={detail.n_simulations}
          />

          {/* Bottom Grid: Profit & Beat-Baseline Summary + Transparent Assumptions */}
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-5">
            <GlassCard className="p-6 lg:col-span-2">
              <div className="flex items-center justify-between border-b border-slate-200 pb-3.5">
                <h3 className="text-sm font-semibold text-slate-900">
                  Odds &amp; Profit Summary
                </h3>
                <CheckCircle2 className="h-4 w-4 text-brand-teal" />
              </div>

              <dl className="mt-4 space-y-3 text-xs">
                <div className="flex items-center justify-between rounded-lg border border-slate-200 bg-slate-50 px-3.5 py-2.5">
                  <dt className="text-slate-600">Chance to Beat Current Plan</dt>
                  <dd className="font-mono font-semibold text-brand-teal">
                    {detail.prob_beat_baseline !== null
                      ? formatPct(detail.prob_beat_baseline)
                      : "N/A"}
                  </dd>
                </div>

                <div className="flex items-center justify-between rounded-lg border border-slate-200 bg-slate-50 px-3.5 py-2.5">
                  <dt className="text-slate-600">Current Plan Revenue</dt>
                  <dd className="font-mono font-medium text-slate-900">
                    {formatPKR(detail.baseline_total_revenue)}
                  </dd>
                </div>

                <div className="flex items-center justify-between rounded-lg border border-slate-200 bg-slate-50 px-3.5 py-2.5">
                  <dt className="text-slate-600">
                    Units Range ({detail.horizon_days}d)
                  </dt>
                  <dd className="font-mono font-medium text-slate-900">
                    {Math.round(detail.p10_units).toLocaleString()} –{" "}
                    {Math.round(detail.p50_units).toLocaleString()} –{" "}
                    {Math.round(detail.p90_units).toLocaleString()}
                  </dd>
                </div>

                <div className="rounded-lg border border-slate-200 bg-slate-50 p-3.5">
                  <div className="flex items-center justify-between">
                    <dt className="text-slate-600">
                      Profit Range (Low / Expected / High)
                    </dt>
                    <span className="font-mono text-[11px] text-slate-500">
                      {hasCost
                        ? `Cost: ${formatPKR(detail.unit_cost)}/unit`
                        : "Cost Not Entered"}
                    </span>
                  </div>
                  <dd className="mt-2 font-mono text-xs text-slate-900">
                    {hasCost ? (
                      <>
                        {formatPKR(detail.p10_profit)} ·{" "}
                        <span className="font-semibold text-brand-teal">
                          {formatPKR(detail.p50_profit)}
                        </span>{" "}
                        · {formatPKR(detail.p90_profit)}
                      </>
                    ) : (
                      <span className="text-slate-500">
                        Not Provided — enter Cost Per Item in Simulator to see
                        profit ranges
                      </span>
                    )}
                  </dd>
                </div>
              </dl>
            </GlassCard>

            {/* Transparent Assumptions Card */}
            <GlassCard className="p-6 lg:col-span-3">
              <div className="flex items-center justify-between border-b border-slate-200 pb-3.5">
                <div>
                  <h3 className="text-sm font-semibold text-slate-900">
                    How This Check Was Calculated
                  </h3>
                  <p className="text-xs text-slate-500">
                    Summary of the prices, discounts, and past sales data used
                  </p>
                </div>
                <Info className="h-4 w-4 text-brand-teal" />
              </div>

              <dl className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-2">
                <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                  <dt className="text-[11px] text-slate-500">Risk Method</dt>
                  <dd className="mt-1 font-mono text-xs font-semibold text-brand-teal">
                    {formatCalibrationMethod(result.calibration_method)}
                  </dd>
                </div>

                <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                  <dt className="text-[11px] text-slate-500">
                    Simulated Futures
                  </dt>
                  <dd className="mt-1 font-mono text-xs font-medium text-slate-900">
                    {detail.n_simulations.toLocaleString()} futures ·{" "}
                    {result.empirical_residual_count ?? 0} test days used
                  </dd>
                </div>

                <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                  <dt className="text-[11px] text-slate-500">
                    Typical Daily Swing
                  </dt>
                  <dd className="mt-1 font-mono text-xs font-medium text-slate-900">
                    {result.residual_std !== undefined &&
                    result.residual_std !== null
                      ? `±${Number(result.residual_std).toFixed(1)} units/day`
                      : "N/A"}
                  </dd>
                </div>

                <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                  <dt className="text-[11px] text-slate-500">
                    Tested Price &amp; Demand Shift
                  </dt>
                  <dd className="mt-1 font-mono text-xs font-medium text-slate-900">
                    Price {formatSignedPct(detail.price_change_pct)} · Shift{" "}
                    {formatSignedPct(detail.demand_shock_pct)}
                  </dd>
                </div>

                <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 sm:col-span-2">
                  <dt className="text-[11px] text-slate-500">
                    Final Selling Price (Current → New Scenario)
                  </dt>
                  <dd className="mt-1 font-mono text-xs text-slate-700">
                    {formatPKR(result.baseline_effective_price)} →{" "}
                    <span className="font-semibold text-brand-teal">
                      {formatPKR(result.scenario_effective_price)}
                    </span>{" "}
                    <span className="text-slate-500">
                      (List {formatPKR(result.baseline_unit_price)} · Discount{" "}
                      {detail.target_discount_pct !== null &&
                      detail.target_discount_pct !== undefined
                        ? formatPct(detail.target_discount_pct)
                        : formatPct(result.baseline_discount_pct)}
                      )
                    </span>
                  </dd>
                </div>
              </dl>

              {warnings.length > 0 && (
                <div className="mt-4 rounded-lg border border-amber-200 bg-amber-50 p-3.5 text-xs text-amber-800">
                  <div className="flex items-center gap-2 font-semibold text-amber-800">
                    <AlertTriangle className="h-3.5 w-3.5 shrink-0 text-amber-600" />
                    <span>Important Notes</span>
                  </div>
                  <ul className="mt-2 list-disc space-y-1 pl-4">
                    {warnings.map((w, idx) => (
                      <li key={idx}>{w}</li>
                    ))}
                  </ul>
                </div>
              )}
            </GlassCard>
          </div>
        </>
      )}
    </div>
  );
}
