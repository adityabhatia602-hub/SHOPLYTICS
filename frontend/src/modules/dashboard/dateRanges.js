// Date presets use UTC calendar dates, the same convention as the backend.

export const DATE_PRESETS = [
  { id: "today", label: "Today" },
  { id: "last7", label: "Last 7 days" },
  { id: "last30", label: "Last 30 days" },
  { id: "thisMonth", label: "This month" },
  { id: "lastMonth", label: "Last month" },
];

export function toIsoDate(date) {
  return date.toISOString().slice(0, 10);
}

export function currentUtcDate() {
  return toIsoDate(new Date());
}

export function addDays(isoDate, days) {
  const date = new Date(`${isoDate}T00:00:00Z`);
  date.setUTCDate(date.getUTCDate() + days);
  return toIsoDate(date);
}

export function buildPresetRange(presetId, today = currentUtcDate()) {
  const [year, month] = today.split("-").map(Number);

  if (presetId === "today") {
    return { startDate: today, endDate: today };
  }
  if (presetId === "last7") {
    return { startDate: addDays(today, -6), endDate: today };
  }
  if (presetId === "thisMonth") {
    return {
      startDate: toIsoDate(new Date(Date.UTC(year, month - 1, 1))),
      endDate: today,
    };
  }
  if (presetId === "lastMonth") {
    return {
      startDate: toIsoDate(new Date(Date.UTC(year, month - 2, 1))),
      endDate: toIsoDate(new Date(Date.UTC(year, month - 1, 0))),
    };
  }
  // Default and "last30": today and the 29 days before it.
  return { startDate: addDays(today, -29), endDate: today };
}
