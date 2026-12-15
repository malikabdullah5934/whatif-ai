import { ChevronLeft, ChevronRight } from "lucide-react";
import GlassCard from "../ui/GlassCard";

export default function DatasetPreviewTable({
  preview,
  loading,
  onPageChange,
}) {
  if (!preview && !loading) return null;

  const columns = preview?.columns || [];
  const rows = preview?.rows || [];
  const totalRows = preview?.total_rows || 0;
  const limit = preview?.limit || 25;
  const offset = preview?.offset || 0;

  const startRow = totalRows === 0 ? 0 : offset + 1;
  const endRow = Math.min(offset + rows.length, totalRows);
  const canPrev = offset > 0;
  const canNext = offset + limit < totalRows;

  return (
    <GlassCard className="overflow-hidden">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 px-6 py-4">
        <div>
          <h3 className="text-sm font-semibold text-slate-900">
            Raw Dataset Preview
          </h3>
          <p className="text-xs text-slate-500">
            Exact unedited source rows. Missing cells are explicitly marked{" "}
            <code className="rounded bg-amber-50 px-1 py-0.5 font-mono text-[10px] text-amber-700">
              NULL
            </code>
            .
          </p>
        </div>

        <div className="flex items-center gap-3">
          <span className="font-mono text-xs text-slate-500">
            Showing {startRow}–{endRow} of {totalRows.toLocaleString()}
          </span>
          <div className="flex items-center gap-1.5">
            <button
              type="button"
              disabled={!canPrev || loading}
              onClick={() => onPageChange(Math.max(0, offset - limit))}
              className="rounded-lg border border-slate-200 bg-white p-1.5 text-slate-600 transition-colors hover:border-brand-teal hover:text-slate-900 disabled:cursor-not-allowed disabled:opacity-40"
              aria-label="Previous page"
            >
              <ChevronLeft className="h-4 w-4" />
            </button>
            <button
              type="button"
              disabled={!canNext || loading}
              onClick={() => onPageChange(offset + limit)}
              className="rounded-lg border border-slate-200 bg-white p-1.5 text-slate-600 transition-colors hover:border-brand-teal hover:text-slate-900 disabled:cursor-not-allowed disabled:opacity-40"
              aria-label="Next page"
            >
              <ChevronRight className="h-4 w-4" />
            </button>
          </div>
        </div>
      </div>

      {loading ? (
        <div className="px-6 py-10 text-center text-xs text-slate-500">
          Loading preview rows...
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
            <thead className="bg-slate-50 text-[11px] uppercase tracking-wider text-slate-500">
              <tr>
                <th className="px-4 py-3 font-semibold">#</th>
                <th className="px-4 py-3 font-semibold">Flags</th>
                {columns.map((col) => (
                  <th key={col} className="whitespace-nowrap px-4 py-3 font-semibold">
                    {col}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 bg-white">
              {rows.map((row) => (
                <tr key={row.row_number} className="hover:bg-slate-50/80">
                  <td className="whitespace-nowrap px-4 py-2.5 font-mono text-slate-400">
                    {row.row_number}
                  </td>
                  <td className="whitespace-nowrap px-4 py-2.5">
                    <div className="flex items-center gap-1">
                      {row.is_duplicate && (
                        <span className="rounded border border-amber-200 bg-amber-50 px-1.5 py-0.5 font-mono text-[10px] text-amber-700">
                          DUP
                        </span>
                      )}
                      {row.has_validation_issue && (
                        <span className="rounded border border-rose-200 bg-rose-50 px-1.5 py-0.5 font-mono text-[10px] text-rose-700">
                          ISSUE
                        </span>
                      )}
                      {!row.is_duplicate && !row.has_validation_issue && (
                        <span className="font-mono text-[10px] text-emerald-600">
                          OK
                        </span>
                      )}
                    </div>
                  </td>
                  {columns.map((col) => {
                    const val = row.data?.[col];
                    const isNull = val === null || val === undefined || val === "";
                    return (
                      <td
                        key={`${row.row_number}-${col}`}
                        className="max-w-[220px] truncate whitespace-nowrap px-4 py-2.5 font-mono text-slate-700"
                        title={isNull ? "NULL" : String(val)}
                      >
                        {isNull ? (
                          <span className="rounded border border-amber-200 bg-amber-50 px-1.5 py-0.5 text-[10px] text-amber-700">
                            NULL
                          </span>
                        ) : (
                          String(val)
                        )}
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </GlassCard>
  );
}
