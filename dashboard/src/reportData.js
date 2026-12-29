import { useEffect, useState } from "react";
import { api } from "./api";
import { outcomeName, query, resolved } from "./data";

const hour = 3600;
const day = 24 * hour;
const reportOffset = 8 * hour;
export const reportTimezone = "Etc/GMT-8";
export const reportTimezoneLabel = "MYT (UTC+8)";
const countFormat = new Intl.NumberFormat("en");
const percentFormat = new Intl.NumberFormat("en", { maximumFractionDigits: 1, style: "percent" });
const fullDate = new Intl.DateTimeFormat("en", { month: "short", day: "numeric", year: "numeric", timeZone: reportTimezone });

export const count = (n) => countFormat.format(n);
export const percent = (n, total) => total ? percentFormat.format(n / total) : "—";
export const firstReportDate = "1970-01-01";
export const reportDate = (seconds) => new Date((seconds + reportOffset) * 1000).toISOString().slice(0, 10);

export function periodLabel(start, end) {
  return fullDate.formatRange(start * 1000, (end - 1) * 1000);
}

export function useReportDate() {
  const [today, setToday] = useState(() => reportDate(Date.now() / 1000));
  useEffect(() => {
    const timer = setInterval(() => setToday(reportDate(Date.now() / 1000)), 10000);
    return () => clearInterval(timer);
  }, []);
  return today;
}

// Keep query bounds in Unix seconds and align calendar days to Malaysia time.
export function reportPeriod(selection, today) {
  const midnight = (date) => Date.parse(`${date}T00:00:00Z`) / 1000 - reportOffset;
  if (selection.preset === "custom") {
    return { start: midnight(selection.from), end: midnight(selection.to) + day };
  }
  const last = midnight(today);
  const days = selection.preset === "today" ? 1 : Number(selection.preset);
  return { start: last - (days - 1) * day, end: last + day };
}

function aggregate(start, end) {
  return api(`analytics?${query({ start: Math.max(0, start), end, day_offset_minutes: reportOffset / 60 })}`).then(({ groups }) => {
    if (!Array.isArray(groups)) throw new Error("Report counts unavailable");
    return groups;
  });
}

const addCount = (map, name, count) => map.set(name, (map.get(name) ?? 0) + count);
const label = (key) => key.replace(/[_-]+/g, " ").replace(/^./, (letter) => letter.toUpperCase());
const categoryColors = ["#2b6b53", "#708d80", "#b47e42", "#58788c", "#947499", "#8b704f", "#597e9b", "#986d70"];
const severityColors = { high: "#aa574f", review: "#bd8736" };
const outcomeColors = { real: "#28694f", harmless: "#788d83", pending: "#bd8736", unsure: "#607d95" };

function summarise(rows, points, hours, step) {
  const categories = new Map(), severity = new Map([["high", 0], ["review", 0]]);
  const outcomes = new Map([["real", 0], ["harmless", 0], ["pending", 0]]);
  let total = 0, reviewed = 0;
  for (const row of rows) {
    const n = Number(row.n);
    total += n;
    if (resolved(row.outcome)) reviewed += n;
    addCount(categories, row.category, n);
    addCount(severity, row.level, n);
    addCount(outcomes, row.outcome, n);
  }
  const categoryEntries = [...categories].sort(([a, n], [b, m]) => m - n || a.localeCompare(b));
  return {
    total, reviewed, high: severity.get("high"), points, hours, step,
    categories: categoryEntries.map(([name, n], i) => ({ name, n, color: categoryColors[i % categoryColors.length] })),
    severity: [...severity].map(([key, n]) => ({ name: label(key), n, color: severityColors[key] ?? "#708d80" })),
    outcomes: [...outcomes].map(([key, n]) => ({ name: outcomeName[key] ?? label(key), n, color: outcomeColors[key] ?? "#667c8d" })),
  };
}

async function loadReport(start, end, hourly, active) {
  const cutoff = hourly ? Math.min(end, Date.now() / 1000) : end;
  const rows = cutoff > start ? await aggregate(start, cutoff) : [];
  if (!active()) return;
  if (!hourly) {
    const days = (end - start) / day;
    const step = days <= 62 ? day : Math.ceil(days / 434) * 7 * day;
    const points = Array.from({ length: Math.ceil((end - start) / step) }, (_, i) => ({
      from: start + i * step, to: Math.min(end, start + (i + 1) * step), n: 0,
    }));
    for (const { day: timestamp, n } of rows) {
      const elapsed = timestamp - start;
      if (elapsed < 0 || timestamp >= end || elapsed % day !== 0) {
        throw new Error("Report days do not match the selected timezone");
      }
      points[Math.floor(elapsed / step)].n += Number(n);
    }
    return summarise(rows, points, false, step / day);
  }

  const points = Array.from({ length: 24 }, (_, i) => {
    const from = start + i * hour;
    return { from, to: from + hour, n: from < cutoff ? 0 : null };
  });
  if (!rows.length) return summarise(rows, points, true, 1);

  // The API filters precise timestamp bounds and aggregates by day.
  // Use bounded hourly reads and derive every chart and KPI from those same groups.
  const hourlyRows = [];
  const elapsed = points.filter(({ n }) => n !== null);
  for (let i = 0; i < elapsed.length && active(); i += 4) {
    await Promise.all(elapsed.slice(i, i + 4).map(async (point) => {
      const groups = await aggregate(point.from, Math.min(point.to, cutoff));
      point.n = groups.reduce((total, group) => total + Number(group.n), 0);
      hourlyRows.push(...groups);
    }));
  }
  if (active()) return summarise(hourlyRows, points, true, 1);
}

export function useReport(selection, start, end, schoolId, version, retry) {
  const [result, setResult] = useState(null);
  const hourly = selection.preset === "today";
  useEffect(() => {
    let current = true;
    // Wait one microtask so a superseded effect can release its initial request.
    Promise.resolve().then(async () => {
      if (!current) return;
      try {
        const data = await loadReport(start, end, hourly, () => current);
        if (current) setResult({ selection, start, end, schoolId, retry, data });
      } catch {
        if (current) setResult({ selection, start, end, schoolId, retry, error: true });
      }
    });
    return () => { current = false; };
  }, [selection, start, end, schoolId, hourly, version, retry]);
  if (result?.selection === selection && result.start === start && result.end === end &&
      result.schoolId === schoolId && result.retry === retry) return result;
  return {};
}
