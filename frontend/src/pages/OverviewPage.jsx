import { useEffect, useState } from "react";
import { Link, useOutletContext } from "react-router-dom";
import {
  ArrowRight,
  CheckCircle2,
  Circle,
  Cpu,
  Database,
  History,
  ShieldCheck,
  SlidersHorizontal,
  Sparkles,
  TrendingUp,
} from "lucide-react";
import GlassCard from "../components/ui/GlassCard";
import StatusBadge from "../components/ui/StatusBadge";
import { listDatasets } from "../services/datasetService";
import { listForecastRuns } from "../services/forecastService";
import { listSimulations } from "../services/simulationService";
import { listOptimizations } from "../services/optimizerService";

export default function OverviewPage() {
  const { healthState, onRefreshHealth } = useOutletContext();
  const isOnline = healthState.status === "online";
  const dbConnected = Boolean(healthState.data?.database_connected);
  const [stats, setStats] = useState({
    loading: true,
    datasetCount: 0,
    latestDataset: null,
    modelRunCount: 0,
    latestRun: null,
    simulationCount: 0,
    latestSimulation: null,
    optimizationCount: 0,
  });

  useEffect(() => {
    if (!isOnline || !dbConnected) {
      setStats({
        loading: false,
        datasetCount: 0,
        latestDataset: null,
        modelRunCount: 0,
        latestRun: null,
        simulationCount: 0,
        latestSimulation: null,
        optimizationCount: 0,
      });
      return;
    }
    let cancelled = false;
    Promise.all([
      listDatasets({ limit: 1, offset: 0 }),
      listForecastRuns({ limit: 1, offset: 0 }),
      listSimulations({ limit: 1, offset: 0 }),
      listOptimizations({ limit: 1, offset: 0 }),
    ])
      .then(([dsRes, runRes, simRes, optRes]) => {
        if (!cancelled) {
          setStats({
            loading: false,
            datasetCount: dsRes.total || 0,
            latestDataset: dsRes.items?.[0] || null,
            modelRunCount: runRes.total || 0,
            latestRun: runRes.items?.[0] || null,
            simulationCount: simRes.total || 0,
            latestSimulation: simRes.items?.[0] || null,
            optimizationCount: optRes.total || 0,
          });
        }
      })
      .catch(() => {
        if (!cancelled) {
          setStats((prev) => ({ ...prev, loading: false }));
        }
      });
    return () => {
      cancelled = true;
    };
  }, [isOnline, dbConnected]);

  const steps = [
    {
      num: 1,
      title: "Upload Sales Data",
      desc: "Import your past CSV or Excel sales file.",
      done: stats.datasetCount > 0,
      to: "/data",
      cta: stats.datasetCount > 0 ? "Manage Files" : "Upload File",
    },
    {
      num: 2,
      title: "Build Sales Forecast",
      desc: "Let AI learn your sales patterns.",
      done: stats.modelRunCount > 0,
      to: "/forecast",
      cta: stats.modelRunCount > 0 ? "View Forecast" : "Create Forecast",
    },
    {
      num: 3,
      title: "Test Price & Promos",
      desc: "Try price changes or discounts safely.",
      done: stats.simulationCount > 0,
      to: "/simulator",
      cta: stats.simulationCount > 0 ? "Run Another" : "Try Simulator",
    },
    {
      num: 4,
      title: "Find Best Price",
      desc: "Get the most profitable price automatically.",
      done: stats.optimizationCount > 0,
      to: "/optimizer",
      cta: stats.optimizationCount > 0 ? "Open Finder" : "Find Best Price",
    },
  ];

  const completedSteps = steps.filter((s) => s.done).length;
  const nextStep = steps.find((s) => !s.done) || steps[2];

  return (
    <div className="space-y-6">
      {/* Welcome Banner */}
      <GlassCard accent="teal" className="p-6">
        <div className="flex flex-col justify-between gap-4 md:flex-row md:items-center">
          <div className="space-y-2">
            <div className="flex flex-wrap items-center gap-2.5">
              <span className="rounded-md border border-emerald-200 bg-brand-mint px-2.5 py-0.5 font-mono text-[11px] font-semibold uppercase tracking-wider text-brand-emerald">
                WhatIf AI · PKR Edition
              </span>
              <StatusBadge
                variant={isOnline ? "online" : "offline"}
                label={isOnline ? "System Ready" : "Server Offline"}
              />
            </div>
            <h2 className="text-2xl font-semibold tracking-tight text-slate-900">
              Test Your Pricing &amp; Sales Decisions Before You Launch
            </h2>
            <p className="max-w-2xl text-sm leading-relaxed text-slate-600">
              Upload your sales history, see your future sales forecast, test
              &ldquo;what if&rdquo; price or discount ideas in PKR, and discover
              the safest, most profitable pricing plan for your business.
            </p>
          </div>

          <div className="flex shrink-0 flex-wrap items-center gap-3">
            <Link
              to={nextStep.to}
              className="inline-flex items-center gap-2 rounded-lg bg-brand-teal px-5 py-2.5 text-sm font-semibold text-white shadow-sm transition-colors hover:bg-brand-teal-hover"
            >
              <span>
                {completedSteps < 4
                  ? `Next: ${nextStep.title}`
                  : "Open Price Simulator"}
              </span>
              <ArrowRight className="h-4 w-4" />
            </Link>
            {!isOnline && (
              <button
                type="button"
                onClick={onRefreshHealth}
                className="rounded-lg border border-slate-200 bg-white px-4 py-2.5 text-sm font-medium text-slate-700 transition-colors hover:border-brand-teal hover:bg-slate-50 hover:text-slate-900"
              >
                Retry Connection
              </button>
            )}
          </div>
        </div>
      </GlassCard>

      {/* 4-Step Guided Progress Bar */}
      <GlassCard className="p-6">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="text-sm font-semibold text-slate-900">
              How to Use WhatIf AI (4 Simple Steps)
            </h3>
            <p className="text-xs text-slate-500">
              {completedSteps} of 4 steps completed in your workspace
            </p>
          </div>
          <span className="font-mono text-xs font-semibold text-brand-teal">
            {Math.round((completedSteps / 4) * 100)}% Complete
          </span>
        </div>

        <div className="mt-3 h-2 w-full overflow-hidden rounded-full bg-slate-100">
          <div
            className="h-full rounded-full bg-brand-teal transition-all duration-300"
            style={{ width: `${Math.max(8, (completedSteps / 4) * 100)}%` }}
          />
        </div>

        <div className="mt-5 grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-4">
          {steps.map((step) => {
            const isNext = step.num === nextStep.num && !step.done;
            return (
              <Link
                key={step.num}
                to={step.to}
                className={`group flex flex-col justify-between rounded-xl border p-4 transition-all ${
                  step.done
                    ? "border-emerald-200 bg-brand-mint/70 hover:border-emerald-300"
                    : isNext
                    ? "border-teal-300 bg-teal-50/50 ring-1 ring-teal-500/20"
                    : "border-slate-200 bg-slate-50/60 hover:border-slate-300 hover:bg-white"
                }`}
              >
                <div>
                  <div className="flex items-center justify-between">
                    <span className="font-mono text-[11px] font-semibold text-brand-teal">
                      STEP {step.num}
                    </span>
                    {step.done ? (
                      <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                    ) : (
                      <Circle className="h-4 w-4 text-slate-300" />
                    )}
                  </div>
                  <h4 className="mt-2 text-sm font-semibold text-slate-900 group-hover:text-brand-teal">
                    {step.title}
                  </h4>
                  <p className="mt-1 text-xs leading-relaxed text-slate-600">
                    {step.desc}
                  </p>
                </div>
                <span className="mt-3 inline-flex items-center gap-1 text-xs font-semibold text-brand-teal">
                  {step.cta}
                  <ArrowRight className="h-3 w-3" />
                </span>
              </Link>
            );
          })}
        </div>
      </GlassCard>

      {/* Live Workspace Summary Cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <GlassCard
          accent={stats.datasetCount > 0 ? "teal" : "default"}
          className="p-5"
        >
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium uppercase tracking-wider text-slate-500">
              Sales Files Uploaded
            </span>
            <Database className="h-4 w-4 text-brand-teal" />
          </div>
          <p className="mt-3 font-mono text-2xl font-semibold text-slate-900">
            {stats.loading ? "..." : stats.datasetCount}
          </p>
          <p className="mt-1 truncate text-xs text-slate-500">
            {stats.latestDataset
              ? `Latest: ${stats.latestDataset.name}`
              : "Upload CSV or Excel to begin"}
          </p>
        </GlassCard>

        <GlassCard
          accent={stats.modelRunCount > 0 ? "emerald" : "default"}
          className="p-5"
        >
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium uppercase tracking-wider text-slate-500">
              Sales Forecasts Built
            </span>
            <Cpu className="h-4 w-4 text-blue-600" />
          </div>
          <p className="mt-3 font-mono text-2xl font-semibold text-slate-900">
            {stats.loading ? "..." : stats.modelRunCount}
          </p>
          <p className="mt-1 truncate text-xs text-slate-500">
            {stats.latestRun
              ? `Avg daily error: ±${stats.latestRun.mae.toFixed(1)} units`
              : "Predict future sales first"}
          </p>
        </GlassCard>

        <GlassCard
          accent={stats.simulationCount > 0 ? "teal" : "default"}
          className="p-5"
        >
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium uppercase tracking-wider text-slate-500">
              Scenarios Tested
            </span>
            <ShieldCheck className="h-4 w-4 text-amber-600" />
          </div>
          <p className="mt-3 font-mono text-2xl font-semibold text-slate-900">
            {stats.loading ? "..." : stats.simulationCount}
          </p>
          <p className="mt-1 truncate text-xs text-slate-500">
            {stats.latestSimulation
              ? `Latest: ${stats.latestSimulation.name}`
              : "Test price & discount ideas"}
          </p>
        </GlassCard>

        <GlassCard
          accent={stats.optimizationCount > 0 ? "emerald" : "default"}
          className="p-5"
        >
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium uppercase tracking-wider text-slate-500">
              Best Prices Found
            </span>
            <Sparkles className="h-4 w-4 text-emerald-600" />
          </div>
          <p className="mt-3 font-mono text-2xl font-semibold text-slate-900">
            {stats.loading ? "..." : stats.optimizationCount}
          </p>
          <p className="mt-1 text-xs text-slate-500">
            Profit &amp; sales-maximizing plans
          </p>
        </GlassCard>
      </div>

      {/* All Tools Quick Grid */}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-3 lg:grid-cols-5">
        <Link to="/data" className="group block">
          <GlassCard className="glass-card-interactive h-full p-5">
            <Database className="h-5 w-5 text-brand-teal" />
            <h4 className="mt-3 text-sm font-semibold text-slate-900 group-hover:text-brand-teal">
              Upload Sales Data
            </h4>
            <p className="mt-1 text-xs leading-relaxed text-slate-600">
              Drop your CSV or Excel file and check for missing values.
            </p>
          </GlassCard>
        </Link>

        <Link to="/forecast" className="group block">
          <GlassCard className="glass-card-interactive h-full p-5">
            <TrendingUp className="h-5 w-5 text-blue-600" />
            <h4 className="mt-3 text-sm font-semibold text-slate-900 group-hover:text-brand-teal">
              Sales Forecast
            </h4>
            <p className="mt-1 text-xs leading-relaxed text-slate-600">
              See expected daily sales and revenue in PKR for 7–90 days.
            </p>
          </GlassCard>
        </Link>

        <Link to="/simulator" className="group block">
          <GlassCard className="glass-card-interactive h-full p-5">
            <SlidersHorizontal className="h-5 w-5 text-brand-teal" />
            <h4 className="mt-3 text-sm font-semibold text-slate-900 group-hover:text-brand-teal">
              Price &amp; Promo Simulator
            </h4>
            <p className="mt-1 text-xs leading-relaxed text-slate-600">
              Slide price or discount % to preview sales and profit impact.
            </p>
          </GlassCard>
        </Link>

        <Link to="/optimizer" className="group block">
          <GlassCard className="glass-card-interactive h-full p-5">
            <Sparkles className="h-5 w-5 text-violet-600" />
            <h4 className="mt-3 text-sm font-semibold text-slate-900 group-hover:text-brand-teal">
              Best Price Finder
            </h4>
            <p className="mt-1 text-xs leading-relaxed text-slate-600">
              Automatically pick the best price while protecting profit margin.
            </p>
          </GlassCard>
        </Link>

        <Link to="/history" className="group block">
          <GlassCard className="glass-card-interactive h-full p-5">
            <History className="h-5 w-5 text-emerald-600" />
            <h4 className="mt-3 text-sm font-semibold text-slate-900 group-hover:text-brand-teal">
              Saved Plans &amp; Reports
            </h4>
            <p className="mt-1 text-xs leading-relaxed text-slate-600">
              Compare saved scenarios and download CSV/JSON reports.
            </p>
          </GlassCard>
        </Link>
      </div>
    </div>
  );
}
