const VARIANT_STYLES = {
  online: "border-emerald-200 bg-emerald-50 text-emerald-700",
  offline: "border-rose-200 bg-rose-50 text-rose-700",
  pending: "border-amber-200 bg-amber-50 text-amber-700",
  neutral: "border-slate-200 bg-slate-100 text-slate-600",
};

const DOT_STYLES = {
  online: "bg-emerald-500",
  offline: "bg-rose-500",
  pending: "bg-amber-500",
  neutral: "bg-slate-400",
};

export default function StatusBadge({ variant = "neutral", label }) {
  const style = VARIANT_STYLES[variant] || VARIANT_STYLES.neutral;
  const dot = DOT_STYLES[variant] || DOT_STYLES.neutral;

  return (
    <span
      className={`inline-flex items-center gap-2 rounded-full border px-2.5 py-1 text-xs font-medium tracking-wide ${style}`}
    >
      <span className={`h-1.5 w-1.5 rounded-full ${dot}`} />
      {label}
    </span>
  );
}
