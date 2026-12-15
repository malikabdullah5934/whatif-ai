import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  Cpu,
  Database,
  Download,
  FileJson,
  RefreshCw,
  ShieldCheck,
  Sparkles,
  Trash2,
} from "lucide-react";
import GlassCard from "../components/ui/GlassCard";
import StatusBadge from "../components/ui/StatusBadge";
import ScenarioComparisonChart from "../components/history/ScenarioComparisonChart";
import ModelAccuracyChart from "../components/history/ModelAccuracyChart";
import {
  downloadAuditExport,
  getHistorySummary,
} from "../services/historyService";
import {
  deleteSimulation,
  listSimulations,
} from "../services/simulationService";
import {
  deleteOptimization,
  listOptimizations,
} from "../services/optimizerService";
import { formatPKR, formatSignedPct } from "../utils/formatters";

export default function HistoryPage() {
  const [activeTab, setActiveTab] = useState("simulations");
  const [summary, setSummary] = useState(null);
  const [simulations, setSimulations] = useState([]);
  const [optimizations, setOptimizations] = useState([]);
  const [selectedSimIds, setSelectedSimIds] = useState([]);
  const [loading, setLoading] = useState(true);
  const [exporting, setExporting] = useState(false);
  const [error, setError] = useState(null);

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [sumRes, simRes, optRes] = await Promise.all([
        getHistorySummary({ limitModels: 30 }),
        listSimulations({ limit: 50, offset: 0 }),
        listOptimizations({ limit: 50, offset: 0 }),
      ]);
      const sims = simRes.items || [];
      setSummary(sumRes);
      setSimulations(sims);
      setOptimizations(optRes.items || []);
      setSelectedSimIds((prev) => {
        const valid = prev.filter((id) => sims.some((s) => s.id === id));
        if (valid.length >= 2) return valid;
        return sims.slice(0, Math.min(3, sims.length)).map((s) => s.id);
      });
    } catch (err) {
      setError(
        err?.response?.data?.detail ||
          err.message ||
          "Failed to load saved plans and reports."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  function toggleSimSelect(simId) {
    setSelectedSimIds((prev) => {
      if (prev.includes(simId)) {
        return prev.filter((id) => id !== simId);
      }
      if (prev.length >= 4) {
        return [...prev.slice(1), simId];
      }
      return [...prev, simId];
    });
  }

  async function handleExport(format) {
    setExporting(true);
    setError(null);
    try {
      await downloadAuditExport({ scope: activeTab, format });
    } catch (err) {
      setError(
        err?.response?.data?.detail ||
          err.message ||
          "Failed to download report."
      );
    } finally {
      setExporting(false);
    }
  }

  async function handleDeleteSim(simId) {
    try {
      await deleteSimulation(simId);
      setSimulations((prev) => prev.filter((s) => s.id !== simId));
      setSelectedSimIds((prev) => prev.filter((id) => id !== simId));
    } catch (err) {
      setError(err?.response?.data?.detail || "Failed to delete scenario.");
    }
  }

  async function handleDeleteOpt(optId) {
    try {
      await deleteOptimization(optId);
      setOptimizations((prev) => prev.filter((o) => o.id !== optId));
    } catch (err) {
      setError(err?.response?.data?.detail || "Failed to delete price plan.");
    }
  }

  const comparedScenarios = simulations.filter((s) =>
    selectedSimIds.includes(s.id)
  );
  const accuracyTrend = summary?.model_accuracy_trend || [];

  return (
    <div className="space-y-6">
      {/* Header + Export Actions */}
      <GlassCard accent="teal" className="p-6">
        <div className="flex flex-col justify-between gap-4 lg:flex-row lg:items-center">
          <div className="space-y-1.5">
            <div className="flex flex-wrap items-center gap-2.5">
              <span className="font-mono text-xs font-semibold uppercase tracking-widest text-brand-teal">
                Compare &amp; Download
              </span>
              <StatusBadge variant="online" label="Saved in Cloud DB" />
            </div>
            <h2 className="text-2xl font-semibold tracking-tight text-slate-900">
              Saved Plans &amp; Reports
            </h2>
            <p className="max-w-2xl text-sm text-slate-600">
              Compare your tested scenarios side-by-side in PKR, review Best
              Price recommendations, check forecast accuracy, and download CSV
              or JSON reports.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            <button
              type="button"
              onClick={() => handleExport("csv")}
              disabled={exporting}
              className="inline-flex items-center gap-2 rounded-lg bg-brand-teal px-3.5 py-2 text-xs font-semibold text-white shadow-sm transition-colors hover:bg-brand-teal-hover disabled:opacity-50"
            >
              <Download className="h-3.5 w-3.5" />
              <span>Download CSV</span>
            </button>
            <button
              type="button"
              onClick={() => handleExport("json")}
              disabled={exporting}
              className="inline-flex items-center gap-2 rounded-lg border border-slate-200 bg-white px-3.5 py-2 text-xs font-medium text-slate-700 transition-colors hover:border-brand-teal hover:bg-slate-50 hover:text-slate-900 disabled:opacity-50"
            >
              <FileJson className="h-3.5 w-3.5 text-brand-teal" />
              <span>Download JSON</span>
            </button>
            <button
              type="button"
              onClick={loadAll}
              disabled={loading}
              className="inline-flex items-center gap-2 rounded-lg border border-slate-200 bg-white px-3.5 py-2 text-xs font-medium text-slate-700 transition-colors hover:border-brand-teal hover:bg-slate-50 hover:text-slate-900 disabled:opacity-50"
            >
              <RefreshCw
                className={`h-3.5 w-3.5 text-brand-teal ${loading ? "animate-spin" : ""}`}
              />
              <span>Refresh</span>
            </button>
          </div>
        </div>
      </GlassCard>

      {error && (
        <div className="flex items-start gap-3 rounded-lg border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
          <p>{error}</p>
        </div>
      )}

      {/* Workspace Summary KPI Strip */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <GlassCard accent="teal" className="p-4">
          <div className="flex items-center justify-between">
            <span className="text-[11px] font-medium uppercase tracking-wider text-slate-500">
              Sales Files
            </span>
            <Database className="h-4 w-4 text-brand-teal" />
          </div>
          <p className="mt-2 font-mono text-xl font-semibold text-slate-900">
            {summary?.total_datasets ?? 0}
          </p>
        </GlassCard>

        <GlassCard className="p-4">
          <div className="flex items-center justify-between">
            <span className="text-[11px] font-medium uppercase tracking-wider text-slate-500">
              Forecasts Built
            </span>
            <Cpu className="h-4 w-4 text-blue-600" />
          </div>
          <p className="mt-2 font-mono text-xl font-semibold text-slate-900">
            {summary?.total_model_runs ?? 0}
          </p>
        </GlassCard>

        <GlassCard className="p-4">
          <div className="flex items-center justify-between">
            <span className="text-[11px] font-medium uppercase tracking-wider text-slate-500">
              Scenarios Tested
            </span>
            <ShieldCheck className="h-4 w-4 text-amber-600" />
          </div>
          <p className="mt-2 font-mono text-xl font-semibold text-slate-900">
            {summary?.total_simulations ?? 0}
          </p>
        </GlassCard>

        <GlassCard accent="emerald" className="p-4">
          <div className="flex items-center justify-between">
            <span className="text-[11px] font-medium uppercase tracking-wider text-slate-500">
              Best Price Plans
            </span>
            <Sparkles className="h-4 w-4 text-emerald-600" />
          </div>
          <p className="mt-2 font-mono text-xl font-semibold text-slate-900">
            {summary?.total_optimizations ?? 0}{" "}
            <span className="text-xs font-normal text-emerald-600">
              ({summary?.feasible_optimizations ?? 0} safe)
            </span>
          </p>
        </GlassCard>
      </div>

      {/* Section Tabs */}
      <div className="flex flex-wrap gap-2 border-b border-slate-200 pb-3">
        {[
          {
            id: "simulations",
            label: `Tested Scenarios (${simulations.length})`,
          },
          {
            id: "optimizations",
            label: `Best Price Plans (${optimizations.length})`,
          },
          {
            id: "models",
            label: `Forecast Accuracy (${accuracyTrend.length})`,
          },
        ].map((tab) => (
          <button
            key={tab.id}
            type="button"
            onClick={() => setActiveTab(tab.id)}
            className={`rounded-lg border px-4 py-2 text-xs font-medium transition-colors ${
              activeTab === tab.id
                ? "border-emerald-200 bg-brand-mint text-brand-teal"
                : "border-slate-200 bg-white text-slate-600 hover:bg-slate-50 hover:text-slate-900"
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Tab 1: Simulations */}
      {activeTab === "simulations" && (
        <div className="space-y-6">
          <ScenarioComparisonChart scenarios={comparedScenarios} />

          <GlassCard className="p-6">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="text-sm font-semibold text-slate-900">
                  All Tested Scenarios
                </h3>
                <p className="text-xs text-slate-500">
                  Tick up to 4 scenarios to compare side-by-side above
                </p>
              </div>
              <Link
                to="/simulator"
                className="text-xs font-semibold text-brand-teal hover:underline"
              >
                + Test New Scenario
              </Link>
            </div>

            {simulations.length === 0 ? (
              <p className="mt-4 text-xs text-slate-500">
                No scenarios tested yet.
              </p>
            ) : (
              <div className="mt-4 overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-slate-200 text-[11px] uppercase tracking-wider text-slate-500">
                      <th className="pb-2.5 pr-3">Compare</th>
                      <th className="pb-2.5 pr-4">Scenario Name</th>
                      <th className="pb-2.5 pr-4">Days / Futures</th>
                      <th className="pb-2.5 pr-4">Expected Revenue</th>
                      <th className="pb-2.5 pr-4">Worst-Case Floor</th>
                      <th className="pb-2.5 pr-4">Beat Current Plan</th>
                      <th className="pb-2.5 text-right">Delete</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {simulations.map((sim) => {
                      const checked = selectedSimIds.includes(sim.id);
                      return (
                        <tr
                          key={sim.id}
                          className={`hover:bg-slate-50/80 ${
                            checked ? "bg-brand-mint/40" : ""
                          }`}
                        >
                          <td className="py-2.5 pr-3">
                            <input
                              type="checkbox"
                              checked={checked}
                              onChange={() => toggleSimSelect(sim.id)}
                              className="h-3.5 w-3.5 accent-teal-700"
                            />
                          </td>
                          <td className="py-2.5 pr-4 font-medium text-slate-900">
                            {sim.name}
                          </td>
                          <td className="py-2.5 pr-4 font-mono text-slate-600">
                            {sim.horizon_days}d ·{" "}
                            {sim.n_simulations.toLocaleString()}
                          </td>
                          <td className="py-2.5 pr-4 font-mono font-semibold text-brand-teal">
                            {formatPKR(sim.p50_revenue)}
                          </td>
                          <td className="py-2.5 pr-4 font-mono text-amber-700">
                            {formatPKR(sim.var_95_revenue)}
                          </td>
                          <td className="py-2.5 pr-4 font-mono text-slate-700">
                            {sim.prob_beat_baseline !== null
                              ? `${Number(sim.prob_beat_baseline).toFixed(1)}%`
                              : "N/A"}
                          </td>
                          <td className="py-2.5 text-right">
                            <button
                              type="button"
                              onClick={() => handleDeleteSim(sim.id)}
                              aria-label={`Delete ${sim.name}`}
                              className="rounded border border-slate-200 bg-white p-1 text-slate-400 hover:border-rose-200 hover:bg-rose-50 hover:text-rose-600"
                            >
                              <Trash2 className="h-3.5 w-3.5" />
                            </button>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}
          </GlassCard>
        </div>
      )}

      {/* Tab 2: Optimizations Archive */}
      {activeTab === "optimizations" && (
        <GlassCard className="p-6">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold text-slate-900">
              Saved Best Price Plans
            </h3>
            <Link
              to="/optimizer"
              className="text-xs font-semibold text-brand-teal hover:underline"
            >
              + Find New Best Price
            </Link>
          </div>

          {optimizations.length === 0 ? (
            <p className="mt-4 text-xs text-slate-500">
              No price plans saved yet.
            </p>
          ) : (
            <div className="mt-4 overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-slate-200 text-[11px] uppercase tracking-wider text-slate-500">
                    <th className="pb-2.5 pr-4">Plan Name</th>
                    <th className="pb-2.5 pr-4">Goal</th>
                    <th className="pb-2.5 pr-4">Recommended Price</th>
                    <th className="pb-2.5 pr-4">Revenue Change</th>
                    <th className="pb-2.5 pr-4">Profit Change</th>
                    <th className="pb-2.5 pr-4">Safety Rules</th>
                    <th className="pb-2.5 text-right">Delete</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {optimizations.map((opt) => (
                    <tr key={opt.id} className="hover:bg-slate-50/80">
                      <td className="py-2.5 pr-4 font-medium text-slate-900">
                        {opt.name}
                      </td>
                      <td className="py-2.5 pr-4 text-slate-600">
                        {opt.objective === "maximize_profit"
                          ? "Highest Profit"
                          : "Highest Revenue"}
                      </td>
                      <td className="py-2.5 pr-4 font-mono font-semibold text-brand-teal">
                        {opt.constraints_satisfied
                          ? `Price ${formatSignedPct(opt.optimal_price_change_pct, 1)} · Disc ${Number(
                              opt.optimal_discount_pct
                            ).toFixed(1)}%`
                          : "No Safe Plan"}
                      </td>
                      <td className="py-2.5 pr-4 font-mono font-semibold text-emerald-600">
                        {formatSignedPct(opt.revenue_lift_pct, 1)}
                      </td>
                      <td className="py-2.5 pr-4 font-mono font-semibold text-emerald-600">
                        {formatSignedPct(opt.profit_lift_pct, 1)}
                      </td>
                      <td className="py-2.5 pr-4">
                        <StatusBadge
                          variant={
                            opt.constraints_satisfied ? "online" : "offline"
                          }
                          label={
                            opt.constraints_satisfied ? "Safe" : "Breaks Rules"
                          }
                        />
                      </td>
                      <td className="py-2.5 text-right">
                        <button
                          type="button"
                          onClick={() => handleDeleteOpt(opt.id)}
                          aria-label={`Delete ${opt.name}`}
                          className="rounded border border-slate-200 bg-white p-1 text-slate-400 hover:border-rose-200 hover:bg-rose-50 hover:text-rose-600"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </GlassCard>
      )}

      {/* Tab 3: Forecast Accuracy */}
      {activeTab === "models" && (
        <div className="space-y-6">
          <ModelAccuracyChart trend={accuracyTrend} />

          <GlassCard className="p-6">
            <h3 className="text-sm font-semibold text-slate-900">
              Saved Forecast Accuracy Log
            </h3>
            {accuracyTrend.length === 0 ? (
              <p className="mt-4 text-xs text-slate-500">
                No saved forecasts yet.
              </p>
            ) : (
              <div className="mt-4 overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-slate-200 text-[11px] uppercase tracking-wider text-slate-500">
                      <th className="pb-2.5 pr-4">Sales File</th>
                      <th className="pb-2.5 pr-4">Days Ahead</th>
                      <th className="pb-2.5 pr-4">AI Avg Error</th>
                      <th className="pb-2.5 pr-4">Simple Baseline Error</th>
                      <th className="pb-2.5">Pattern Match Score</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 font-mono">
                    {[...accuracyTrend].reverse().map((m) => (
                      <tr key={m.model_run_id} className="hover:bg-slate-50/80">
                        <td className="py-2.5 pr-4 font-sans font-medium text-slate-900">
                          {m.dataset_name || "Sales File"}
                        </td>
                        <td className="py-2.5 pr-4 text-slate-600">
                          {m.horizon_days}d
                        </td>
                        <td className="py-2.5 pr-4 font-semibold text-brand-teal">
                          ±{Number(m.mae).toFixed(1)} units
                        </td>
                        <td className="py-2.5 pr-4 text-violet-600">
                          ±{Number(m.baseline_mae).toFixed(1)} units
                        </td>
                        <td className="py-2.5 font-semibold text-emerald-600">
                          {Math.max(0, Math.round(m.r2_score * 100))}%
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </GlassCard>
        </div>
      )}
    </div>
  );
}
