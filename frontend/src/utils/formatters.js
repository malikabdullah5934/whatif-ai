/**
 * Shared PKR currency and plain-language formatting helpers.
 */

export function formatPKR(val, { decimals = 0 } = {}) {
  if (val === null || val === undefined || Number.isNaN(Number(val))) {
    return "Not Available";
  }
  const num = Number(val);
  return `PKR ${num.toLocaleString(undefined, {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  })}`;
}

export function formatPKRCompact(val) {
  if (val === null || val === undefined || Number.isNaN(Number(val))) {
    return "";
  }
  const num = Number(val);
  const abs = Math.abs(num);
  if (abs >= 1_000_000) {
    return `PKR ${(num / 1_000_000).toFixed(1)}M`;
  }
  if (abs >= 1_000) {
    return `PKR ${(num / 1_000).toFixed(1)}k`;
  }
  return `PKR ${num.toFixed(0)}`;
}

export function formatSignedPct(val, decimals = 1) {
  if (val === null || val === undefined || Number.isNaN(Number(val))) {
    return "—";
  }
  const num = Number(val);
  const prefix = num > 0 ? "+" : "";
  return `${prefix}${num.toFixed(decimals)}%`;
}

export const FRIENDLY_FEATURE_LABELS = {
  lag_1: "Yesterday's Sales",
  lag_7: "Last Week's Sales",
  rolling_mean_7: "7-Day Average Sales",
  rolling_std_7: "7-Day Sales Swings",
  unit_price: "Selling Price (PKR)",
  discount_rate: "Discount %",
  effective_price: "Final Price After Discount",
  price_change_pct: "Recent Price Change %",
  day_of_week: "Day of Week",
  is_weekend: "Weekend Effect",
  month: "Month of Year",
  day_of_month: "Day of Month",
};

export function getFriendlyFeatureLabel(featureKey) {
  return FRIENDLY_FEATURE_LABELS[featureKey] || featureKey;
}
