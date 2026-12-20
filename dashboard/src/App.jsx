import { Activity, AudioLines, Bell, CheckCheck, ClipboardList, Headphones, ListFilter, Mic, Shield, TriangleAlert } from "lucide-react";
import { useCallback, useEffect, useState } from "react";

const timeFormat = new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeStyle: "medium" });
const when = seconds => timeFormat.format(new Date(seconds * 1000));
const outcomes = { real: "Real incident", harmless: "Harmless", unsure: "Not sure" };
const byTime = (a, b) => b.happened_at - a.happened_at || b.id - a.id;

function Level({ level }) {
  return <span className={`severity ${level === "high" ? "urgent" : "attention"}`}>{level}</span>;
}

function Sounds({ sounds }) {
  const entries = Object.entries(sounds ?? {}).sort((a, b) => b[1] - a[1]);
  if (!entries.length) return <p>No clear sound label.</p>;
  return <ul className="sounds">{entries.map(([name, score]) =>
    <li key={name}><span>{name}</span><meter min="0" max="1" value={score} aria-label={name} /><b>{score.toFixed(2)}</b></li>)}</ul>;
}

function Details({ note, onChange, onDelete }) {
  const [message, setMessage] = useState("");
  async function send(path, method, done) {
    setMessage("Saving…");
    try {
      const response = await fetch(`/api/notes/${note.id}${path}`, { method });
      if (!response.ok) throw new Error();
      setMessage("");
      done(response.status === 204 ? null : await response.json());
    } catch {
      setMessage("That did not work. Please try again.");
    }
  }
  return <div className="details">
    <div><Level level={note.level} /><h3>{note.category}</h3><p>{when(note.happened_at)} · {note.device}</p></div>
    <section><h4>What was noticed</h4><p>{note.summary}</p>
      {note.quote && <blockquote>“{note.quote}”</blockquote>}</section>
    <section><h4>Why it was flagged</h4><p className="reason">{note.reason}</p></section>
    <section className="recording"><h4><AudioLines size={18} />Recording</h4>
      <audio aria-label="Recording of this moment" controls preload="none" src={`/api/notes/${note.id}/audio`} />
      <h5>Automatic transcript</h5><p>{note.transcript || "No words were recognised."}</p>
      <small>Transcripts contain mistakes. Listen before acting on one.</small></section>
    <section><h4>Sounds heard</h4><Sounds sounds={note.sounds} /></section>
    <section><h4>Your review</h4>
      <div role="group" aria-label="Review outcome">{Object.entries(outcomes).map(([key, label]) =>
        <button key={key} type="button" aria-pressed={note.outcome === key} onClick={() => send(`/review/${key}`, "PUT", onChange)}>{label}</button>)}
        <button type="button" className="delete" onClick={() => window.confirm("Permanently delete this note and its recording?")
          && send("", "DELETE", () => onDelete(note.id))}>Delete</button></div>
      <p role="status">{message}</p></section>
  </div>;
}

export default function App() {
  const [notes, setNotes] = useState([]);
  const [selectedId, setSelectedId] = useState(null);
  const [filter, setFilter] = useState("all");
  const [online, setOnline] = useState(false);
  const [loadError, setLoadError] = useState(false);
  const [level, setLevel] = useState(null);
  const [status, setStatus] = useState(null);
  const [heard, setHeard] = useState([]);
  const upsert = useCallback(note => setNotes(old => [note, ...old.filter(item => item.id !== note.id)].sort(byTime)), []);

  useEffect(() => {
    let stopped = false, socket, timer, delay = 1000;
    async function load() {
      try {
        const response = await fetch("/api/notes");
        if (!response.ok) throw new Error();
        const data = await response.json();
        if (stopped) return;
        setNotes(old => [...data.notes, ...old.filter(item => !data.notes.some(saved => saved.id === item.id))].sort(byTime));
        setStatus(data.status);
        setLoadError(false);
      } catch {
        if (!stopped) setLoadError(true);
      }
    }
    function connect() {
      socket = new WebSocket(`${location.protocol === "https:" ? "wss" : "ws"}://${location.host}/ws`);
      socket.onopen = () => { delay = 1000; setOnline(true); load(); };
      socket.onclose = () => {
        if (stopped) return;
        setOnline(false);
        setLevel(null);
        timer = setTimeout(connect, delay);
        delay = Math.min(delay * 2, 15000);
      };
      socket.onmessage = ({ data }) => {
        const message = JSON.parse(data);
        if (message.status) setStatus(message.status);
        if (message.type === "level") setLevel(message);
        if (message.type === "note") upsert(message.note);
        if (message.type === "heard") setHeard(old => [message, ...old].slice(0, 8));
      };
    }
    connect();
    return () => { stopped = true; clearTimeout(timer); socket.onclose = null; socket.close(); };
  }, [upsert]);

  const selected = notes.find(note => note.id === selectedId);
  const visible = notes.filter(note => filter === "all" || (filter === "pending" ? !note.outcome : note.level === "high"));
  const listening = online && status?.listening;
  const stats = [
    ["Notes", notes.length, Bell, "mint"],
    ["High priority", notes.filter(note => note.level === "high").length, TriangleAlert, "coral"],
    ["Awaiting review", notes.filter(note => !note.outcome).length, ClipboardList, "gold"],
    ["Reviewed", notes.filter(note => note.outcome).length, CheckCheck, "blue"],
  ];
  const problems = [
    !online && "Not connected to ClassGuard. Reconnecting…",
    online && status?.error,
    online && status?.ai === false && "The AI model is not answering. Only fixed rules are active.",
    online && status?.missed > 0 && `${status.missed} moments were skipped because this computer could not keep up.`,
    loadError && "Saved notes could not be loaded.",
  ].filter(Boolean);

  return <>
    <header className="topbar">
      <div className="brand"><span className="brand-mark"><Shield size={24} /></span>ClassGuard</div>
      <span className="workspace-label">Teacher workspace</span>
      <span role="status" className={"connection " + (listening ? "online" : "")}><i />{listening ? "Listening" : online ? "Not listening" : "Disconnected"}</span>
    </header>
    <main>
      {problems.map(text => <p key={text} className="notice" role="alert">{text}</p>)}
      <section className="live" aria-label="Live sound">
        <Mic size={20} /><meter min="-70" max="-5" value={level?.loudness ?? -70} aria-label="Sound level" />
        <span>{level?.sounds?.length ? level.sounds.join(", ") : listening ? "Quiet" : "No live sound"}</span>
      </section>
      <div className="stats">{stats.map(([label, count, Icon, tone]) =>
        <div className="stat" key={label}><span className={"tile " + tone}><Icon size={20} /></span>
          <div><span className="stat-label">{label}</span><strong>{count}</strong></div></div>)}</div>
      <div className="panels">
        <section className="panel" aria-labelledby="feed-title">
          <div className="panel-title"><ListFilter /><h1 id="feed-title">Recent notes</h1></div>
          <div className="filters" role="group" aria-label="Filter notes">
            {[["all", "All"], ["pending", "Awaiting review"], ["high", "High priority"]].map(([key, label]) =>
              <button key={key} aria-pressed={filter === key} onClick={() => setFilter(key)}>{label}</button>)}</div>
          {visible.length ? <ul className="feed">{visible.map(note => <li key={note.id}>
            <button className="entry" aria-pressed={selectedId === note.id} onClick={() => {
              setSelectedId(note.id);
              if (window.matchMedia("(max-width: 760px)").matches) document.getElementById("detail-title")?.focus();
            }}>
              <span className="entry-meta"><Level level={note.level} /><span>{when(note.happened_at)}</span></span>
              <strong>{note.category}</strong><span>{note.summary}</span>
              {note.outcome && <small>Reviewed: {outcomes[note.outcome]}</small>}
            </button></li>)}</ul>
            : <div className="empty"><span className="empty-icon"><Activity /></span>
              <h3>{filter === "all" ? "Nothing to note" : "No matching notes"}</h3>
              <p>{filter === "all" ? "Moments that need attention will appear here." : "Choose All to see every note."}</p></div>}
        </section>
        <section className="panel" aria-labelledby="detail-title">
          <div className="panel-title"><Headphones /><h2 id="detail-title" tabIndex="-1">Details</h2></div>
          {selected ? <Details key={selected.id} note={selected} onChange={upsert}
            onDelete={id => { setNotes(old => old.filter(note => note.id !== id)); setSelectedId(null); }} />
            : <div className="empty detail-empty"><span className="empty-icon"><Headphones /></span>
              <h3>Select a note</h3><p>See what was heard, why it was flagged, and listen to the recording.</p></div>}
        </section>
      </div>
      {heard.length > 0 && <section className="panel heard" aria-labelledby="heard-title">
        <div className="panel-title"><AudioLines /><h2 id="heard-title">Testing view: everything heard</h2></div>
        <ul>{heard.map(item => <li key={item.at}><b>{item.noted ? "Noted" : "Ordinary"}</b>
          <span>{item.transcript || "(no words)"}</span><small>{Object.keys(item.sounds).join(", ")}</small></li>)}</ul>
      </section>}
    </main>
  </>;
}
