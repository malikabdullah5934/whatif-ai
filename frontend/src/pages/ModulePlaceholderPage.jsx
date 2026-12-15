import { Link } from "react-router-dom";
import { ArrowLeft, Layers } from "lucide-react";
import GlassCard from "../components/ui/GlassCard";
import StatusBadge from "../components/ui/StatusBadge";

export default function ModulePlaceholderPage({
  title,
  milestone,
  description,
  capabilities = [],
}) {
  return (
    <div className="space-y-6">
      <GlassCard accent="teal" className="p-6 sm:p-8">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-lg border border-emerald-200 bg-brand-mint">
              <Layers className="h-5 w-5 text-brand-teal" />
            </div>
            <div>
              <h2 className="text-xl font-semibold tracking-tight text-slate-900">
                {title}
              </h2>
              <p className="text-xs text-slate-500">
                Scheduled for {milestone}
              </p>
            </div>
          </div>

          <StatusBadge variant="pending" label={`Awaiting ${milestone}`} />
        </div>

        <p className="mt-5 max-w-2xl text-sm leading-relaxed text-slate-600">
          {description}
        </p>

        {capabilities.length > 0 && (
          <div className="mt-6">
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Planned Capabilities
            </p>
            <ul className="mt-3 grid grid-cols-1 gap-2.5 sm:grid-cols-2">
              {capabilities.map((item) => (
                <li
                  key={item}
                  className="rounded-lg border border-slate-200 bg-slate-50 px-3.5 py-2.5 text-xs text-slate-700"
                >
                  {item}
                </li>
              ))}
            </ul>
          </div>
        )}

        <div className="mt-6 border-t border-slate-200 pt-5">
          <Link
            to="/"
            className="inline-flex items-center gap-2 text-xs font-semibold text-brand-teal hover:underline"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Return to Home
          </Link>
        </div>
      </GlassCard>
    </div>
  );
}
