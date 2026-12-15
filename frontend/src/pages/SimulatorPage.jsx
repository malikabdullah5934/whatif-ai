import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertCircle,
  AlertTriangle,
  ArrowRight,
  Play,
  RefreshCw,
  SlidersHorizontal,
  Sparkles,
  Trash2,
} from "lucide-react";
import GlassCard from "../components/ui/GlassCard";
import StatusBadge from "../components/ui/StatusBadge";
import InfoTip from "../components/ui/InfoTip";
import MonteCarloFanChart from "../components/simulation/MonteCarloFanChart";
import { listForecastRuns } from "../services/forecastService";
import {
  deleteSimulation,
  getSimulation,
  listSimulations,
  runSimulation,
} from "../services/simulationService";
import { formatPKR, formatSignedPct } from "../utils/formatters";

const SIM_COUNT_OPTIONS = [
  { value: 500, label: "500 futures (Fast)" },
  { value: 1000, label: "1,000 futures (Recommended)" },
  { value: 2500, label: "2,500 futures (High Detail)" },
  { value: 5000, label: "5,000 futures (Maximum)" },
];

const QUICK_PRESETS = [
  {
    label: "+10% Price Test",
    name: "+10% Price Increase Test",
    price: 10,
    discount: 0,
    shock: 0,
  },
  {
    label: "15% Flash Sale",
    name: "15% Flash Sale Promo",
    price: 0,
    discount: 15,
    shock: 0,
  },
  {
    label: "Slow Season (-15% Demand)",
    name: "Slow Season Stress Test",
    price: 0,
    discount: 5,
    shock: -15,
  },
];

export default function SimulatorPage() {
  const [modelRuns, setModelRuns] = useState([]);
  const [selectedModelId, setSelectedModelId] = useState("");
  const [simulations, setSimulations] = useState([]);
  const [activeSim, setActiveSim] = useState(null);

  // Decision levers
  const [scenarioName, setScenarioName] = useState("");
  const [priceChangePct, setPriceChangePct] = useState(0);
  const [targetDiscountPct, setTargetDiscountPct] = useState(10);
  const [demandShockPct, setDemandShockPct] = useState(0);
  const [unitCost, setUnitCost] = useState("");
  const [revenueTarget, setRevenueTarget] = useState("");
  const [nSimulations, setNSimulations] = useState(1000);

  const [loadingInit, setLoadingInit] = useState(true);
  const [running, setRunning] = useState(false);
  const [deletingId, setDeletingId] = useState(null);
  const [errorMsg, setErrorMsg] = useState(null);

  const loadSimulationsForModel = useCallback(
    async (modelRunId, preferredSimId = null) => {
      if (!modelRunId) {
        setSimulations([]);
        setActiveSim(null);
        return;
      }
      try {
        const res = await listSimulations({ modelRunId, limit: 20 });
        const items = res.items || [];
        setSimulations(items);
        const nextId = preferredSimId || items[0]?.id || null;
        if (nextId) {
          const detail = await getSimulation(nextId);
          setActiveSim(detail);
        } else {
          setActiveSim(null);
        }
      } catch (err) {
        setErrorMsg(err.message);
      }
    },
    []
  );

  useEffect(() => {
    let cancelled = false;
    setLoadingInit(true);
    listForecastRuns({ limit: 50 })
      .then(async (res) => {
        if (cancelled) return;
        const runs = res.items || [];
        setModelRuns(runs);
        if (runs.length > 0) {
          const firstId = runs[0].id;
          setSelectedModelId(firstId);
          await loadSimulationsForModel(firstId);
        }
      })
      .catch((err) => {
        if (!cancelled) setErrorMsg(err.message);
      })
      .finally(() => {
        if (!cancelled) setLoadingInit(false);
      });
    return () => {
      cancelled = true;
    };
  }, [loadSimulationsForModel]);

  const handleModelChange = async (nextModelId) => {
    setSelectedModelId(nextModelId);
    setErrorMsg(null);
    await loadSimulationsForModel(nextModelId);
  };

  const applyPreset = (preset) => {
    setScenarioName(preset.name);
    setPriceChangePct(preset.price);
    setTargetDiscountPct(preset.discount);
    setDemandShockPct(preset.shock);
  };

  const handleRun = async (event) => {
    event.preventDefault();
    if (!selectedModelId || running) return;
    setRunning(true);
    setErrorMsg(null);
    try {
      const payload = {
        model_run_id: selectedModelId,
        name: scenarioName.trim() || null,
        price_change_pct: Number(priceChangePct),
        target_discount_pct: Number(targetDiscountPct),
        demand_shock_pct: Number(demandShockPct),
        unit_cost: unitCost !== "" ? Number(unitCost) : null,
        revenue_target: revenueTarget !== "" ? Number(revenueTarget) : null,
        n_simulations: Number(nSimulations),
      };
      const created = await runSimulation(payload);
      setActiveSim(created);
      setScenarioName("");
      await loadSimulationsForModel(selectedModelId, created.id);
    } catch (err) {
      setErrorMsg(err.message);
    } finally {
      setRunning(false);
    }
  };

  const handleSelectSim = async (simId) => {
    setErrorMsg(null);
    try {
      const detail = await getSimulation(simId);
      setActiveSim(detail);
    } catch (err) {
      setErrorMsg(err.message);
    }
  };

  const handleDeleteSim = async (event, simId) => {
    event.stopPropagation();
    setDeletingId(simId);
    setErrorMsg(null);
    try {
      await deleteSimulation(simId);
      await loadSimulationsForModel(selectedModelId);
    } catch (err) {
      setErrorMsg(err.message);
    } finally {
      setDeletingId(null);
    }
  };

  const warnings = activeSim?.result?.warnings || [];

  return (
    <div className="space-y-6">
      {errorMsg && (
        <div className="flex items-start gap-2.5 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs text-rose-700">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
          <span>{errorMsg}</span>
        </div>
      )}

      {/* Scenario Controls Panel */}
      <GlassCard accent="teal" className="p-6">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="flex items-center gap-2 text-base font-semibold text-slate-900">
              <SlidersHorizontal className="h-4 w-4 text-brand-teal" />
              Step 3: Price &amp; Promo Simulator
            </h2>
            <p className="text-xs text-slate-500">
              Try a quick preset or adjust the sliders below to see how a price
              change or discount affects your PKR sales and profit.
            </p>
          </div>
          <StatusBadge variant="online" label="Risk Simulation" />
        </div>

        {loadingInit ? (
          <p className="mt-4 text-xs text-slate-500">
            Loading your saved forecasts...
          </p>
        ) : modelRuns.length === 0 ? (
          <div className="mt-4 flex flex-wrap items-center justify-between gap-3 rounded-lg border border-slate-200 bg-slate-50 px-4 py-4 text-xs text-slate-600">
            <span>
              Build a Sales Forecast first so the simulator knows your store&apos;s
              demand patterns.
            </span>
            <Link
              to="/forecast"
              className="rounded-lg bg-brand-teal px-3.5 py-1.5 font-medium text-white hover:bg-brand-teal-hover"
            >
              Step 2: Build Sales Forecast
            </Link>
          </div>
        ) : (
          <form onSubmit={handleRun} className="mt-5 space-y-5">
            {/* 1-Click Quick Scenarios */}
            <div className="flex flex-wrap items-center gap-2">
              <span className="inline-flex items-center gap-1 text-[11px] font-medium text-slate-500">
                <Sparkles className="h-3.5 w-3.5 text-brand-teal" />
                Quick Ideas:
              </span>
              {QUICK_PRESETS.map((preset) => (
                <button
                  key={preset.label}
                  type="button"
                  onClick={() => applyPreset(preset)}
                  className="rounded-full border border-slate-200 bg-slate-50 px-3 py-1 text-[11px] font-medium text-slate-700 transition-colors hover:border-brand-teal hover:bg-brand-mint hover:text-brand-teal"
                >
                  {preset.label}
                </button>
              ))}
            </div>

            <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
              <div>
                <label className="mb-1.5 block text-xs font-medium text-slate-700">
                  Base Sales Forecast
                </label>
                <select
                  value={selectedModelId}
                  onChange={(e) => handleModelChange(e.target.value)}
                  className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs text-slate-900 outline-none focus:border-brand-teal focus:ring-2 focus:ring-brand-teal/15"
                >
                  {modelRuns.map((r) => (
                    <option key={r.id} value={r.id}>
                      {r.product_filter ? `Product: ${r.product_filter}` : "All Products"} ·{" "}
                      {r.horizon_days}d (±{r.mae.toFixed(1)} avg error)
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="mb-1.5 block text-xs font-medium text-slate-700">
                  Plan Name (optional)
                </label>
                <input
                  type="text"
                  value={scenarioName}
                  onChange={(e) => setScenarioName(e.target.value)}
                  placeholder="e.g., Eid 15% Discount Sale"
                  className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs text-slate-900 placeholder-slate-400 outline-none focus:border-brand-teal focus:ring-2 focus:ring-brand-teal/15"
                />
              </div>

              <div>
                <label className="mb-1.5 block text-xs font-medium text-slate-700">
                  Simulation Detail
                  <InfoTip text="More simulated futures give smoother Best-Case and Worst-Case estimates." />
                </label>
                <select
                  value={nSimulations}
                  onChange={(e) => setNSimulations(Number(e.target.value))}
                  className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs text-slate-900 outline-none focus:border-brand-teal focus:ring-2 focus:ring-brand-teal/15"
                >
                  {SIM_COUNT_OPTIONS.map((opt) => (
                    <option key={opt.value} value={opt.value}>
                      {opt.label}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            {/* Sliders */}
            <div className="grid grid-cols-1 gap-5 rounded-xl border border-slate-200 bg-slate-50/80 p-4 md:grid-cols-3">
              <div>
                <div className="flex items-center justify-between text-xs">
                  <span className="font-medium text-slate-700">
                    Price Change
                    <InfoTip text="Raise or lower your normal selling price by this percentage." />
                  </span>
                  <span className="font-mono font-semibold text-brand-teal">
                    {priceChangePct > 0 ? `+${priceChangePct}%` : `${priceChangePct}%`}
                  </span>
                </div>
                <input
                  type="range"
                  min={-40}
                  max={60}
                  step={1}
                  value={priceChangePct}
                  onChange={(e) => setPriceChangePct(Number(e.target.value))}
                  className="mt-2 w-full accent-teal-700"
                />
                <div className="mt-1 flex justify-between font-mono text-[10px] text-slate-500">
                  <span>-40% (Cheaper)</span>
                  <span>0%</span>
                  <span>+60% (Higher)</span>
                </div>
              </div>

              <div>
                <div className="flex items-center justify-between text-xs">
                  <span className="font-medium text-slate-700">
                    Promo Discount %
                    <InfoTip text="Offer a promotional discount off the selling price." />
                  </span>
                  <span className="font-mono font-semibold text-violet-600">
                    {targetDiscountPct}%
                  </span>
                </div>
                <input
                  type="range"
                  min={0}
                  max={60}
                  step={1}
                  value={targetDiscountPct}
                  onChange={(e) => setTargetDiscountPct(Number(e.target.value))}
                  className="mt-2 w-full accent-violet-600"
                />
                <div className="mt-1 flex justify-between font-mono text-[10px] text-slate-500">
                  <span>0% (No Sale)</span>
                  <span>30%</span>
                  <span>60%</span>
                </div>
              </div>

              <div>
                <div className="flex items-center justify-between text-xs">
                  <span className="font-medium text-slate-700">
                    Market Demand Shift
                    <InfoTip text="Test what happens if overall customer demand rises (e.g., holiday rush) or drops (slow season)." />
                  </span>
                  <span className="font-mono font-semibold text-blue-600">
                    {demandShockPct > 0 ? `+${demandShockPct}%` : `${demandShockPct}%`}
                  </span>
                </div>
                <input
                  type="range"
                  min={-30}
                  max={30}
                  step={1}
                  value={demandShockPct}
                  onChange={(e) => setDemandShockPct(Number(e.target.value))}
                  className="mt-2 w-full accent-blue-600"
                />
                <div className="mt-1 flex justify-between font-mono text-[10px] text-slate-500">
                  <span>-30% (Slow)</span>
                  <span>0%</span>
                  <span>+30% (Busy)</span>
                </div>
              </div>
            </div>

            {/* Optional Cost & Revenue Target */}
            <div className="grid grid-cols-1 gap-4 md:grid-cols-3 md:items-end">
              <div>
                <label className="mb-1.5 block text-xs font-medium text-slate-700">
                  Cost Per Item in PKR (optional)
                  <InfoTip text="Enter what 1 unit costs you so the simulator can calculate your expected profit." />
                </label>
                <input
                  type="number"
                  min="0"
                  step="1"
                  value={unitCost}
                  onChange={(e) => setUnitCost(e.target.value)}
                  placeholder="e.g., 1500"
                  className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs text-slate-900 placeholder-slate-400 outline-none focus:border-brand-teal focus:ring-2 focus:ring-brand-teal/15"
                />
              </div>

              <div>
                <label className="mb-1.5 block text-xs font-medium text-slate-700">
                  Sales Goal in PKR (optional)
                  <InfoTip text="Enter a target revenue to see the percentage risk of falling short." />
                </label>
                <input
                  type="number"
                  min="0"
                  step="100"
                  value={revenueTarget}
                  onChange={(e) => setRevenueTarget(e.target.value)}
                  placeholder="e.g., 500000"
                  className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs text-slate-900 placeholder-slate-400 outline-none focus:border-brand-teal focus:ring-2 focus:ring-brand-teal/15"
                />
              </div>

              <button
                type="submit"
                disabled={running || !selectedModelId}
                className="inline-flex h-9 items-center justify-center gap-2 rounded-lg bg-brand-teal px-5 text-xs font-semibold text-white shadow-sm transition-colors hover:bg-brand-teal-hover disabled:cursor-not-allowed disabled:opacity-45"
              >
                {running ? (
                  <>
                    <RefreshCw className="h-3.5 w-3.5 animate-spin" />
                    <span>Testing {nSimulations.toLocaleString()} futures...</span>
                  </>
                ) : (
                  <>
                    <Play className="h-3.5 w-3.5" />
                    <span>Test This Scenario</span>
                  </>
                )}
              </button>
            </div>
          </form>
        )}
      </GlassCard>

      {/* Active Simulation Results */}
      {activeSim && (
        <div className="space-y-6">
          {warnings.length > 0 && (
            <div className="space-y-2">
              {warnings.map((w, idx) => (
                <div
                  key={idx}
                  className="flex items-start gap-2.5 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-xs text-amber-800"
                >
                  <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
                  <span>{w}</span>
                </div>
              ))}
            </div>
          )}

          {/* Scenario vs Baseline KPI Cards */}
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <GlassCard accent="emerald" className="p-5">
              <span className="text-xs font-medium uppercase tracking-wider text-slate-500">
                Expected Revenue
                <InfoTip text="The middle (most likely) total revenue in PKR across all simulated futures." />
              </span>
              <p className="mt-2 font-mono text-2xl font-semibold text-brand-teal">
                {formatPKR(activeSim.p50_revenue)}
              </p>
              <p className="mt-1 font-mono text-[11px] text-slate-500">
                vs Current {formatPKR(activeSim.baseline_total_revenue)} (
                {formatSignedPct(activeSim.result?.revenue_delta_pct)})
              </p>
            </GlassCard>

            <GlassCard className="p-5">
              <span className="text-xs font-medium uppercase tracking-wider text-slate-500">
                Expected Units Sold
              </span>
              <p className="mt-2 font-mono text-2xl font-semibold text-slate-900">
                {activeSim.p50_units.toLocaleString(undefined, {
                  maximumFractionDigits: 0,
                })}{" "}
                units
              </p>
              <p className="mt-1 font-mono text-[11px] text-slate-500">
                vs Current {Math.round(activeSim.baseline_total_units).toLocaleString()} (
                {formatSignedPct(activeSim.result?.units_delta_pct)})
              </p>
            </GlassCard>

            <GlassCard className="p-5">
              <span className="text-xs font-medium uppercase tracking-wider text-slate-500">
                Expected Profit
              </span>
              <p className="mt-2 font-mono text-2xl font-semibold text-slate-900">
                {activeSim.p50_profit !== null
                  ? formatPKR(activeSim.p50_profit)
                  : "Cost Not Entered"}
              </p>
              <p className="mt-1 font-mono text-[11px] text-slate-500">
                {activeSim.p50_profit !== null
                  ? `${formatPKR(activeSim.p10_profit)} – ${formatPKR(activeSim.p90_profit)}`
                  : "Enter Cost Per Item above to see profit"}
              </p>
            </GlassCard>

            <GlassCard className="p-5">
              <span className="text-xs font-medium uppercase tracking-wider text-slate-500">
                Chance to Beat Current Plan
                <InfoTip text="Percentage of simulated futures where this new scenario earns more revenue than keeping your current prices." />
              </span>
              <p className="mt-2 font-mono text-2xl font-semibold text-violet-600">
                {activeSim.prob_beat_baseline !== null
                  ? `${activeSim.prob_beat_baseline.toFixed(1)}%`
                  : "N/A"}
              </p>
              <Link
                to="/risk"
                className="mt-1 inline-flex items-center gap-1 text-[11px] font-semibold text-brand-teal hover:underline"
              >
                See Risk &amp; Safety Check
                <ArrowRight className="h-3 w-3" />
              </Link>
            </GlassCard>
          </div>

          <MonteCarloFanChart
            fanSeries={activeSim.result?.fan_series || []}
            hasRevenue={activeSim.p50_revenue !== null}
          />
        </div>
      )}

      {/* Saved Scenarios List */}
      {simulations.length > 0 && (
        <GlassCard className="p-5">
          <h3 className="text-sm font-semibold text-slate-900">
            Recently Tested Scenarios ({simulations.length})
          </h3>
          <div className="mt-3 grid grid-cols-1 gap-3 md:grid-cols-2 xl:grid-cols-3">
            {simulations.map((sim) => {
              const selected = activeSim?.id === sim.id;
              return (
                <div
                  key={sim.id}
                  onClick={() => handleSelectSim(sim.id)}
                  role="button"
                  tabIndex={0}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" || e.key === " ") handleSelectSim(sim.id);
                  }}
                  className={`cursor-pointer rounded-xl border p-3.5 transition-colors ${
                    selected
                      ? "border-emerald-300 bg-brand-mint/70 ring-1 ring-emerald-500/20"
                      : "border-slate-200 bg-white hover:border-slate-300 hover:bg-slate-50/70"
                  }`}
                >
                  <div className="flex items-start justify-between gap-2">
                    <div className="min-w-0">
                      <p className="truncate text-xs font-semibold text-slate-900">
                        {sim.name}
                      </p>
                      <p className="mt-0.5 font-mono text-[11px] text-slate-500">
                        Expected: {formatPKR(sim.p50_revenue)} ·{" "}
                        {sim.n_simulations.toLocaleString()} futures
                      </p>
                    </div>
                    <button
                      type="button"
                      onClick={(e) => handleDeleteSim(e, sim.id)}
                      disabled={deletingId === sim.id}
                      className="rounded-md p-1 text-slate-400 hover:bg-rose-50 hover:text-rose-600"
                      title="Delete scenario"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        </GlassCard>
      )}
    </div>
  );
}
