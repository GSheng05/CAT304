import Public from "./Public";
import { useEffect, useRef, useState } from "react";
import Laptop from "./Laptop";
import { accessMessage } from "./access";
import { Shield } from "lucide-react";
import { api } from "./api";

export function Brand() {
  return <div className="brand"><span className="brand-mark"><Shield size={24} /></span>ClassGuard</div>;
}

function Login({ onSuccess, expired }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function login(event) {
    event.preventDefault();
    const form = event.currentTarget;
    const { username, password } = Object.fromEntries(new FormData(form));
    setBusy(true);
    try {
      onSuccess(await api("login", "POST", { username: username.trim(), password }));
    } catch (e) {
      form.elements.password.value = "";
      setError([401, 422].includes(e.status) ? "Incorrect username or password." :
        e.status === 429 ? "Too many attempts. Wait before trying again." : "Could not sign in. Check the server connection.");
      setBusy(false);
    }
  }
  return <form className="fields" onSubmit={login}>
    <div><h1>Staff sign in</h1><p>Use your ClassGuard username and password.</p></div>
    {expired && !error && <p role="status">Your session ended. Sign in again.</p>}
    <label>Username<input name="username" autoComplete="username" required /></label>
    <label>Password<input name="password" type="password" autoComplete="current-password" required /></label>
    {error && <p role="alert" className="notice">{error}</p>}
    <button className="primary" disabled={busy}>{busy ? "Signing in…" : "Sign in"}</button>
  </form>;
}

export default function Session({ workspace: Workspace }) {
  const sessionChannel = useRef(null);
  const [user, setUser] = useState(null);
  const [state, setState] = useState("checking");

  useEffect(() => {
    let active = true;
    function expire() {
      setUser(null);
      setState("expired");
    }
    window.addEventListener("session-ended", expire);
    // Recheck identity in other tabs whenever the session cookie changes.
    const channel = "BroadcastChannel" in window ? new BroadcastChannel("classguard-session") : null;
    sessionChannel.current = channel;
    if (channel) channel.onmessage = () => location.reload();
    api("me").then(account => {
      if (active) setUser(account || {});
    }).catch(e => {
      if (!active) return;
      if (e.laptop) {
        setState("laptop");
      } else setState(e.status === 401 ? "login" : "offline");
    });
    return () => {
      active = false;
      channel?.close();
      window.removeEventListener("session-ended", expire);
    };
  }, []);

  function notifyTabs() {
    // Publish on the listening channel so the initiating tab never reloads itself.
    sessionChannel.current?.postMessage("changed");
  }

  async function logout() {
    setUser(null);
    setState("checking");
    try {
      await api("logout", "POST");
    } catch (e) {
      if (e.status !== 401) {
        setState("retry");
        return;
      }
    }
    notifyTabs();
    location.replace("#/login");
    setState("login");
  }

  // A second tab may already be on the login page when the shared cookie changes.
  useEffect(() => {
    if (!user) return;
    function redirectPublicRoute() {
      if (["login", "register", "how", "privacy", "faq", "submitted", "joined"].includes(location.hash.slice(2))) {
        location.replace("#/overview");
      }
    }
    redirectPublicRoute();
    window.addEventListener("hashchange", redirectPublicRoute);
    return () => window.removeEventListener("hashchange", redirectPublicRoute);
  }, [user]);

  if (state === "laptop") return <Laptop />;
  const restriction = user && accessMessage(user);
  if (restriction) return <main className="auth"><section className="panel">
    <Brand />
    <div role="status"><h1>{restriction}</h1>
      <p>Classroom data is unavailable for this session. Check with your administrator before signing in again.</p>
    </div>
    <button className="primary" onClick={logout}>Sign out</button>
  </section></main>;
  if (user) return <Workspace user={user} logout={logout} />;
  return <Public expired={state==="expired"} available={state==="login" || state==="expired"} brand={<Brand/>}>
    {state === "checking" && <p role="status">Checking session…</p>}
    {state === "offline" && <><p role="alert">Could not check your session.</p>
      <button className="primary" onClick={() => location.reload()}>Reconnect</button></>}
    {state === "retry" && <><p role="alert">Sign out could not be confirmed. Your session may still be active.</p>
      <button className="primary" onClick={logout}>Retry sign out</button></>}
    {["expired", "login"].includes(state) && <Login expired={state === "expired"} onSuccess={account => {
      if (account.role !== "operator" && location.hash === "#/schools") location.replace("#/overview");
      setUser(account || {});
      notifyTabs();
    }} />}
  </Public>;
}
