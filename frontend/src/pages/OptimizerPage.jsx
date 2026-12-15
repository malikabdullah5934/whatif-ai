import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  Cpu,
  Info,
  Play,
  Sparkles,
  Trash2,
  TrendingUp,
} from "lucide-react";
import GlassCard from "../components/ui/GlassCard";
import StatusBadge from "../components/ui/StatusBadge";
import InfoTip from "../components/ui/InfoTip";
import SensitivityFrontierChart from "../components/optimizer/SensitivityFrontierChart";
import TreeShapChart from "../components/optimizer/TreeShapChart";
import { listForecastRuns } from "../services/forecastService";
import {
  deleteOptimization,
  getOptimization,
  listOptimizations,
  runOptimization,
} from "../services/optimizerService";
import { formatPKR, formatSignedPct } from "../utils/formatters";

export default function OptimizerPage() {
  const [modelRuns, setModelRuns] = useState([]);
  const [savedRuns, setSavedRuns] = useState([]);
  const [activeOpt, setActiveOpt] = useState(null);
  const [loadingInit, setLoadingInit] = useState(true);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState(null);

  // Form state
  const [modelRunId, setModelRunId] = useState("");
  const [name, setName] = useState("");
  const [objective, setObjective] = useState("maximize_revenue");
  const [horizonDays, setHorizonDays] = useState(14);
  const [minPricePct, setMinPricePct] = useState(-20);
  const [maxPricePct, setMaxPricePct] = useState(25);
  const [minDiscountPct, setMinDiscountPct] = useState(0);
  const [maxDiscountPct, setMaxDiscountPct] = useState(25);
  const [unitCost, setUnitCost] = useState("");
  const [minMarginPct, setMinMarginPct] = useState("");
  const [minVolumeRatio, setMinVolumeRatio] = useState(0.8);

  const loadWorkspace = useCallback(async () => {
    setLoadingInit(true);
    setError(null);
    try {
      const [modelsRes, optsRes] = await Promise.all([
        listForecastRuns({ limit: 30, offset: 0 }),
        listOptimizations({ limit: 20, offset: 0 }),
      ]);
      const models = modelsRes.items || [];
      const opts = optsRes.items || [];
      setModelRuns(models);
      setSavedRuns(opts);

      if (models.length > 0) {
        setModelRunId((prev) =>
          prev && models.some((m) => m.id === prev) ? prev : models[0].id
        );
      }
      if (opts.length > 0 && !activeOpt) {
        const detail = await getOptimization(opts[0].id);
        setActiveOpt(detail);
      }
    } catch (err) {
      setError(
        err?.response?.data?.detail ||
          err.message ||
          "Failed to load saved forecasts and recommendations."
      );
    } finally {
      setLoadingInit(false);
    }
  }, [activeOpt]);

  useEffect(() => {
    loadWorkspace();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function handleRunOptimization(e) {
    e.preventDefault();
    if (!modelRunId) return;

    if (objective === "maximize_profit" && unitCost.trim() === "") {
      setError(
        "Please enter your Cost Per Item (PKR) when optimizing for Highest Profit."
      );
      return;
    }

    setRunning(true);
    setError(null);
    try {
      const payload = {
        model_run_id: modelRunId,
        name: name.trim() || null,
        objective,
        horizon_days: Number(horizonDays),
        min_price_change_pct: Number(minPricePct),
        max_price_change_pct: Number(maxPricePct),
        min_discount_pct: Number(minDiscountPct),
        max_discount_pct: Number(maxDiscountPct),
        unit_cost: unitCost.trim() !== "" ? Number(unitCost) : null,
        min_margin_pct: minMarginPct.trim() !== "" ? Number(minMarginPct) : null,
        min_volume_ratio: Number(minVolumeRatio),
      };

      const created = await runOptimization(payload);
      setActiveOpt(created);
      const updatedList = await listOptimizations({ limit: 20, offset: 0 });
      setSavedRuns(updatedList.items || []);
    } catch (err) {
      setError(
        err?.response?.data?.detail ||
          err.message ||
          "Could not complete price search."
      );
    } finally {
      setRunning(false);
    }
  }

  async function handleSelectSaved(optId) {
    setError(null);
    try {
      const detail = await getOptimization(optId);
      setActiveOpt(detail);
    } catch (err) {
      setError(
        err?.response?.data?.detail ||
          err.message ||
          "Failed to load saved recommendation."
      );
    }
  }

  async function handleDeleteSaved(optId) {
    setError(null);
    try {
      await deleteOptimization(optId);
      const remaining = savedRuns.filter((r) => r.id !== optId);
      setSavedRuns(remaining);
      if (activeOpt?.id === optId) {
        if (remaining.length > 0) {
          const next = await getOptimization(remaining[0].id);
          setActiveOpt(next);
        } else {
          setActiveOpt(null);
        }
      }
    } catch (err) {
      setError(
        err?.response?.data?.detail ||
          err.message ||
          "Failed to delete recommendation."
      );
    }
  }

  const res = activeOpt?.result || {};
  const warnings = Array.isArray(res.warnings) ? res.warnings : [];
  const hasProfit =
    activeOpt?.unit_cost !== null && activeOpt?.unit_cost !== undefined;

  const volumeRetentionPct =
    activeOpt?.optimal_units !== null &&
    activeOpt?.optimal_units !== undefined &&
    activeOpt?.baseline_units > 0
      ? (activeOpt.optimal_units / activeOpt.baseline_units) * 100.0
      : null;

  return (
    <div className="space-y-6">
      {/* Header Banner */}
      <GlassCard accent="teal" className="p-6">
        <div className="flex flex-col justify-between gap-4 md:flex-row md:items-center">
          <div className="space-y-1.5">
            <div className="flex flex-wrap items-center gap-2.5">
              <span className="font-mono text-xs font-semibold uppercase tracking-widest text-brand-teal">
                Step 4 · Automated Pricing
              </span>
              <StatusBadge variant="online" label="Best Price Recommendation" />
            </div>
            <h2 className="text-2xl font-semibold tracking-tight text-slate-900">
              Best Price Finder
            </h2>
            <p className="max-w-2xl text-sm text-slate-600">
              Tell the AI your business rules (like minimum profit margin and
              minimum sales volume), and it will automatically find the best
              price and discount in PKR.
            </p>
          </div>
          <Link
            to="/simulator"
            className="inline-flex shrink-0 items-center gap-2 rounded-lg border border-slate-200 bg-white px-4 py-2 text-xs font-medium text-slate-700 transition-colors hover:border-brand-teal hover:bg-slate-50 hover:text-slate-900"
          >
            <span>Test Manually in Simulator</span>
            <ArrowRight className="h-3.5 w-3.5 text-brand-teal" />
          </Link>
        </div>
      </GlassCard>

      {error && (
        <div className="flex items-start gap-3 rounded-lg border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
          <p>{error}</p>
        </div>
      )}

      {/* No Trained Models Guard */}
      {!loadingInit && modelRuns.length === 0 ? (
        <GlassCard className="p-10 text-center">
          <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-xl border border-emerald-200 bg-brand-mint">
            <Cpu className="h-6 w-6 text-brand-teal" />
          </div>
          <h3 className="mt-4 text-base font-semibold text-slate-900">
            Build a Sales Forecast First
          </h3>
          <p className="mx-auto mt-1.5 max-w-md text-xs leading-relaxed text-slate-500">
            Best Price Finder uses your Sales Forecast to see how customers
            react to price changes. Upload a file and build a forecast first.
          </p>
          <Link
            to="/forecast"
            className="mt-5 inline-flex items-center gap-2 rounded-lg bg-brand-teal px-4 py-2 text-xs font-semibold text-white transition-colors hover:bg-brand-teal-hover"
          >
            <span>Step 2: Build Sales Forecast</span>
            <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </GlassCard>
      ) : (
        <div className="grid grid-cols-1 gap-6 xl:grid-cols-12">
          {/* Left Column: Controls */}
          <GlassCard accent="teal" className="p-6 xl:col-span-4">
            <div className="flex items-center gap-2 border-b border-slate-200 pb-3.5">
              <Sparkles className="h-4 w-4 text-brand-teal" />
              <h3 className="text-sm font-semibold text-slate-900">
                Your Goal &amp; Safety Rules
              </h3>
            </div>

            <form onSubmit={handleRunOptimization} className="mt-4 space-y-4">
              <div>
                <label className="block text-xs font-medium text-slate-700">
                  Base Sales Forecast
                </label>
                <select
                  value={modelRunId}
                  onChange={(e) => setModelRunId(e.target.value)}
                  className="mt-1.5 w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs text-slate-900 focus:border-brand-teal focus:outline-none focus:ring-2 focus:ring-brand-teal/15"
                >
                  {modelRuns.map((run) => (
                    <option key={run.id} value={run.id}>
                      {run.product_filter
                        ? `Product: ${run.product_filter}`
                        : "All Products"}{" "}
                      · ±{run.mae.toFixed(1)} error ({run.horizon_days}d)
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-700">
                  What Do You Want to Maximize?
                </label>
                <div className="mt-1.5 grid grid-cols-2 gap-2">
                  <button
                    type="button"
                    onClick={() => setObjective("maximize_revenue")}
                    className={`rounded-lg border px-3 py-2 text-xs font-medium transition-colors ${
                      objective === "maximize_revenue"
                        ? "border-emerald-300 bg-brand-mint text-brand-teal"
                        : "border-slate-200 bg-white text-slate-600 hover:bg-slate-50 hover:text-slate-900"
                    }`}
                  >
                    Highest Revenue
                  </button>
                  <button
                    type="button"
                    onClick={() => setObjective("maximize_profit")}
                    className={`rounded-lg border px-3 py-2 text-xs font-medium transition-colors ${
                      objective === "maximize_profit"
                        ? "border-emerald-300 bg-brand-mint text-brand-teal"
                        : "border-slate-200 bg-white text-slate-600 hover:bg-slate-50 hover:text-slate-900"
                    }`}
                  >
                    Highest Profit
                  </button>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-slate-700">
                    Plan Name
                  </label>
                  <input
                    type="text"
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    placeholder="Auto-named"
                    className="mt-1.5 w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs text-slate-900 placeholder-slate-400 focus:border-brand-teal focus:outline-none focus:ring-2 focus:ring-brand-teal/15"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700">
                    Days Ahead
                  </label>
                  <input
                    type="number"
                    min={7}
                    max={90}
                    value={horizonDays}
                    onChange={(e) => setHorizonDays(e.target.value)}
                    className="mt-1.5 w-full rounded-lg border border-slate-200 bg-white px-3 py-2 font-mono text-xs text-slate-900 focus:border-brand-teal focus:outline-none focus:ring-2 focus:ring-brand-teal/15"
                  />
                </div>
              </div>

              {/* Search Bounds */}
              <div className="space-y-3 rounded-lg border border-slate-200 bg-slate-50/80 p-3.5">
                <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                  Allowed Price &amp; Discount Range
                </p>
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-[11px] text-slate-600">
                      Lowest Price Δ (%)
                    </label>
                    <input
                      type="number"
                      min={-50}
                      max={100}
                      step={1}
                      value={minPricePct}
                      onChange={(e) => setMinPricePct(e.target.value)}
                      className="mt-1 w-full rounded-md border border-slate-200 bg-white px-2.5 py-1.5 font-mono text-xs text-slate-900 focus:border-brand-teal focus:outline-none"
                    />
                  </div>
                  <div>
                    <label className="block text-[11px] text-slate-600">
                      Highest Price Δ (%)
                    </label>
                    <input
                      type="number"
                      min={-50}
                      max={100}
                      step={1}
                      value={maxPricePct}
                      onChange={(e) => setMaxPricePct(e.target.value)}
                      className="mt-1 w-full rounded-md border border-slate-200 bg-white px-2.5 py-1.5 font-mono text-xs text-slate-900 focus:border-brand-teal focus:outline-none"
                    />
                  </div>
                  <div>
                    <label className="block text-[11px] text-slate-600">
                      Min Discount (%)
                    </label>
                    <input
                      type="number"
                      min={0}
                      max={80}
                      step={1}
                      value={minDiscountPct}
                      onChange={(e) => setMinDiscountPct(e.target.value)}
                      className="mt-1 w-full rounded-md border border-slate-200 bg-white px-2.5 py-1.5 font-mono text-xs text-slate-900 focus:border-brand-teal focus:outline-none"
                    />
                  </div>
                  <div>
                    <label className="block text-[11px] text-slate-600">
                      Max Discount (%)
                    </label>
                    <input
                      type="number"
                      min={0}
                      max={80}
                      step={1}
                      value={maxDiscountPct}
                      onChange={(e) => setMaxDiscountPct(e.target.value)}
                      className="mt-1 w-full rounded-md border border-slate-200 bg-white px-2.5 py-1.5 font-mono text-xs text-slate-900 focus:border-brand-teal focus:outline-none"
                    />
                  </div>
                </div>
              </div>

              {/* Business Guardrails */}
              <div className="space-y-3 rounded-lg border border-slate-200 bg-slate-50/80 p-3.5">
                <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                  Safety Rules (Guardrails)
                </p>
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-[11px] text-slate-600">
                      Cost Per Item (PKR){" "}
                      {objective === "maximize_profit" ? (
                        <span className="font-semibold text-brand-emerald">*Required</span>
                      ) : (
                        "(Optional)"
                      )}
                    </label>
                    <input
                      type="number"
                      min={0}
                      step="1"
                      value={unitCost}
                      onChange={(e) => setUnitCost(e.target.value)}
                      placeholder="e.g. 1500"
                      className="mt-1 w-full rounded-md border border-slate-200 bg-white px-2.5 py-1.5 font-mono text-xs text-slate-900 placeholder-slate-400 focus:border-brand-teal focus:outline-none"
                    />
                  </div>
                  <div>
                    <label className="block text-[11px] text-slate-600">
                      Min Profit Margin (%)
                    </label>
                    <input
                      type="number"
                      min={0}
                      max={95}
                      step={1}
                      value={minMarginPct}
                      onChange={(e) => setMinMarginPct(e.target.value)}
                      placeholder="Optional"
                      className="mt-1 w-full rounded-md border border-slate-200 bg-white px-2.5 py-1.5 font-mono text-xs text-slate-900 placeholder-slate-400 focus:border-brand-teal focus:outline-none"
                    />
                  </div>
                </div>
                <div>
                  <div className="flex items-center justify-between text-[11px]">
                    <span className="text-slate-600">
                      Minimum Sales Volume to Keep
                      <InfoTip text="Prevents raising prices so high that unit sales drop below this percentage of your current sales." />
                    </span>
                    <span className="font-mono font-semibold text-brand-teal">
                      {Math.round(Number(minVolumeRatio) * 100)}%
                    </span>
                  </div>
                  <input
                    type="range"
                    min={0}
                    max={1.2}
                    step={0.05}
                    value={minVolumeRatio}
                    onChange={(e) => setMinVolumeRatio(Number(e.target.value))}
                    className="mt-1.5 w-full accent-teal-700"
                  />
                </div>
              </div>

              <button
                type="submit"
                disabled={running || !modelRunId}
                className="inline-flex w-full items-center justify-center gap-2 rounded-lg bg-brand-teal px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition-colors hover:bg-brand-teal-hover disabled:opacity-50"
              >
                <Play className="h-4 w-4" />
                <span>
                  {running ? "Searching Best Price..." : "Find Best Price"}
                </span>
              </button>
            </form>
          </GlassCard>

          {/* Right Column */}
          <div className="space-y-6 xl:col-span-8">
            {!activeOpt ? (
              <GlassCard className="p-10 text-center">
                <TrendingUp className="mx-auto h-8 w-8 text-brand-teal" />
                <h3 className="mt-3 text-sm font-semibold text-slate-900">
                  Set Your Rules &amp; Click &ldquo;Find Best Price&rdquo;
                </h3>
                <p className="mx-auto mt-1 max-w-md text-xs text-slate-500">
                  Choose whether you want Highest Revenue or Highest Profit, set
                  your allowed price range, and the AI will recommend the best
                  price and explain why.
                </p>
              </GlassCard>
            ) : (
              <>
                {/* Infeasible Banner */}
                {!activeOpt.constraints_satisfied ? (
                  <GlassCard className="border-rose-200 bg-rose-50 p-6">
                    <div className="flex items-start gap-3">
                      <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-rose-600" />
                      <div>
                        <h3 className="text-sm font-semibold text-rose-800">
                          No Price Fits All Your Safety Rules
                        </h3>
                        <ul className="mt-2 list-disc space-y-1 pl-4 text-xs text-rose-700">
                          {warnings.map((w, i) => (
                            <li key={i}>{w}</li>
                          ))}
                        </ul>
                      </div>
                    </div>
                  </GlassCard>
                ) : (
                  /* Recommended Policy KPI Strip */
                  <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
                    <GlassCard accent="teal" className="p-4">
                      <span className="text-[11px] font-medium uppercase tracking-wider text-slate-500">
                        Recommended Price
                      </span>
                      <p className="mt-2 font-mono text-lg font-semibold text-slate-900">
                        {formatSignedPct(activeOpt.optimal_price_change_pct, 1)}{" "}
                        <span className="text-xs font-normal text-slate-500">
                          price
                        </span>
                      </p>
                      <p className="mt-1 font-mono text-xs font-semibold text-brand-teal">
                        Disc {Number(activeOpt.optimal_discount_pct).toFixed(1)}% ·
                        Final {formatPKR(activeOpt.optimal_effective_price)}
                      </p>
                    </GlassCard>

                    <GlassCard accent="emerald" className="p-4">
                      <span className="text-[11px] font-medium uppercase tracking-wider text-slate-500">
                        Expected Revenue
                      </span>
                      <p className="mt-2 font-mono text-lg font-semibold text-slate-900">
                        {formatPKR(activeOpt.optimal_revenue)}
                      </p>
                      <p className="mt-1 font-mono text-xs font-semibold text-emerald-600">
                        {formatSignedPct(activeOpt.revenue_lift_pct, 1)} vs.
                        current
                      </p>
                    </GlassCard>

                    <GlassCard className="p-4">
                      <span className="text-[11px] font-medium uppercase tracking-wider text-slate-500">
                        Expected Profit
                      </span>
                      <p className="mt-2 font-mono text-lg font-semibold text-slate-900">
                        {hasProfit
                          ? formatPKR(activeOpt.optimal_profit)
                          : "Cost Not Entered"}
                      </p>
                      <p className="mt-1 font-mono text-xs text-slate-500">
                        {hasProfit
                          ? `${formatSignedPct(activeOpt.profit_lift_pct, 1)} vs. current`
                          : "Enter Cost Per Item for profit"}
                      </p>
                    </GlassCard>

                    <GlassCard accent="emerald" className="p-4">
                      <div className="flex items-center justify-between">
                        <span className="text-[11px] font-medium uppercase tracking-wider text-slate-500">
                          Safety Rules
                        </span>
                        <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                      </div>
                      <p className="mt-2 font-mono text-lg font-semibold text-emerald-600">
                        All Met
                      </p>
                      <p className="mt-1 font-mono text-xs text-slate-500">
                        Sales{" "}
                        {volumeRetentionPct !== null
                          ? `${volumeRetentionPct.toFixed(0)}%`
                          : "N/A"}
                        {res.optimal_margin_pct !== null &&
                        res.optimal_margin_pct !== undefined
                          ? ` · Margin ${Number(res.optimal_margin_pct).toFixed(1)}%`
                          : ""}
                      </p>
                    </GlassCard>
                  </div>
                )}

                <SensitivityFrontierChart
                  frontier={res.sensitivity_frontier || []}
                  optimalPriceChangePct={activeOpt.optimal_price_change_pct}
                  frontierDiscountPct={res.frontier_discount_pct || 0}
                  hasProfit={hasProfit}
                />

                <TreeShapChart
                  optimalExplanation={res.optimal_explanation || null}
                  baselineExplanation={res.baseline_explanation || null}
                />

                {/* Transparent Summary */}
                <GlassCard className="p-5">
                  <div className="flex items-center justify-between border-b border-slate-200 pb-3">
                    <span className="text-xs font-semibold text-slate-900">
                      Price Search Summary
                    </span>
                    <Info className="h-4 w-4 text-brand-teal" />
                  </div>
                  <div className="mt-3 grid grid-cols-2 gap-3 font-mono text-xs sm:grid-cols-4">
                    <div>
                      <span className="block text-[10px] text-slate-500">
                        COMBINATIONS TESTED
                      </span>
                      <span className="font-semibold text-brand-teal">
                        {res.candidates_evaluated ?? 0} price plans
                      </span>
                    </div>
                    <div>
                      <span className="block text-[10px] text-slate-500">
                        REFINEMENT STEPS
                      </span>
                      <span className="font-medium text-slate-900">
                        {res.scipy_iterations ?? 0}
                      </span>
                    </div>
                    <div>
                      <span className="block text-[10px] text-slate-500">
                        CURRENT FINAL PRICE
                      </span>
                      <span className="font-medium text-slate-900">
                        {formatPKR(res.baseline_effective_price)}
                      </span>
                    </div>
                    <div>
                      <span className="block text-[10px] text-slate-500">
                        RECOMMENDED PRICE
                      </span>
                      <span className="font-semibold text-emerald-600">
                        {activeOpt.constraints_satisfied
                          ? formatPKR(activeOpt.optimal_effective_price)
                          : "None Safe"}
                      </span>
                    </div>
                  </div>
                  {activeOpt.constraints_satisfied && warnings.length > 0 && (
                    <div className="mt-4 rounded-lg border border-amber-200 bg-amber-50 p-3 text-xs text-amber-800">
                      <ul className="list-disc space-y-1 pl-4">
                        {warnings.map((w, idx) => (
                          <li key={idx}>{w}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </GlassCard>
              </>
            )}
          </div>
        </div>
      )}

      {/* Saved Optimization History Table */}
      {savedRuns.length > 0 && (
        <GlassCard className="p-6">
          <h3 className="text-sm font-semibold text-slate-900">
            Saved Best Price Plans
          </h3>
          <div className="mt-4 overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 text-[11px] uppercase tracking-wider text-slate-500">
                  <th className="pb-2.5 pr-4">Plan Name</th>
                  <th className="pb-2.5 pr-4">Goal</th>
                  <th className="pb-2.5 pr-4">Recommended Price</th>
                  <th className="pb-2.5 pr-4">Revenue Change</th>
                  <th className="pb-2.5 pr-4">Safety Rules</th>
                  <th className="pb-2.5 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {savedRuns.map((run) => (
                  <tr
                    key={run.id}
                    className={`transition-colors hover:bg-slate-50/80 ${
                      activeOpt?.id === run.id ? "bg-brand-mint/50" : ""
                    }`}
                  >
                    <td className="py-2.5 pr-4 font-medium text-slate-900">
                      {run.name}
                    </td>
                    <td className="py-2.5 pr-4 text-slate-600">
                      {run.objective === "maximize_profit"
                        ? "Highest Profit"
                        : "Highest Revenue"}
                    </td>
                    <td className="py-2.5 pr-4 font-mono font-semibold text-brand-teal">
                      {run.constraints_satisfied
                        ? `Price ${formatSignedPct(run.optimal_price_change_pct, 1)} · Disc ${Number(
                            run.optimal_discount_pct
                          ).toFixed(1)}%`
                        : "No Safe Plan"}
                    </td>
                    <td className="py-2.5 pr-4 font-mono font-semibold text-emerald-600">
                      {run.constraints_satisfied
                        ? formatSignedPct(run.revenue_lift_pct, 1)
                        : "—"}
                    </td>
                    <td className="py-2.5 pr-4">
                      <StatusBadge
                        variant={run.constraints_satisfied ? "online" : "offline"}
                        label={
                          run.constraints_satisfied ? "Safe" : "Breaks Rules"
                        }
                      />
                    </td>
                    <td className="py-2.5 text-right">
                      <div className="inline-flex items-center gap-2">
                        <button
                          type="button"
                          onClick={() => handleSelectSaved(run.id)}
                          className="rounded border border-slate-200 bg-white px-2.5 py-1 text-[11px] font-medium text-slate-700 hover:border-brand-teal hover:text-brand-teal"
                        >
                          View
                        </button>
                        <button
                          type="button"
                          onClick={() => handleDeleteSaved(run.id)}
                          aria-label={`Delete ${run.name}`}
                          className="rounded border border-slate-200 bg-white p-1 text-slate-400 hover:border-rose-200 hover:bg-rose-50 hover:text-rose-600"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </GlassCard>
      )}
    </div>
  );
}
