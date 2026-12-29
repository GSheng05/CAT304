import "./session.css";
import { useEffect, useRef, useState } from "react";
import { api } from "./api";
import { outcomeName, when } from "./data";

// The local SQLite simulator has a bounded notes feed and no secure monitor,
// school routes or administrative APIs. Never mount the staff workspace here.
export default function Laptop() {
  const [data, setData] = useState(null);
  const [failed, setFailed] = useState(false);
  const [selected, select] = useState(null);
  const [message, report] = useState("");
  const [busy, setBusy] = useState(false);
  const [version, refresh] = useState(0);
  const detail = useRef(null);
  const note = data?.notes.find(item => item.id === selected);

  useEffect(() => {
    let active = true, timer, reconnect, socket, loading = false, queued = false;
    function connect() {
      socket = new WebSocket(`${location.protocol === "https:" ? "wss" : "ws"}://${location.host}/ws`);
      socket.onopen = load;
      socket.onmessage = event => {
        const message = JSON.parse(event.data);
        if (message.type === "note") load();
        if (message.status) setData(previous => previous && { ...previous, status: message.status });
      };
      socket.onclose = () => {
        setFailed(true);
        reconnect = setTimeout(connect, 3000);
      };
    }
    async function load() {
      if (loading) { queued = true; return; }
      clearTimeout(timer);
      loading = true;
      try {
        const result = await api("notes");
        if (!Array.isArray(result.notes)) throw new Error("Invalid feed");
        if (active) {
          setData(result);
          setFailed(socket.readyState !== WebSocket.OPEN);
        }
      } catch {
        if (active) setFailed(true);
      } finally {
        loading = false;
        if (active) timer = setTimeout(load, queued ? 0 : 30000);
        queued = false;
      }
    }
    connect();
    load();
    return () => {
      active = false;
      clearTimeout(timer);
      clearTimeout(reconnect);
      socket.onopen = socket.onmessage = socket.onclose = null;
      socket.close();
    };
  }, [version]);

  async function change(outcome) {
    if (!outcome && !window.confirm("Delete this local note and recording permanently?")) return;
    setBusy(true);
    report("");
    try {
      await api("notes/" + note.id + (outcome ? "/review/" + outcome : ""), outcome ? "PUT" : "DELETE");
      if (!outcome) select(null);
      refresh(v => v + 1);
      report(outcome ? "Review saved." : "Local note deleted.");
    } catch {
      report("Could not update this note. Check availability and retry.");
    } finally {
      setBusy(false);
    }
  }

  const status = data?.status;
  const mode = failed ? "Disconnected" : status?.error || status?.ai === false ? "Degraded" :
    status?.listening ? "Listening" : status?.listening === false ? "Stopped" : "Unknown";
  return <main className="page laptop">
    <header className="simulation-head"><div className="page-heading"><h1>Laptop simulation</h1>
      <p>ClassGuard · Local only · Latest 100 retained notes</p>
    </div>
    <p className="connection">{mode}</p></header>
    {failed && <p role="alert" className="notice">Local data may be stale. Retrying…</p>}
    <div className="overview-grid">
      <section className="card"><div className="card-head"><h2>Recent notes</h2></div>
        {!failed && !data && <p className="card-body">Loading…</p>}
        {data?.notes.length === 0 && <p className="card-body">No retained notes.</p>}
        <div className="recent-list">{data?.notes.map(item =>
          <button key={item.id} disabled={busy} aria-pressed={selected === item.id}
            onClick={() => { select(item.id); report(""); detail.current.focus(); }}>
            <strong>{item.category || item.level}</strong><span>{when(item.happened_at)}</span>
            <span>Open note</span>
          </button>)}</div>
      </section>
      <section className="card" ref={detail} tabIndex={-1}><div className="card-head"><h2>Staff review</h2></div>
        {note ? <div className="detail-body" key={note.id}>
          <strong>{note.category || note.level} · {when(note.happened_at)}</strong>
          <p>{note.summary}</p><p>{note.reason}</p>
          <audio controls preload="none" src={"/api/notes/" + note.id + "/audio"}
            onError={() => report("Recording unavailable.")} />
          <p>{outcomeName[note.outcome || "pending"]}</p>
          <div className="actions">{["real","harmless","unsure"].map(value =>
            <button key={value} disabled={busy || failed} onClick={() => change(value)}>{outcomeName[value]}</button>)}
            <button className="danger" disabled={busy || failed} onClick={() => change(null)}>Delete</button>
          </div></div> : <p className="card-body">{selected ? "Note unavailable." : "Select a note to review."}</p>}
        <p role="status" className="card-body">{message}</p>
      </section>
    </div>
  </main>;
}
