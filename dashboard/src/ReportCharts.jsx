import { useState } from "react";
import { count, percent, periodLabel, reportTimezone, reportTimezoneLabel } from "./reportData";

const shortDate = new Intl.DateTimeFormat("en", { month: "short", day: "numeric", timeZone: reportTimezone });
const fullDate = new Intl.DateTimeFormat("en", { month: "short", day: "numeric", year: "numeric", timeZone: reportTimezone });
const clock = new Intl.DateTimeFormat("en-GB", { hour: "2-digit", minute: "2-digit", timeZone: reportTimezone });

export function ChartCard({ title, children, wide }) {
  return <section className={`card report-chart${wide ? " report-wide" : ""}`}>
    <div className="card-head"><h2>{title}</h2></div><div className="report-chart-body">{children}</div>
  </section>;
}

function axis(max) {
  const magnitude = 10 ** Math.floor(Math.log10(Math.max(1, max) / 4));
  const step = Math.max(1, ([1, 2, 5, 10].find((n) => n * magnitude * 4 >= max) ?? 10) * magnitude);
  const top = Math.max(step, Math.ceil(max / step) * step);
  return { top, ticks: Array.from({ length: top / step + 1 }, (_, i) => i * step) };
}

function Grid({ scale }) {
  return <div className="report-gridlines" aria-hidden="true">
    {scale.ticks.map((n) => <div key={n} style={{ bottom: `${n / scale.top * 100}%` }}><span>{count(n)}</span></div>)}
  </div>;
}

function Value({ name, n, total }) {
  return <><strong>{name}</strong><span>{count(n)} {n === 1 ? "incident" : "incidents"} · {percent(n, total)}</span></>;
}

function Legend({ items, total, active, setActive }) {
  return <ul className="report-legend">
    {items.map(({ name, n, color }, i) => <li key={name}>
      <span className="report-legend-item" role="group" tabIndex={0}
        aria-label={`${name}, ${count(n)} ${n === 1 ? "incident" : "incidents"}, ${percent(n, total)}`}
        onMouseEnter={() => setActive(i)} onMouseLeave={() => setActive(null)}
        onFocus={() => setActive(i)} onBlur={() => setActive(null)}>
        <i aria-hidden="true" style={{ backgroundColor: color }} /><span>{name}</span><strong>{count(n)}</strong>
      </span>
      {active === i && <div className="report-tooltip" aria-hidden="true"><Value name={name} n={n} total={total} /></div>}
    </li>)}
  </ul>;
}

function tickIndexes(length, maxTicks) {
  const size = Math.min(length, maxTicks);
  if (size === 1) return [0];
  return Array.from({ length: size }, (_, i) => Math.round(i * (length - 1) / (size - 1)));
}

export function IncidentTrend({ points, hours, step }) {
  const [hover, setHover] = useState(null);
  const [focus, setFocus] = useState(null);
  const scale = axis(Math.max(0, ...points.map(({ n }) => n ?? 0)));
  const x = (i) => points.length === 1 ? 50 : i / (points.length - 1) * 100;
  const y = (n) => 100 - n / scale.top * 100;
  const available = points.filter(({ n }) => n !== null);
  const coordinates = available.map(({ n }, i) => `${x(i)},${y(n)}`);
  const line = coordinates.length ? `M${coordinates.join(" L")}` : "";
  const selected = hover ?? focus;
  const point = selected === null ? null : points[selected];
  const label = ({ from, to }) => hours
    ? `${fullDate.format(from * 1000)}, ${clock.format(from * 1000)} ${reportTimezoneLabel}`
    : periodLabel(from, to);
  const text = (n) => n === null ? "Not yet available" : count(n);
  const shortLabel = ({ from }) => (hours ? clock : shortDate).format(from * 1000);
  const ticks = (density) => tickIndexes(points.length, density).map((i, index, ticks) => (
    <span className={index === 0 && x(i) === 0 ? "first" : index === ticks.length - 1 && x(i) === 100 ? "last" : ""}
      key={i} style={{ left: `${x(i)}%` }}>{shortLabel(points[i])}</span>
  ));
  const values = <dl className="report-trend-values">{points.map((point) => (
    <div key={point.from}><dt>{step > 1 ? label(point) : shortLabel(point)}</dt><dd>{text(point.n)}</dd></div>
  ))}</dl>;

  return <>
    <div className="report-axis-title">Incidents</div>
    <div className="report-cartesian report-trend">
      <div className="report-plot" tabIndex={0} role="group" aria-label="Trend values. Use the left and right arrow keys to inspect each interval."
        onFocus={() => setFocus(0)} onBlur={() => setFocus(null)}
        onKeyDown={(event) => {
          if (!["ArrowLeft", "ArrowRight", "Home", "End"].includes(event.key)) return;
          event.preventDefault();
          setHover(null);
          if (event.key === "Home") setFocus(0);
          else if (event.key === "End") setFocus(points.length - 1);
          else setFocus((i) => Math.max(0, Math.min(points.length - 1, i + (event.key === "ArrowRight" ? 1 : -1))));
        }}
        onPointerMove={(event) => {
          const { left, width } = event.currentTarget.getBoundingClientRect();
          setHover(Math.max(0, Math.min(points.length - 1, Math.round((event.clientX - left) / width * (points.length - 1)))));
        }} onPointerLeave={() => setHover(null)}>
        {available.length < points.length && <div className="report-future" style={{ left: `${available.length ? x(available.length - 0.5) : 0}%` }} />}
        <Grid scale={scale} />
        <svg className="report-area" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
          {available.length > 1 && <>
            <path className="report-area-fill" d={`${line} L${x(available.length - 1)},100 L0,100 Z`} />
            <path className="report-area-line" d={line} vectorEffect="non-scaling-stroke" />
          </>}
        </svg>
        {available.length === 1 && <i className="report-point" style={{ left: `${x(0)}%`, top: `${y(available[0].n)}%` }} />}
        {point && <div className="report-trend-selection" style={{ "--point-x": `${x(selected)}%` }}>
          {point.n !== null && <i className="report-point" style={{ left: `${x(selected)}%`, top: `${y(point.n)}%` }} />}
          <div className="report-tooltip" aria-live={focus !== null ? "polite" : "off"}>
            <strong>{label(point)}</strong><span>{point.n === null ? text(point.n) : `${count(point.n)} ${point.n === 1 ? "incident" : "incidents"}`}</span>
          </div>
        </div>}
      </div>
      <div className="report-time-ticks" aria-hidden="true"><div>{ticks(7)}</div><div>{ticks(4)}</div></div>
    </div>
    <div className="report-chart-foot">
      <span>{hours ? "Hourly" : step === 1 ? "Daily" : `${step}-day intervals`} · {reportTimezoneLabel}{hours && " · shaded hours have yet to start"}</span>
      <details className="report-data-disclosure"><summary>View trend values</summary>{values}</details>
    </div>
    <div className="report-print-values"><strong>Trend values</strong>{values}</div>
  </>;
}

export function CategoryDonut({ items, total }) {
  const [active, setActive] = useState(null);
  const segments = [];
  let countBefore = 0;
  for (const item of items) {
    segments.push({ ...item, length: item.n / total * 100, start: countBefore / total * 100 });
    countBefore += item.n;
  }
  return <div className="report-donut-layout">
    <div className="report-donut">
      <svg viewBox="0 0 160 160" aria-hidden="true">
        <circle className="report-donut-track" cx="80" cy="80" r="65" />
        {segments.map(({ name, length, start, color }, i) => (
          <circle key={name} cx="80" cy="80" r="65" pathLength="100" transform="rotate(-90 80 80)"
            stroke={color} strokeDasharray={`${length} ${100 - length}`} strokeDashoffset={-start}
            opacity={active === null || active === i ? 1 : 0.42}
            onMouseEnter={() => setActive(i)} onMouseLeave={() => setActive(null)} />
        ))}
      </svg>
      <div className="report-donut-centre"><strong>{count(total)}</strong><span>Total incidents</span></div>
    </div>
    {total ? <Legend items={items} total={total} active={active} setActive={setActive} /> : <p className="muted">No categories in this period.</p>}
  </div>;
}

export function SeverityBars({ items, high, total }) {
  const scale = axis(Math.max(...items.map(({ n }) => n)));
  return <>
    <div className="report-axis-title">Incidents</div>
    <div className="report-cartesian report-severity">
      <div className="report-severity-plot"><Grid scale={scale} />
        <div className="report-columns" style={{ "--column-count": items.length }}>
          {items.map(({ name, n, color }) => <div key={name} className="report-column" style={{ "--height": `${n / scale.top * 100}%` }}>
            <div className="report-column-mark" aria-hidden="true" style={{ backgroundColor: color }} />
            <strong>{count(n)}</strong><span>{name}</span>
          </div>)}
        </div>
      </div>
    </div>
    <p className="report-severity-share">{total ? <><strong>{percent(high, total)}</strong> of retained incidents were high severity.</> : "High-severity share is unavailable for an empty period."}</p>
  </>;
}

export function ReviewStack({ items, reviewed, total, noun = "incidents" }) {
  const [active, setActive] = useState(null);
  return <>
    <p className="report-reviewed"><strong>{count(reviewed)} / {count(total)}</strong> {noun} reviewed</p>
    <div className="report-stack" aria-hidden="true">
      {items.map(({ name, n, color }, i) => n > 0 && <div key={name}
        style={{ flexGrow: n, backgroundColor: color, opacity: active === null || active === i ? 1 : 0.52 }}
        onMouseEnter={() => setActive(i)} onMouseLeave={() => setActive(null)} />)}
    </div>
    <Legend items={items} total={total} active={active} setActive={setActive} />
  </>;
}
