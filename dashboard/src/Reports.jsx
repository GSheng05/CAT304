import { useState } from "react";
import { Activity, CalendarDays, CircleCheck, Clock, Printer, ShieldAlert } from "lucide-react";
import { LoadState } from "./LoadState";
import { CategoryDonut, IncidentTrend, ReviewStack, SeverityBars } from "./ReportCharts";
import { count, firstReportDate, percent, periodLabel, reportDate, reportPeriod, useReport, useReportDate } from "./reportData";
import "./reports.css";

const presets = [["today", "Today"], ["7", "Last 7 days"], ["30", "Last 30 days"], ["custom", "Custom"]];

function ChartCard({ title, children, wide }) {
  return <section className={`card report-chart${wide ? " report-wide" : ""}`}>
    <div className="card-head"><h2>{title}</h2></div><div className="report-chart-body">{children}</div>
  </section>;
}

function Metrics({ report }) {
  const { total, high, reviewed } = report;
  const metrics = [
    ["Total incidents", count(total), Activity, ""],
    ["High severity", count(high), ShieldAlert, "urgent"],
    ["Awaiting review", count(total - reviewed), Clock, "attention"],
    ["Review completion", percent(reviewed, total), CircleCheck, "success"],
  ];
  return <dl className="report-metrics" aria-label="Report summary">
    {metrics.map(([name, value, Icon, tone]) => <div className="card report-metric" key={name}>
      <dt>{name}<span className={`metric-icon ${tone}`}><Icon size={20} aria-hidden="true" /></span></dt><dd>{value}</dd>
    </div>)}
  </dl>;
}

export default function Reports({ schoolId, version }) {
  const [selection, setSelection] = useState({ preset: "7" });
  const [customOpen, setCustomOpen] = useState(false);
  const [from, setFrom] = useState(""), [to, setTo] = useState("");
  const [validation, setValidation] = useState("");
  const [retry, setRetry] = useState(0);
  const today = useReportDate();
  const { start, end } = reportPeriod(selection, today);
  const { data, error } = useReport(selection, start, end, schoolId, version, retry);

  function choose(preset) {
    setValidation("");
    setCustomOpen(preset === "custom");
    if (preset !== "custom") {
      if (selection.preset !== preset) setSelection({ preset });
    } else if (!customOpen) {
      setFrom(reportDate(start));
      setTo(reportDate(end - 1));
    }
  }

  function apply(event) {
    event.preventDefault();
    if (!from || !to) return setValidation("Choose a start date and an end date.");
    if (from > to) return setValidation("The end date must be on or after the start date.");
    if (from < firstReportDate || to > today) return setValidation("Choose dates from 1 January 1970 through today.");
    setValidation("");
    if (selection.preset !== "custom" || from !== selection.from || to !== selection.to) {
      setSelection({ preset: "custom", from, to });
    }
  }

  return <div className="reports">
    <header className="report-header">
      <div className="page-heading"><h1>Reports</h1><p>Retained incident records and human review outcomes.</p></div>
      <button type="button" className="report-print" disabled={!data} onClick={() => window.print()}><Printer size={17} aria-hidden="true" />Print report</button>
    </header>
    <div className="report-filters">
      <div className="report-filter-row">
        <div className="report-presets" role="group" aria-label="Reporting date range">
          {presets.map(([key, name]) => <button type="button" key={key} onClick={() => choose(key)}
            aria-pressed={key === "custom" ? customOpen : !customOpen && key === selection.preset}>{name}</button>)}
        </div>
        <p className="report-period" aria-live="polite"><CalendarDays size={16} aria-hidden="true" />
          <span>{periodLabel(start, end)} <span className="report-timezone">· UTC{selection.preset === "today" && " · so far"}</span></span>
        </p>
        <p className="report-print-school">ClassGuard · School {schoolId}</p>
      </div>
      {customOpen && <form className="report-custom" onSubmit={apply} noValidate>
        <label>Start date<input type="date" min={firstReportDate} max={today} value={from} required
          aria-invalid={Boolean(validation)} aria-describedby={validation ? "report-validation" : undefined}
          onChange={(e) => { setFrom(e.target.value); setValidation(""); }} /></label>
        <label>End date<input type="date" min={firstReportDate} max={today} value={to} required
          aria-invalid={Boolean(validation)} aria-describedby={validation ? "report-validation" : undefined}
          onChange={(e) => { setTo(e.target.value); setValidation(""); }} /></label>
        <button className="primary" type="submit">Apply</button>
        {validation && <p id="report-validation" role="alert">{validation}</p>}
      </form>}
    </div>
    {error ? <div className="card report-state" role="alert"><p>Report data is unavailable for this period.</p>
      <button type="button" onClick={() => setRetry((n) => n + 1)}>Retry</button></div> : !data ?
      <div className="card report-state"><LoadState><p role="status">Loading report…</p></LoadState></div> : <>
        <Metrics report={data} />
        {data.total === 0 && <p className="report-empty" role="status">No retained incidents in this period.</p>}
        <div className="report-charts">
          <ChartCard title="Incident trends" wide><IncidentTrend points={data.points} hours={data.hours} step={data.step} /></ChartCard>
          <ChartCard title="Category distribution"><CategoryDonut items={data.categories} total={data.total} /></ChartCard>
          <ChartCard title="Severity distribution"><SeverityBars items={data.severity} high={data.high} total={data.total} /></ChartCard>
          <ChartCard title="Review outcomes" wide><ReviewStack items={data.outcomes} reviewed={data.reviewed} total={data.total} /></ChartCard>
        </div>
        <p className="report-note">Counts reflect retained records. Review outcomes describe staff decisions. Monitoring coverage is unavailable in this report.</p>
      </>}
  </div>;
}
