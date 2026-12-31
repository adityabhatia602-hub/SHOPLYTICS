import { useEffect, useState } from "react";
import { DATE_PRESETS, buildPresetRange } from "../dateRanges";
import { formatRange } from "../formatters";

export default function DateRangeFilter({ range, onChange }) {
  const [customOpen, setCustomOpen] = useState(range.preset === "custom");
  const [customStart, setCustomStart] = useState(range.startDate);
  const [customEnd, setCustomEnd] = useState(range.endDate);
  const [error, setError] = useState("");

  useEffect(() => {
    if (range.preset === "custom") {
      setCustomStart(range.startDate);
      setCustomEnd(range.endDate);
    }
  }, [range.preset, range.startDate, range.endDate]);

  function handlePresetClick(presetId) {
    setError("");
    if (presetId === "custom") {
      setCustomStart(range.startDate);
      setCustomEnd(range.endDate);
      setCustomOpen(true);
      return;
    }
    setCustomOpen(false);
    onChange({ preset: presetId, ...buildPresetRange(presetId) });
  }

  function handleCustomApply(event) {
    event.preventDefault();
    if (!customStart || !customEnd) {
      setError("Choose a start date and an end date.");
      return;
    }
    if (customStart > customEnd) {
      setError("The start date must be on or before the end date.");
      return;
    }
    setError("");
    onChange({ preset: "custom", startDate: customStart, endDate: customEnd });
  }

  const buttonClass = (isActive) =>
    `rounded-xl px-3 py-2 text-xs font-semibold transition ${
      isActive
        ? "bg-brand text-white shadow-sm shadow-brand/20"
        : "border border-line bg-white text-ink-soft hover:border-brand/40 hover:bg-brand-soft/40"
    }`;

  return (
    <section className="rounded-3xl border border-line bg-card p-5 sm:p-6">
      <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
        <div>
          <h3 className="font-display text-lg font-semibold text-ink">Date range</h3>
          <p className="mt-1 flex flex-wrap items-center gap-2 text-sm text-muted">
            <span>{formatRange(range.startDate, range.endDate)}</span>
            <span className="rounded-full bg-paper px-2 py-0.5 text-[10px] font-bold tracking-wider text-muted uppercase ring-1 ring-line">
              UTC
            </span>
          </p>
        </div>

        <div className="flex flex-wrap gap-1.5" role="group" aria-label="Choose date range">
          {DATE_PRESETS.map((preset) => (
            <button
              key={preset.id}
              type="button"
              aria-pressed={range.preset === preset.id}
              onClick={() => handlePresetClick(preset.id)}
              className={buttonClass(range.preset === preset.id)}
            >
              {preset.label}
            </button>
          ))}
          <button
            type="button"
            aria-pressed={range.preset === "custom"}
            onClick={() => handlePresetClick("custom")}
            className={buttonClass(range.preset === "custom")}
          >
            Custom
          </button>
        </div>
      </div>

      {(customOpen || range.preset === "custom") && (
        <form
          onSubmit={handleCustomApply}
          className="mt-4 flex flex-col gap-3 border-t border-line/70 pt-4 sm:flex-row sm:flex-wrap sm:items-end"
        >
          <div>
            <label htmlFor="dashboard-start-date" className="field-label">
              From
            </label>
            <input
              id="dashboard-start-date"
              type="date"
              value={customStart}
              max={customEnd || undefined}
              onChange={(event) => setCustomStart(event.target.value)}
              className="field-input sm:w-44"
            />
          </div>
          <div>
            <label htmlFor="dashboard-end-date" className="field-label">
              To
            </label>
            <input
              id="dashboard-end-date"
              type="date"
              value={customEnd}
              min={customStart || undefined}
              onChange={(event) => setCustomEnd(event.target.value)}
              className="field-input sm:w-44"
            />
          </div>
          <button type="submit" className="btn-primary w-auto px-5">
            Apply
          </button>
          {error && (
            <p role="alert" className="text-xs font-semibold text-danger sm:pb-2.5">
              {error}
            </p>
          )}
        </form>
      )}

      <p className="mt-3 text-[11px] text-muted">
        All dates use UTC calendar days. Day boundaries are 00:00 UTC.
      </p>
    </section>
  );
}
