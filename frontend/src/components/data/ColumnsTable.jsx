import GlassCard from "../ui/GlassCard";

const TYPE_BADGES = {
  numeric: "border-blue-200 bg-blue-50 text-blue-700",
  date: "border-teal-200 bg-teal-50 text-teal-700",
  categorical: "border-violet-200 bg-violet-50 text-violet-700",
  boolean: "border-emerald-200 bg-emerald-50 text-emerald-700",
  unknown: "border-slate-200 bg-slate-100 text-slate-600",
};

function formatStat(val) {
  if (val === null || val === undefined) return "—";
  return Number(val).toLocaleString(undefined, { maximumFractionDigits: 2 });
}

export default function ColumnsTable({ columns = [] }) {
  return (
    <GlassCard className="overflow-hidden">
      <div className="flex items-center justify-between border-b border-slate-200 px-6 py-4">
        <div>
          <h3 className="text-sm font-semibold text-slate-900">
            Column Schema &amp; Numeric Diagnostics
          </h3>
          <p className="text-xs text-slate-500">
            Detected types, retail semantic roles, missingness, invalid entries,
            and summary statistics
          </p>
        </div>
        <span className="font-mono text-xs text-slate-500">
          {columns.length} columns
        </span>
      </div>

      <div className="overflow-x-auto">
        <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
          <thead className="bg-slate-50 text-[11px] uppercase tracking-wider text-slate-500">
            <tr>
              <th className="px-4 py-3 font-semibold">Column</th>
              <th className="px-4 py-3 font-semibold">Type</th>
              <th className="px-4 py-3 font-semibold">Semantic Role</th>
              <th className="px-4 py-3 font-semibold">Unique</th>
              <th className="px-4 py-3 font-semibold">Missing</th>
              <th className="px-4 py-3 font-semibold">Invalid</th>
              <th className="px-4 py-3 font-semibold">
                Numeric Stats (Min / Med / Mean / Max)
              </th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 bg-white">
            {columns.map((col) => {
              const typeBadge =
                TYPE_BADGES[col.inferred_type] || TYPE_BADGES.unknown;
              const invalidTotal =
                (col.invalid_numeric_count || 0) + (col.invalid_date_count || 0);
              const stats = col.stats_json;

              return (
                <tr
                  key={col.id || col.column_name}
                  className="hover:bg-slate-50/80"
                >
                  <td className="whitespace-nowrap px-4 py-3 font-mono font-medium text-slate-900">
                    {col.column_name}
                  </td>
                  <td className="whitespace-nowrap px-4 py-3">
                    <span
                      className={`inline-block rounded-md border px-2 py-0.5 font-mono text-[11px] ${typeBadge}`}
                    >
                      {col.inferred_type}
                    </span>
                  </td>
                  <td className="whitespace-nowrap px-4 py-3">
                    <span
                      className={`font-mono text-[11px] ${
                        col.semantic_role !== "other"
                          ? "font-semibold text-brand-teal"
                          : "text-slate-400"
                      }`}
                    >
                      {col.semantic_role}
                    </span>
                  </td>
                  <td className="whitespace-nowrap px-4 py-3 font-mono text-slate-700">
                    {col.unique_count.toLocaleString()}
                  </td>
                  <td className="whitespace-nowrap px-4 py-3 font-mono">
                    <span
                      className={
                        col.missing_count > 0
                          ? "font-semibold text-amber-600"
                          : "text-slate-500"
                      }
                    >
                      {col.missing_count.toLocaleString()} ({col.missing_pct}%)
                    </span>
                  </td>
                  <td className="whitespace-nowrap px-4 py-3 font-mono">
                    <span
                      className={
                        invalidTotal > 0 ? "font-semibold text-rose-600" : "text-slate-400"
                      }
                    >
                      {invalidTotal}
                    </span>
                  </td>
                  <td className="whitespace-nowrap px-4 py-3 font-mono text-[11px] text-slate-700">
                    {stats ? (
                      <span>
                        {formatStat(stats.min)} / {formatStat(stats.median)} /{" "}
                        {formatStat(stats.mean)} / {formatStat(stats.max)}
                      </span>
                    ) : (
                      <span className="text-slate-400">—</span>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </GlassCard>
  );
}
