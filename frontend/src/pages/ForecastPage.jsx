import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertCircle,
  ArrowRight,
  Cpu,
  Play,
  RefreshCw,
  Trash2,
  TrendingUp,
} from "lucide-react";
import GlassCard from "../components/ui/GlassCard";
import StatusBadge from "../components/ui/StatusBadge";
import InfoTip from "../components/ui/InfoTip";
import ForecastChart from "../components/forecast/ForecastChart";
import FeatureImportanceChart from "../components/forecast/FeatureImportanceChart";
import { listDatasets } from "../services/datasetService";
import {
  deleteForecastRun,
  getForecastRun,
  listDatasetProducts,
  listForecastRuns,
  trainForecast,
} from "../services/forecastService";
import { formatPKR } from "../utils/formatters";

const HORIZON_OPTIONS = [7, 14, 30, 60, 90];

export default function ForecastPage() {
  const [datasets, setDatasets] = useState([]);
  const [selectedDatasetId, setSelectedDatasetId] = useState("");
  const [products, setProducts] = useState([]);
  const [selectedProduct, setSelectedProduct] = useState("");
  const [horizonDays, setHorizonDays] = useState(14);

  const [runs, setRuns] = useState([]);
  const [activeRun, setActiveRun] = useState(null);
  const [loadingInit, setLoadingInit] = useState(true);
  const [training, setTraining] = useState(false);
  const [deletingRunId, setDeletingRunId] = useState(null);
  const [errorMsg, setErrorMsg] = useState(null);

  const loadRunsForDataset = useCallback(async (datasetId, preferredRunId = null) => {
    if (!datasetId) {
      setRuns([]);
      setActiveRun(null);
      return;
    }
    try {
      const res = await listForecastRuns({ datasetId, limit: 20 });
      const items = res.items || [];
      setRuns(items);
      const targetId = preferredRunId || items[0]?.id || null;
      if (targetId) {
        const detail = await getForecastRun(targetId);
        setActiveRun(detail);
      } else {
        setActiveRun(null);
      }
    } catch (err) {
      setErrorMsg(err.message);
    }
  }, []);

  const loadProductsForDataset = useCallback(async (datasetId) => {
    if (!datasetId) {
      setProducts([]);
      setSelectedProduct("");
      return;
    }
    try {
      const res = await listDatasetProducts(datasetId);
      setProducts(res.products || []);
      setSelectedProduct("");
    } catch {
      setProducts([]);
      setSelectedProduct("");
    }
  }, []);

  useEffect(() => {
    let cancelled = false;
    setLoadingInit(true);
    listDatasets({ limit: 50 })
      .then(async (res) => {
        if (cancelled) return;
        const items = res.items || [];
        setDatasets(items);
        if (items.length > 0) {
          const firstId = items[0].id;
          setSelectedDatasetId(firstId);
          await Promise.all([
            loadProductsForDataset(firstId),
            loadRunsForDataset(firstId),
          ]);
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
  }, [loadProductsForDataset, loadRunsForDataset]);

  const handleDatasetChange = async (nextId) => {
    setSelectedDatasetId(nextId);
    setErrorMsg(null);
    await Promise.all([
      loadProductsForDataset(nextId),
      loadRunsForDataset(nextId),
    ]);
  };

  const handleTrain = async (event) => {
    event.preventDefault();
    if (!selectedDatasetId || training) return;
    setTraining(true);
    setErrorMsg(null);
    try {
      const created = await trainForecast({
        datasetId: selectedDatasetId,
        horizonDays,
        productId: selectedProduct || null,
      });
      setActiveRun(created);
      await loadRunsForDataset(selectedDatasetId, created.id);
    } catch (err) {
      setErrorMsg(err.message);
    } finally {
      setTraining(false);
    }
  };

  const handleSelectRun = async (runId) => {
    setErrorMsg(null);
    try {
      const detail = await getForecastRun(runId);
      setActiveRun(detail);
    } catch (err) {
      setErrorMsg(err.message);
    }
  };

  const handleDeleteRun = async (event, runId) => {
    event.stopPropagation();
    setDeletingRunId(runId);
    setErrorMsg(null);
    try {
      await deleteForecastRun(runId);
      await loadRunsForDataset(selectedDatasetId);
    } catch (err) {
      setErrorMsg(err.message);
    } finally {
      setDeletingRunId(null);
    }
  };

  const futurePoints = (activeRun?.points || []).filter(
    (p) => p.segment === "future"
  );

  const matchPct =
    activeRun !== null && activeRun !== undefined
      ? Math.max(0, Math.min(100, activeRun.r2_score * 100))
      : null;

  return (
    <div className="space-y-6">
      {errorMsg && (
        <div className="flex items-start gap-2.5 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs text-rose-700">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
          <span>{errorMsg}</span>
        </div>
      )}

      {/* Training Controls */}
      <GlassCard accent="teal" className="p-6">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-base font-semibold text-slate-900">
              Step 2: Build Your Sales Forecast
            </h2>
            <p className="text-xs text-slate-500">
              Pick a sales file and choose how many days ahead you want to
              predict (needs at least 14 days of sales history).
            </p>
          </div>
          <StatusBadge variant="online" label="Live AI Forecast" />
        </div>

        {loadingInit ? (
          <p className="mt-4 text-xs text-slate-500">Loading your sales files...</p>
        ) : datasets.length === 0 ? (
          <div className="mt-4 flex flex-wrap items-center justify-between gap-3 rounded-lg border border-slate-200 bg-slate-50 px-4 py-4 text-xs text-slate-600">
            <span>
              Upload a sales CSV or Excel file first so the AI can learn your
              sales patterns.
            </span>
            <Link
              to="/data"
              className="rounded-lg bg-brand-teal px-3.5 py-1.5 font-medium text-white hover:bg-brand-teal-hover"
            >
              Step 1: Upload Sales Data
            </Link>
          </div>
        ) : (
          <form
            onSubmit={handleTrain}
            className="mt-5 grid grid-cols-1 gap-4 md:grid-cols-4 md:items-end"
          >
            <div>
              <label className="mb-1.5 block text-xs font-medium text-slate-700">
                Sales File
              </label>
              <select
                value={selectedDatasetId}
                onChange={(e) => handleDatasetChange(e.target.value)}
                className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs text-slate-900 outline-none focus:border-brand-teal focus:ring-2 focus:ring-brand-teal/15"
              >
                {datasets.map((ds) => (
                  <option key={ds.id} value={ds.id}>
                    {ds.name} ({ds.row_count.toLocaleString()} rows)
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="mb-1.5 block text-xs font-medium text-slate-700">
                Product Filter
              </label>
              <select
                value={selectedProduct}
                onChange={(e) => setSelectedProduct(e.target.value)}
                className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs text-slate-900 outline-none focus:border-brand-teal focus:ring-2 focus:ring-brand-teal/15"
              >
                <option value="">All Products Combined</option>
                {products.map((prod) => (
                  <option key={prod} value={prod}>
                    {prod}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="mb-1.5 block text-xs font-medium text-slate-700">
                Days to Predict
              </label>
              <select
                value={horizonDays}
                onChange={(e) => setHorizonDays(Number(e.target.value))}
                className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs text-slate-900 outline-none focus:border-brand-teal focus:ring-2 focus:ring-brand-teal/15"
              >
                {HORIZON_OPTIONS.map((days) => (
                  <option key={days} value={days}>
                    Next {days} days
                  </option>
                ))}
              </select>
            </div>

            <button
              type="submit"
              disabled={training || !selectedDatasetId}
              className="inline-flex h-9 items-center justify-center gap-2 rounded-lg bg-brand-teal px-4 text-xs font-semibold text-white shadow-sm transition-colors hover:bg-brand-teal-hover disabled:cursor-not-allowed disabled:opacity-45"
            >
              {training ? (
                <>
                  <RefreshCw className="h-3.5 w-3.5 animate-spin" />
                  <span>Building Forecast...</span>
                </>
              ) : (
                <>
                  <Play className="h-3.5 w-3.5" />
                  <span>Build Sales Forecast</span>
                </>
              )}
            </button>
          </form>
        )}
      </GlassCard>

      {/* Saved Runs Strip */}
      {runs.length > 0 && (
        <GlassCard className="p-5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className="flex items-center gap-2 text-sm font-semibold text-slate-900">
              <Cpu className="h-4 w-4 text-brand-teal" />
              Saved Forecasts ({runs.length})
            </h3>
            <Link
              to="/simulator"
              className="inline-flex items-center gap-1 text-xs font-semibold text-brand-teal hover:underline"
            >
              <span>Next: Test Prices in Simulator</span>
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>
          <div className="mt-3 grid grid-cols-1 gap-3 md:grid-cols-2 xl:grid-cols-3">
            {runs.map((run) => {
              const isSelected = activeRun?.id === run.id;
              return (
                <div
                  key={run.id}
                  onClick={() => handleSelectRun(run.id)}
                  role="button"
                  tabIndex={0}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" || e.key === " ") handleSelectRun(run.id);
                  }}
                  className={`cursor-pointer rounded-xl border p-3.5 transition-colors ${
                    isSelected
                      ? "border-emerald-300 bg-brand-mint/70 ring-1 ring-emerald-500/20"
                      : "border-slate-200 bg-white hover:border-slate-300 hover:bg-slate-50/70"
                  }`}
                >
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <p className="text-xs font-semibold text-slate-900">
                        {run.product_filter
                          ? `Product: ${run.product_filter}`
                          : "All Products"}{" "}
                        · Next {run.horizon_days}d
                      </p>
                      <p className="mt-0.5 font-mono text-[11px] text-slate-500">
                        Avg Error: ±{run.mae.toFixed(1)} units · Match:{" "}
                        {Math.max(0, Math.round(run.r2_score * 100))}%
                      </p>
                    </div>
                    <button
                      type="button"
                      onClick={(e) => handleDeleteRun(e, run.id)}
                      disabled={deletingRunId === run.id}
                      className="rounded-md p-1 text-slate-400 hover:bg-rose-50 hover:text-rose-600"
                      title="Delete forecast"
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

      {/* Active Model Results */}
      {activeRun && (
        <div className="space-y-6">
          {/* Friendly Accuracy KPIs */}
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <GlassCard accent="emerald" className="p-5">
              <span className="text-xs font-medium uppercase tracking-wider text-slate-500">
                Avg. Daily Error
                <InfoTip text="On average, how many units off the AI was when tested on your recent sales days. Lower is better." />
              </span>
              <p className="mt-2 font-mono text-2xl font-semibold text-brand-teal">
                ±{activeRun.mae.toFixed(1)} units
              </p>
              <p className="mt-1 font-mono text-[11px] text-slate-500">
                Simple baseline error: ±{activeRun.baseline_mae.toFixed(1)}
              </p>
            </GlassCard>

            <GlassCard className="p-5">
              <span className="text-xs font-medium uppercase tracking-wider text-slate-500">
                Error Percentage
                <InfoTip text="Average percentage difference between the AI's test predictions and your actual sales." />
              </span>
              <p className="mt-2 font-mono text-2xl font-semibold text-slate-900">
                {activeRun.mape !== null ? `${activeRun.mape.toFixed(1)}%` : "N/A"}
              </p>
              <p className="mt-1 font-mono text-[11px] text-slate-500">
                Typical daily swing: ±{activeRun.residual_std.toFixed(1)} units
              </p>
            </GlassCard>

            <GlassCard className="p-5">
              <span className="text-xs font-medium uppercase tracking-wider text-slate-500">
                Pattern Match Score
                <InfoTip text="How well the AI captured your sales ups and downs (0% = no match, 100% = perfect match)." />
              </span>
              <p className="mt-2 font-mono text-2xl font-semibold text-violet-600">
                {matchPct !== null ? `${matchPct.toFixed(0)}%` : "N/A"}
              </p>
              <p className="mt-1 font-mono text-[11px] text-slate-500">
                R² Score: {activeRun.r2_score.toFixed(2)}
              </p>
            </GlassCard>

            <GlassCard className="p-5">
              <span className="text-xs font-medium uppercase tracking-wider text-slate-500">
                Data Used to Learn
                <InfoTip text="80% of your oldest days are used to learn patterns; the newest 20% are held back for an honest accuracy check." />
              </span>
              <p className="mt-2 font-mono text-xl font-semibold text-slate-900">
                {activeRun.training_rows} learn / {activeRun.validation_rows} test
              </p>
              <p className="mt-1 font-mono text-[11px] text-slate-500">
                Skipped bad rows: {activeRun.excluded_rows} · Every{" "}
                {activeRun.cadence_days}d
              </p>
            </GlassCard>
          </div>

          <ForecastChart points={activeRun.points} />

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <FeatureImportanceChart
              featureImportance={activeRun.feature_importance}
            />

            <GlassCard className="overflow-hidden">
              <div className="flex items-center justify-between border-b border-slate-200 px-6 py-4">
                <div>
                  <h3 className="flex items-center gap-2 text-sm font-semibold text-slate-900">
                    <TrendingUp className="h-4 w-4 text-brand-teal" />
                    Day-by-Day Sales Forecast
                  </h3>
                  <p className="text-xs text-slate-500">
                    Expected units and PKR revenue at your current prices
                  </p>
                </div>
                <StatusBadge variant="online" label="AI Sales Forecast" />
              </div>

              <div className="max-h-72 overflow-y-auto">
                <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
                  <thead className="sticky top-0 bg-slate-50 text-[11px] uppercase tracking-wider text-slate-500">
                    <tr>
                      <th className="px-4 py-2.5 font-semibold">Date</th>
                      <th className="px-4 py-2.5 font-semibold">Expected Units</th>
                      <th className="px-4 py-2.5 font-semibold">Price (PKR)</th>
                      <th className="px-4 py-2.5 font-semibold">Est. Revenue</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 bg-white font-mono">
                    {futurePoints.map((pt) => (
                      <tr key={pt.forecast_date} className="hover:bg-slate-50/80">
                        <td className="px-4 py-2.5 text-slate-700">
                          {pt.forecast_date}
                        </td>
                        <td className="px-4 py-2.5 font-semibold text-brand-teal">
                          {pt.predicted_units.toLocaleString(undefined, {
                            maximumFractionDigits: 1,
                          })}
                        </td>
                        <td className="px-4 py-2.5 text-slate-600">
                          {pt.unit_price_used !== null
                            ? formatPKR(pt.unit_price_used)
                            : "—"}
                        </td>
                        <td className="px-4 py-2.5 font-semibold text-slate-900">
                          {pt.predicted_revenue !== null
                            ? formatPKR(pt.predicted_revenue)
                            : "—"}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </GlassCard>
          </div>
        </div>
      )}
    </div>
  );
}
