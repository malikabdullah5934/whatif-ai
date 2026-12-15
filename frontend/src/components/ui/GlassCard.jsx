const ACCENT_STYLES = {
  default: "border-slate-200",
  teal: "border-teal-200 ring-1 ring-teal-500/10",
  emerald: "border-emerald-200 ring-1 ring-emerald-500/10",
  blue: "border-teal-200 ring-1 ring-teal-500/10",
  cyan: "border-emerald-200 ring-1 ring-emerald-500/10",
  purple: "border-violet-200 ring-1 ring-violet-500/10",
};

export default function GlassCard({
  children,
  accent = "default",
  className = "",
}) {
  const accentClass = ACCENT_STYLES[accent] || ACCENT_STYLES.default;
  return (
    <div className={`glass-card ${accentClass} ${className}`}>{children}</div>
  );
}
