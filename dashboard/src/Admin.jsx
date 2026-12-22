import { useEffect, useState } from "react";
import { ClipboardList, Settings } from "lucide-react";
import { api } from "./api";

function Policy({ initial, verifier }) {
  const [settings, setSettings] = useState(initial);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  async function save(event) {
    event.preventDefault();
    const data = Object.fromEntries(new FormData(event.currentTarget));
    data.retention_days = Number(data.retention_days);
    if (data.retention_days < settings.retention_days &&
        !window.confirm("Shortening retention can permanently delete older notes and recordings. Continue?")) return;
    setBusy(true);
    try {
      setSettings(await api("settings", "PUT", data));
      setMessage("Settings saved.");
    } catch {
      setMessage("Could not save settings. Check your connection and try again.");
    } finally {
      setBusy(false);
    }
  }
  return <form className="fields" onSubmit={save} onChange={() => setMessage("")}>
    <label>Minimum alert priority
      <select defaultValue={settings.min_level} name="min_level">
        <option value="review">Review and high</option>
        <option value="high">High only</option>
      </select>
      <small>High only excludes future review-level events from storage and alerts.</small>
      {verifier === "mizar" && <small className="notice">Mizar produces review-level notes only. High only suppresses all Mizar alerts.</small>}
    </label>
    <label>Keep evidence for (days)
      <input type="number" name="retention_days" defaultValue={settings.retention_days} min="1" max="365" required />
      <small>Choose 1–365 days. Expired notes and recordings are deleted automatically.</small>
    </label>
    <button className="primary" disabled={busy}>{busy ? "Saving…" : "Save settings"}</button>
    <p role="status">{message}</p>
  </form>;
}

export default function Admin({ page, verifier }) {
  const [data, setData] = useState(null);
  const [failed, setFailed] = useState(false);
  const [revision, setRevision] = useState(0);
  const audit = page === "audit";
  useEffect(() => {
    let active = true;
    api(page).then(value => {
      if (active) {
        setData(value);
        setFailed(false);
      }
    }).catch(() => { if (active) setFailed(true); });
    return () => { active = false; };
  }, [page, revision]);
  return <section className="panel admin">
    <div className="panel-title">
      {audit ? <ClipboardList /> : <Settings />}
      <h1>{audit ? "Audit log" : "Settings"}</h1>
      {(audit || failed) && <button onClick={() => setRevision(n => n + 1)}>Refresh</button>}
    </div>
    {failed ? <p role="alert" className="notice">Could not load this page. Refresh to try again.</p> :
      !data ? <p className="details" role="status">Loading…</p> :
      !audit ? <Policy initial={data} verifier={verifier} /> : <div className="scroll">
        <table>
          <thead><tr><th>Time</th><th>User</th><th>Action</th><th>Note</th></tr></thead>
          <tbody>{data.entries.map((entry, i) => <tr key={i}>
            <td>{new Date(entry.at * 1000).toLocaleString()}</td>
            <td>{entry.username}</td><td>{entry.action}</td><td>{entry.note_id ?? "—"}</td>
          </tr>)}</tbody>
        </table>
        {!data.entries.length && <p className="details">No recorded actions yet.</p>}
      </div>}
  </section>;
}
