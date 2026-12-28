import { useState } from "react";
import { api } from "./api";
import { useResource, when } from "./data";
import { LoadState } from "./LoadState";

export default function PhoneAlerts({version}) {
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
  const last=data?.last;
  return <><div className="page-heading"><h1>Phone Alerts</h1><p>Get new incidents on Telegram when you are away from your computer.</p></div>
    <section className="card detail-body phone-alerts">
      {error && <LoadState error/>}
      {!data ? !error && <LoadState/> : !data.available ? <p>Telegram alerts are not set up on this server. Ask your administrator.</p> : <>
        <h2>{data.connected ? "Telegram is connected" : "Telegram is not connected"}</h2>
        {data.error && <p className="notice" role="alert">{data.error} Phone alerts may be delayed. The dashboard still works.</p>}
        {data.connected ? <>
          {last && <p>Last alert · note #{last.note_id} · {when(last.at)} · {{sent:"Sent",waiting:"Sending",failed:"Not delivered"}[last.state]}</p>}
          <div className="phone-actions"><button className="primary" disabled={busy} onClick={()=>run(()=>api("telegram/test","POST"),"Test message sent.")}>Send test message</button>
            <button disabled={busy} onClick={disconnect}>Disconnect</button></div>
        </> : !link ? <div className="phone-actions"><button className="primary" disabled={busy || !data.bot} onClick={connect}>Connect Telegram</button></div> : <>
          <p><a href={link.url} target="_blank" rel="noreferrer">Open Telegram on this device</a> and press Start.</p>
          <p>Or on your phone, search Telegram for <strong>@{link.bot}</strong> and send:</p>
          <p><code>/start {link.code}</code></p>
          <p className="muted">Works once, until {new Date(link.expires_at*1000).toLocaleTimeString()}. Do not share it.</p>
          <div className="phone-actions"><button disabled={busy} onClick={connect}>Get a new code</button></div>
        </>}
        <p className="muted">Messages show only the alert type, room and time. Recordings and words stay in ClassGuard. Your phone number is not needed.</p>
      </>}
      <p role="status">{message}</p>
    </section></>;
}
