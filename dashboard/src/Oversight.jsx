import { useState } from "react";
import { Activity, ClipboardList, Clock3, School, ShieldAlert } from "lucide-react";
import Empty from "./Empty";
import { LoadState } from "./LoadState";
import { outcomeName, resolved, useResource, when } from "./data";
import { ChartCard, ReviewStack, SeverityBars } from "./ReportCharts";

// Server-limited: no recordings, words or staff names ever reach this page.
const periods = [[7, "Last 7 days"], [30, "Last 30 days"], [90, "Last 90 days"]];
const add = (schools, key) => schools.reduce((n, s) => n + s[key], 0);
function duration(seconds) {
  if (seconds == null) return "No responses yet";
  const s = Math.max(0, Math.round(seconds));
  if (s < 60) return s + " sec";
  if (s < 3600) return Math.floor(s / 60) + " min " + (s % 60) + " sec";
  return Math.floor(s / 3600) + " hr " + Math.floor((s % 3600) / 60) + " min";
}

export function OversightSummary({ version, days = 30 }) {
  const { data, error } = useResource("platform/alerts?days=" + days, version);
  if (error || !data) return <LoadState error={error} />;
  return <Totals schools={data.schools} />;
}

function Totals({ schools }) {
  return (
    <div className="metrics">
      {[
        [ClipboardList, "Alerts", add(schools, "total"), ""],
        [ShieldAlert, "High priority", add(schools, "high"), "urgent"],
        [Activity, "Not reviewed yet", add(schools, "unreviewed"), "attention"],
        [School, "Schools with alerts", schools.filter((s) => s.total).length, ""],
      ].map(([Icon, label, value, tone]) => (
        <div className="metric" key={label}>
          <span className={"metric-icon " + tone}><Icon size={21} /></span>
          <span>{label}</span>
          <strong>{value}</strong>
        </div>
      ))}
    </div>
  );
}

export default function Oversight({ version, detail, navigate }) {
  const [days, setDays] = useState(30), [offset, setOffset] = useState(0);
  const period = (
    <div className="directory">
      <select aria-label="Period" value={days} onChange={(e) => { setDays(Number(e.target.value)); setOffset(0); }}>
        {periods.map(([n, label]) => <option key={n} value={n}>{label}</option>)}
      </select>
      <p className="muted">Recordings, words heard and staff names stay with each school. Alerts a school has deleted, or that have expired, are not counted.</p>
    </div>
  );
  return detail
    ? <SchoolAlerts id={detail} {...{ version, days, period, offset, setOffset, navigate }} />
    : <Schools {...{ version, days, period, navigate }} />;
}

function Schools({ version, days, period, navigate }) {
  const { data, error } = useResource("platform/alerts?days=" + days, version);
  return (
    <>
      {period}
      {error || !data ? <LoadState error={error} /> : (
        <>
          <Totals schools={data.schools} />
          {data.schools.length > 0 && <PlatformCharts schools={data.schools} />}
          {data.schools.length ? data.schools.map((s) => (
            <div className="record" key={s.id}>
              <School size={19} />
              <strong className="identity-block">
                {s.name}
                <small>{s.latest == null ? "No alerts in this period" : "Latest alert · " + when(s.latest)}</small>
              </strong>
              <span>{s.total} alerts · {s.high} high priority · {s.unreviewed} not reviewed</span>
              <span><Clock3 size={14} /> {s.responded ? "Typical response · " + duration(s.response_seconds) : duration(null)}</span>
              {s.status !== "active" && <span className={"state " + s.status}>{s.status}</span>}
              <button aria-label={"View alerts for " + s.name} onClick={() => navigate("alerts", s.id)}>View alerts</button>
            </div>
          )) : <Empty icon={School} title="No approved schools yet">Schools appear here after you approve them.</Empty>}
        </>
      )}
    </>
  );
}

function PlatformCharts({ schools }) {
  const total = add(schools, "total"), high = add(schools, "high"), pending = add(schools, "unreviewed");
  const reviewed = total - pending;
  return <div className="operator-report report-charts">
    <ChartCard title="Severity distribution">
      <SeverityBars total={total} high={high} items={[
        { name: "High priority", n: high, color: "#aa574f" },
        { name: "Review", n: total - high, color: "#bd8736" },
      ]} />
    </ChartCard>
    <ChartCard title="Review status">
      <ReviewStack total={total} reviewed={reviewed} noun="alerts" items={[
        { name: "Reviewed", n: reviewed, color: "#28694f" },
        { name: "Awaiting review", n: pending, color: "#bd8736" },
      ]} />
    </ChartCard>
  </div>;
}

function SchoolAlerts({ id, version, days, period, offset, setOffset, navigate }) {
  const size = 25;
  const { data, error } = useResource(`platform/alerts/${id}?days=${days}&limit=${size}&offset=${offset}`, version);
  return (
    <>
      <button onClick={() => navigate("alerts")}>All schools</button>
      {period}
      {error === 404 ? <p role="alert">This school is unavailable.</p> : error || !data ? <LoadState error={error} /> : (
        <>
          <h2>{data.school.name}</h2>
          <p>{data.total} alerts · Opening this page is recorded in the school's audit log.</p>
          {data.alerts.length ? data.alerts.map((n) => (
            <div className="record" key={n.id}>
              <span className={"pill " + (n.level === "high" ? "urgent" : "attention")}>{n.level === "high" ? "High priority" : "Review"}</span>
              <strong className="identity-block">
                {n.category}
                <small>{when(n.happened_at)} · {n.room ? n.building + " / " + n.room : "Room not recorded"}</small>
              </strong>
              <span>{n.response_seconds == null ? "No response recorded" : "Responded in " + duration(n.response_seconds)}</span>
              <span className={"pill " + (resolved(n.outcome) ? "success" : "attention")}>{outcomeName[n.outcome || "pending"]}</span>
            </div>
          )) : <Empty icon={ClipboardList} title="No alerts in this period">Choose a longer period to see older alerts.</Empty>}
          {data.total > size && (
            <div className="phone-actions">
              <button disabled={!offset} onClick={() => setOffset(Math.max(0, offset - size))}>Newer</button>
              <span>{offset + 1} to {Math.min(offset + size, data.total)} of {data.total}</span>
              <button disabled={offset + size >= data.total} onClick={() => setOffset(offset + size)}>Older</button>
            </div>
          )}
        </>
      )}
    </>
  );
}
