import { useState, useEffect } from "react";
import { Activity, Bell, Menu, UserRound, X } from "lucide-react";
import { sections, labels, useRoute } from "./routes";
import Operations from "./Operations";
import "./portal.css";
import Session, { Brand } from "./Session";
import Admin from "./Admin";
import PhoneAlerts from "./PhoneAlerts";
import { useFeed } from "./useFeed";
import { Overview, Incidents, Health } from "./Pages";
import Reports from "./Reports";

export default function App() {
  return <Session workspace={Workspace} />;
}

function Workspace({ user, logout }) {
  return user.role === "operator" ? (
    <Shell user={user} logout={logout} />
  ) : (
    <Staff user={user} logout={logout} />
  );
}

function Staff(props) {
  const feed = useFeed();
  return <Shell {...props} feed={feed} />;
}

function Shell({ user, logout, feed }) {
  const route = useRoute();
  const [path, search] = route.split("?");
  const [page, detail, extra] = path.split("/");
  const { primary, secondary } = sections(user);
  const valid =
    [...primary, ...secondary, "profile"].includes(page) &&
    !extra &&
    (!detail ||
      (["incidents", "schools", "alerts", "campus", "rooms"].includes(page) &&
        /^[1-9]\d*$/.test(detail)));
  const selected = detail ? Number(detail) : null;
  const initialFilter = new URLSearchParams(search).get("filter") || "all";
  const [menu, setMenu] = useState(false);
  const [notifications, setNotifications] = useState(false);
  useEffect(() => {
    document.title = (valid ? labels[page] : "Unavailable") + " · ClassGuard";
  }, [page, valid]);
  useEffect(() => {
    window.scrollTo(0,0);
  }, [path]);
  useEffect(() => {
    const dismiss = event => {
      if (event.key === "Escape") {
        if (notifications) document.querySelector('[aria-label="Notifications"]')?.focus();
        else if (menu) document.querySelector(".menu-toggle")?.focus();
        setMenu(false);
        setNotifications(false);
      }
    };
    window.addEventListener("keydown", dismiss);
    return () => window.removeEventListener("keydown", dismiss);
  }, [menu, notifications]);
  const [permission, setPermission] = useState(() =>
    "Notification" in window ? Notification.permission : "unsupported",
  );
  const admin = user.role === "principal";
  const navigate = (p, id = null, filter = "all") => {
    location.assign(
      "#/" +
        p +
        (id ? "/" + id : "") +
        (filter === "all" ? "" : "?filter=" + encodeURIComponent(filter)),
    );
    setMenu(false);
    setNotifications(false);
  };
  const mode =
    !feed || !feed.online || feed.failed
      ? "Disconnected"
      : feed.status?.mode || "Unknown — Insufficient Status Information";
  const tab = (id) => (
    <button
      key={id}
      aria-current={valid && page === id ? "page" : undefined}
      onClick={() => navigate(id)}
    >
      {labels[id]}
    </button>
  );
  return (
    <div className="workspace portal">
      <div className="content">
        <header className="appbar">
          <button
            className="menu-toggle"
            aria-label={menu ? "Close navigation" : "Open navigation"}
            aria-expanded={menu}
            onClick={() => setMenu(!menu)}
          >
            {menu ? <X /> : <Menu />}
          </button>
          <Brand />
          <span className="scope">
            {user.role} {user.school_id && " / School " + user.school_id}
          </span>
          <div className="bar-actions">
            {feed && (
              <>
                <span className="connection" data-online={feed.online && !feed.failed}>
                  {feed.online && !feed.failed ? "Connected" : "Reconnecting"}
                </span>
                <button
                  className="icon-button notification-toggle"
                  aria-label="Notifications"
                  aria-description={feed.alerts.length ? `${feed.alerts.length} unread` : undefined}
                  aria-expanded={notifications}
                  onClick={() => setNotifications(!notifications)}
                >
                  <Bell size={20} />
                  {feed.alerts.length > 0 && <b aria-hidden="true">{feed.alerts.length}</b>}
                </button>
              </>
            )}
            <button
              className="icon-button"
              aria-label="Profile"
              aria-current={page === "profile" ? "page" : undefined}
              onClick={() => navigate("profile")}
            >
              <UserRound size={20} aria-hidden="true" />
            </button>
            <button onClick={logout}>Sign out</button>
          </div>
          {notifications && (
            <section className="notification-panel">
              <h2>Notifications</h2>
              {permission === "default" && (
                <button
                  onClick={async () => {
                    try {
                      setPermission(await Notification.requestPermission());
                    } catch {
                      setPermission("unsupported");
                    }
                  }}
                >
                  Enable desktop alerts
                </button>
              )}
              <p className="muted">
                {permission === "granted"
                  ? "Desktop alerts enabled in this browser."
                  : permission === "denied"
                    ? "Desktop alerts are blocked in browser settings."
                    : permission === "unsupported"
                      ? "Desktop alerts are unavailable here."
                      : "In-app notifications are always available."}
              </p>
              {feed.alerts.length ? (
                feed.alerts.map((id) => (
                  <div key={id}>
                    <button
                      onClick={() => {
                        feed.dismiss(id);
                        navigate("incidents", id);
                      }}
                    >
                      Open note #{id}
                    </button>
                    <button onClick={() => feed.dismiss(id)}>Dismiss</button>
                  </div>
                ))
              ) : (
                <p>No unread notifications.</p>
              )}
            </section>
          )}
        </header>
        <nav
          className={"tabs " + (menu ? "open" : "")}
          aria-label="Main navigation"
        >
          {primary.map(tab)}
          <span />
          {secondary.map(tab)}
        </nav>
        <main className="page">
          {feed?.alerts.length > 0 && (
            <div className="new-alert" role="status">
              <Bell size={18} /> {feed.alerts.length} new incident
              notification(s)
              <button
                onClick={() => {
                  const id = feed.alerts[0];
                  feed.dismiss(id);
                  navigate("incidents", id);
                }}
              >
                Open note
              </button>
              <button onClick={() => setNotifications(true)}>
                View notifications
              </button>
            </div>
          )}
          {feed?.failed && (
            <p role="alert" className="notice">
              Dashboard data is stale. Reconnecting…
            </p>
          )}
          {!valid ? (
            <section>
              <h1>Page unavailable</h1>
              <button onClick={() => navigate("overview")}>Overview</button>
            </section>
          ) : (
            <>
              {page === "profile" ||
              !feed ||
              ["campus", "rooms", "people", "devices", "requests"].includes(
                page,
              ) ? (
                <Operations
                  filterStatus={initialFilter}
                  key={path}
                  page={page}
                  detail={selected}
                  user={user}
                  navigate={navigate}
                />
              ) : (
                <>
                  {page === "overview" && (
                    <Overview
                      user={user}
                      version={feed.version}
                      navigate={navigate}
                      mode={mode}
                    />
                  )}
                  {page === "incidents" && (
                    <Incidents
                      key={initialFilter}
                      initialFilter={initialFilter}
                      version={feed.version}
                      selected={selected}
                      select={(id, filter=initialFilter) => navigate("incidents", id, filter)}
                      admin={admin}
                      username={user.username}
                    />
                  )}
                  {(page === "reports" || page === "analytics") && (
                    <Reports title={labels[page]} schoolId={user.school_id} version={feed.version}
                      assignedOnly={user.role === "teacher" && Boolean(user.school_id)} />
                  )}
                  {page === "health" && (
                    <Health
                      status={feed.status}
                      online={feed.online && !feed.failed}
                      mode={mode}
                    />
                  )}
                  {page === "phone" && (
                    <PhoneAlerts version={feed.version} admin={admin} />
                  )}
                  {admin && ["audit", "settings"].includes(page) && (
                    <Admin
                      key={page}
                      page={page}
                      version={feed.version}
                      verifier={feed.status?.verifier}
                    />
                  )}
                </>
              )}
            </>
          )}
        </main>
        <footer>
          <Activity size={14} /> ClassGuard · Staff decision support
        </footer>
      </div>
    </div>
  );
}
