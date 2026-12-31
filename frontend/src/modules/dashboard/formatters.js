// The business table has no currency column yet, so the dashboard uses one
// fixed currency. Change this constant when a currency setting is added.
const LOCALE = "en-IN";
export const CURRENCY_CODE = "INR";
export const CURRENCY_SYMBOL = "₹";

export function formatCurrency(value) {
  if (value === null || value === undefined) return "—";
  return new Intl.NumberFormat(LOCALE, {
    style: "currency",
    currency: CURRENCY_CODE,
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(Number(value));
}

export function formatNumber(value) {
  if (value === null || value === undefined) return "—";
  return new Intl.NumberFormat(LOCALE).format(Number(value));
}

export function formatPercent(value) {
  if (value === null || value === undefined) return "—";
  return `${Number(value).toFixed(2)}%`;
}

export function formatChangePercent(value) {
  if (value === null || value === undefined) return "—";
  const sign = value > 0 ? "+" : "";
  return `${sign}${Number(value).toFixed(2)}%`;
}

const DATE_FORMAT = { day: "numeric", month: "short", year: "numeric" };

export function formatDateOnly(isoDate) {
  if (!isoDate) return "—";
  return new Date(`${isoDate}T00:00:00Z`).toLocaleDateString(undefined, {
    ...DATE_FORMAT,
    timeZone: "UTC",
  });
}

export function formatDateTime(value) {
  if (!value) return "—";
  return new Date(value).toLocaleString(undefined, {
    ...DATE_FORMAT,
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function formatRange(startDate, endDate) {
  if (!startDate || !endDate) return "—";
  if (startDate === endDate) return formatDateOnly(startDate);
  return `${formatDateOnly(startDate)} – ${formatDateOnly(endDate)}`;
}
