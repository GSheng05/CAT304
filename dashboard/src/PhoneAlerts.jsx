import Empty from "./Empty";
import { BellOff } from "lucide-react";
import { useState } from "react";
import { api } from "./api";
import { useResource, when } from "./data";
import { LoadState } from "./LoadState";

export default function PhoneAlerts({version, admin}) {
  const [bump,setBump]=useState(0), [link,setLink]=useState(null), [message,setMessage]=useState(""), [busy,setBusy]=useState(false);
  const {data,error}=useResource("telegram",version+bump);
  async function run(action, done) {
    setBusy(true); setMessage("");
    try {const result=await action(); setMessage(done); setBump(n=>n+1); return result;}
    catch {setMessage("That did not work. Check the server's internet connection and try again."); return null;}
    finally {setBusy(false);}
  }
  const connect=async()=>setLink(await run(()=>api("telegram","POST"),""));
  const disconnect=async()=>{setLink(null); await run(()=>api("telegram","DELETE"),"Telegram disconnected.");};
  function changeMode(mode) {
    if(mode==="clip" && !window.confirm("Send recordings through Telegram? They leave the school, and copies stay in staff chats even after you turn this off. For demos, use only your own voices.")) return;
    run(()=>api("telegram/mode/"+mode,"PUT"),mode==="clip" ? "Recordings are on." : "Recordings are off.");
  }
  const last=data?.last, clips=data?.mode==="clip";
  return <><div className="page-heading"><h1>Phone Alerts</h1><p>Get new incidents on Telegram when you are away from your computer.</p></div>
    <section className="card detail-body phone-alerts">
      {error && <LoadState error/>}
      {!data ? !error && <LoadState/> : !data.available ? <Empty icon={BellOff} title="Telegram alerts are not set up on this server.">Use dashboard notifications or contact your administrator to configure phone delivery.</Empty> : <>
        <h2>{data.connected ? "Telegram is connected" : "Telegram is not connected"}</h2>
        {data.error && <p className="notice" role="alert">{data.error} Phone alerts may be delayed. The dashboard still works.</p>}
        {data.principal_connected===false && <p className="notice">No principal has connected Telegram. If nobody responds to an alert, there is no one to tell.</p>}
        {data.connected ? <>
          {last && <p>Last alert · note #{last.note_id} · {when(last.at)} · {{sent:"Sent",waiting:"Sending",clip:"Sent, recording on its way",failed:"Not delivered"}[last.state]}</p>}
          <div className="phone-actions"><button className="primary" disabled={busy} onClick={()=>run(()=>api("telegram/test","POST"),"Test message sent.")}>Send test message</button>
            <button disabled={busy} onClick={disconnect}>Disconnect</button></div>
        </> : !link ? <div className="phone-actions"><button className="primary" disabled={busy || !data.bot} onClick={connect}>Connect Telegram</button></div> : <>
          <p><a href={link.url} target="_blank" rel="noreferrer">Open Telegram on this device</a> and press Start.</p>
          <p>Or on your phone, search Telegram for <strong>@{link.bot}</strong> and send:</p>
          <p><code>/start {link.code}</code></p>
          <p className="muted">Works once, until {new Date(link.expires_at*1000).toLocaleTimeString()}. Do not share it.</p>
          <div className="phone-actions"><button disabled={busy} onClick={connect}>Get a new code</button></div>
        </>}
        <p className="muted">{clips ? "Messages show the alert type, room and time, followed by the recording." : "Messages show only the alert type, room and time. Recordings and words stay in ClassGuard."} Your phone number is not needed.</p>
      </>}
      <p role="status">{message}</p>
    </section>
    {admin && data?.available && data.mode && <section className="card detail-body phone-alerts">
      <h2>What Telegram messages include</h2>
      <label>Applies to all staff in your school<select value={data.mode} disabled={busy} onChange={e=>changeMode(e.target.value)}>
        <option value="text">Text only (recommended)</option><option value="clip">Text and recording (demo)</option></select></label>
      {clips && <p className="notice">Recordings are being sent to Telegram, outside the school. Use this only for demos with your own voices.</p>}
    </section>}</>;
}
