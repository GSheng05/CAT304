import {
  School,
  Clock3,
  CircleCheck,
  Pause,
  CircleX,
  Radio,
  Mail,
  Users,
  RefreshCw,
  DoorOpen,
  ArrowRight,
  Server,
  History,
  ShieldAlert,
} from "lucide-react";
import Empty from "./Empty";
import Oversight, { OversightSummary } from "./Oversight";

const descriptions = {
  overview: "School applications, deployment queues and platform operations.",
  alerts: "Alert counts and response times for every school.",
  schools: "Review applications and manage school access.",
  deployments: "Install approved sensors and track past decisions.",
  devices: "Check device assignments and deployment status.",
  system: "Platform diagnostics from the verification server.",
  log: "School and deployment changes recorded by the platform.",
  campus: "Organise your buildings and explore classroom coverage.",
  rooms: "Check your assigned rooms and open incidents that need review.",
  people: "Invite staff and manage their classroom access.",
  requests: "Request a classroom sensor and track installation progress.",
  profile: "Manage your contact details and sign-in credentials.",
};
import { useState } from "react";
import { api } from "./api";
import { labels } from "./routes";
import { useResource } from "./data";
import { LoadState } from "./LoadState";

function Source({ path, version, children }) {
  const { data, error } = useResource(path, version);
  if (error === 403 || error === 404)
    return <p role="alert">Unavailable for this account.</p>;
  return error || !data ? <LoadState error={error} /> : children(data);
}

function Rows({
  items,
  children,
  empty = "No results",
  hint = "Try another search or refresh to check for updates.",
}) {
  return items.length ? (
    items.map((item, i) => (
      <div className="record" key={item.id ?? item.username + i}>
        {children(item)}
      </div>
    ))
  ) : (
    <Empty title={empty}>{hint}</Empty>
  );
}

function Diagnostics({ data }) {
  const services = [
    ["Database", data.database],
    [
      "MQTT broker",
      data.broker == null ? null : data.broker ? "Connected" : "Disconnected",
    ],
    ["Verification", data.verifier],
    [
      "Processing",
      data.degraded == null ? null : data.degraded ? "Degraded" : "Operational",
    ],
    ["Queued candidates", data.queue_depth],
  ];
  return (
    <div className="services">
      {services.map(([label, value]) => (
        <div key={label}>
          <span>{label}</span>
          <b>{value ?? "Unknown"}</b>
        </div>
      ))}
    </div>
  );
}

const transitions = {
  pending: ["active", "rejected"],
  active: ["suspended"],
  suspended: ["active"],
};
const verbs = {
  active: "Activate",
  rejected: "Reject",
  suspended: "Suspend",
  approved: "Approve",
  disabled: "Deactivate",
};

export default function Operations({
  page,
  user,
  detail,
  navigate,
  filterStatus,
}) {
  const [version, refresh] = useState(0),
    [query, search] = useState("");
  const [busy, setBusy] = useState(false),
    [notice, setNotice] = useState(""),
    [link, setLink] = useState("");
  const schoolStatus = ["pending", "active", "suspended", "rejected"].includes(
    filterStatus,
  )
    ? filterStatus
    : "all";
  const operator = user.role === "operator",
    principal = user.role === "principal";
  const source = (path, render) => (
    <Source path={path} version={version}>
      {render}
    </Source>
  );
  async function write(path, method, body, confirmText) {
    if (busy || (confirmText && !window.confirm(confirmText))) return;
    setBusy(true);
    setNotice("");
    setLink("");
    try {
      const result = await api(path, method, body);
      if (result?.invite_path) setLink(location.origin + result.invite_path);
      setNotice("Changes saved.");
      refresh((v) => v + 1);
      return true;
    } catch (e) {
      setNotice(
        {
          401: "Check your current password.",
          403: "Permission denied.",
          404: "Record unavailable.",
          409: "Conflict. Refresh and check the existing record.",
          422: "Check the required fields.",
        }[e.status] || "Save could not be confirmed. Refresh before retrying.",
      );
    } finally {
      setBusy(false);
    }
  }
  const action = (path, status) => (
    <button
      key={status}
      onClick={() =>
        write(path, "PUT", { status }, verbs[status] + " this record?")
      }
    >
      {verbs[status]}
    </button>
  );
  const form = (label, submit, fields) => (
    <form
      className="inline-form"
      onSubmit={async (e) => {
        e.preventDefault();
        const el = e.currentTarget;
        if ((await submit(new FormData(el))) && label !== "Update profile")
          el.reset();
      }}
    >
      {fields}
      <button className="primary">{label}</button>
    </form>
  );
  const filter = (
    <input
      type="search"
      placeholder="Search by name"
      aria-label="Search by name"
      value={query}
      onChange={(e) => search(e.target.value)}
    />
  );
  const matches = (name) =>
    name.toLowerCase().includes(query.trim().toLowerCase());
  const rooms = (items) => (
    <div className="classrooms">
      <Rows
        items={items}
        empty={query ? "No rooms match your search" : "No classrooms yet"}
        hint={
          query
            ? "Try another building or room."
            : principal
              ? "Add a building and classroom to start mapping coverage."
              : "Ask your principal to assign a classroom."
        }
      >
        {(r) => (
          <>
            <DoorOpen size={21} />
            <strong>
              {r.building_name} / {r.name}
            </strong>
            <span>{r.floor && "Floor " + r.floor}</span>
            <span>
              {r.devices.length
                ? "Assigned · " + r.devices.join(", ")
                : "No active assignment"}
            </span>
            {r.attention.length > 0 && (
              <span className="pill attention">Review needed</span>
            )}
            <button onClick={() => navigate(page, r.id)}>View classroom</button>
          </>
        )}
      </Rows>
    </div>
  );
  const requests = (items) => (
    <Rows
      items={items}
      empty={
        page === "overview" ? "No installations waiting" : "No sensor requests"
      }
      hint={
        operator
          ? "Approved requests will be ready to install here."
          : "Requests and installation decisions will appear here."
      }
    >
      {(r) => (
        <>
          <strong>
            {r.school_name} · {r.building_name} / {r.room_name}
          </strong>
          <span>
            #{r.id} · <span className={"state " + r.status}>{r.status}</span> ·{" "}
            {new Date(r.requested_at).toLocaleDateString()}
          </span>
          {principal &&
            r.status === "requested" &&
            ["approved", "rejected"].map((s) =>
              action("sensor-requests/" + r.id, s),
            )}
          {operator &&
            r.status === "approved" &&
            form(
              "Install",
              (f) =>
                write(
                  "sensor-requests/" + r.id,
                  "PUT",
                  {
                    status: "installed",
                    device_name: f.get("device_name").trim(),
                  },
                  "Install this sensor in " + r.room_name + "?",
                ),
              <input
                aria-label="Device name"
                placeholder="Device name"
                maxLength={64}
                name="device_name"
                required
                pattern="[A-Za-z0-9_.\-]+"
              />,
            )}
        </>
      )}
    </Rows>
  );
  return (
    <section className="ops">
      <div className="record intro">
        <div>
          <h1>{labels[page]}</h1>
          <p>{descriptions[page]}</p>
        </div>
        <button
          onClick={() => {
            refresh((v) => v + 1);
            setNotice("");
            setLink("");
          }}
        >
          <RefreshCw size={15} /> Refresh
        </button>
      </div>
      {notice && <p role="status">{notice}</p>}
      {link && (
        <label>
          Share privately once
          <input readOnly value={link} onFocus={(e) => e.target.select()} />
        </label>
      )}
      <fieldset
        className={
          ["overview", "alerts", "people", "profile"].includes(page) ? "flat" : ""
        }
        disabled={busy}
      >
        {page === "overview" &&
          source("schools", ({ schools }) => (
            <>
              <div className="metrics">
                {[
                  [Clock3, "pending", "attention"],
                  [CircleCheck, "active", "success"],
                  [Pause, "suspended", "urgent"],
                  [CircleX, "rejected", ""],
                ].map(([Icon, status, tone]) => (
                  <button
                    key={status}
                    className="metric"
                    onClick={() => navigate("schools", null, status)}
                  >
                    <span className={"metric-icon " + tone}>
                      <Icon size={21} />
                    </span>
                    {status} schools
                    <strong>
                      {schools.filter((s) => s.status === status).length}
                    </strong>
                  </button>
                ))}
              </div>
              <section className="card">
                <h2>
                  <ShieldAlert size={20} />
                  School alerts, last 30 days
                  <button onClick={() => navigate("alerts")}>View by school</button>
                </h2>
                <OversightSummary version={version} />
              </section>
              <div className="split">
                <section className="card">
                  <h2>
                    <School size={20} />
                    Awaiting approval
                    <button onClick={() => navigate("schools")}>
                      All schools
                    </button>
                  </h2>
                  <Rows
                    items={schools.filter((s) => s.status === "pending")}
                    empty="All applications reviewed"
                    hint="New school registrations will appear here for your decision."
                  >
                    {(s) => (
                      <>
                        <strong className="identity-block">
                          {s.name}
                          <small>{s.address}</small>
                        </strong>
                        <button onClick={() => navigate("schools", s.id)}>
                          Review application
                        </button>
                      </>
                    )}
                  </Rows>
                </section>
                <section className="card">
                  <h2>
                    <Radio size={20} />
                    Ready for installation
                    <button onClick={() => navigate("deployments")}>
                      View queue
                    </button>
                  </h2>
                  {source("sensor-requests", (data) =>
                    requests(
                      data.requests.filter((r) => r.status === "approved"),
                    ),
                  )}
                </section>
              </div>
              <section className="card">
                <h2>
                  <Server size={20} />
                  Platform services
                </h2>
                {source("platform/system", (data) => (
                  <Diagnostics data={data} />
                ))}
              </section>
              <div className="routes">
                {[
                  [Radio, "devices", "Device inventory"],
                  [Server, "system", "Service diagnostics"],
                  [History, "log", "Audit history"],
                ].map(([Icon, id, name]) => (
                  <button key={id} onClick={() => navigate(id)}>
                    <Icon size={18} />
                    {name}
                    <ArrowRight size={16} />
                  </button>
                ))}
              </div>
            </>
          ))}
        {operator && page === "alerts" && (
          <Oversight version={version} detail={detail} navigate={navigate} />
        )}
        {page === "schools" &&
          (detail
            ? source("schools/" + detail, (s) => (
                <>
                  <button onClick={() => navigate("schools")}>
                    All schools
                  </button>
                  <h2>{s.name}</h2>
                  <p>
                    {s.address} · {s.status}
                  </p>
                  <p>
                    Retention {s.retention_days} days · Minimum severity{" "}
                    {s.min_level}
                  </p>
                  {(transitions[s.status] || []).map((status) =>
                    action("schools/" + s.id + "/status", status),
                  )}
                </>
              ))
            : source("schools", ({ schools }) => (
                <>
                  <div className="directory">
                    {filter}
                    <select
                      aria-label="School status"
                      value={schoolStatus}
                      onChange={(e) =>
                        navigate("schools", null, e.target.value)
                      }
                    >
                      {[
                        "all",
                        "pending",
                        "active",
                        "suspended",
                        "rejected",
                      ].map((v) => (
                        <option key={v} value={v}>
                          {v === "all" ? "All statuses" : v}
                        </option>
                      ))}
                    </select>
                  </div>
                  <Rows
                    items={schools.filter(
                      (s) =>
                        matches(s.name) &&
                        (schoolStatus === "all" || s.status === schoolStatus),
                    )}
                    empty="No schools in this view"
                    hint="Check your filters or wait for new applications."
                  >
                    {(s) => (
                      <>
                        <School size={19} />
                        <strong className="identity-block">
                          {s.name}
                          <small>{s.address}</small>
                        </strong>
                        <small>
                          Registered{" "}
                          {new Date(s.created_at).toLocaleDateString()}
                        </small>
                        <span className={"state " + s.status}>{s.status}</span>
                        <button onClick={() => navigate("schools", s.id)}>
                          View school
                        </button>
                      </>
                    )}
                  </Rows>
                </>
              )))}
        {operator &&
          page === "devices" &&
          source("platform/devices", ({ devices }) => (
            <>
              {filter}
              <p>
                Up to 200 devices. Assignment does not establish connectivity.
              </p>
              <Rows
                empty="No devices in this view"
                hint="Check your search or install an approved sensor from Deployments."
                items={devices.filter((d) => matches(d.name))}
              >
                {(d) => (
                  <>
                    <Radio size={20} />
                    <strong>{d.name}</strong>
                    <span>
                      {d.room_id
                        ? [d.school, d.building, d.room].join(" / ")
                        : "Unassigned"}{" "}
                      · {d.status}
                    </span>
                    {d.room_id && (
                      <button
                        onClick={() =>
                          write(
                            "devices/" + encodeURIComponent(d.name) + "/room",
                            "DELETE",
                            null,
                            "Stop the edge and drain the queue first. Unlink " +
                              d.name +
                              " from " +
                              d.room +
                              "?",
                          )
                        }
                      >
                        Unlink
                      </button>
                    )}
                  </>
                )}
              </Rows>
            </>
          ))}
        {page === "system" &&
          source("platform/system", (data) => (
            <>
              <h2>
                <Server size={20} />
                Service status
              </h2>
              <Diagnostics data={data} />
              <p>
                Refresh for the latest snapshot. Unknown means the service has
                not reported a value.
              </p>
            </>
          ))}
        {page === "log" &&
          source("platform/audit", (data) => (
            <>
              <p>Latest 100 school and deployment actions</p>
              <Rows
                items={data.entries}
                empty="No platform changes yet"
                hint="School and installation actions will be recorded here."
              >
                {(r) => (
                  <>
                    <History size={19} />
                    <strong>{r.action}</strong>
                    {r.username} · {new Date(r.at).toLocaleString()}
                  </>
                )}
              </Rows>
            </>
          ))}
        {(page === "deployments" ||
          page === "requests" ||
          (page === "devices" && principal)) && (
          <>
            {!operator &&
              source("rooms", ({ rooms }) =>
                rooms.length ? (
                  form(
                    "Request sensor",
                    (f) =>
                      write("sensor-requests", "POST", {
                        room_id: Number(f.get("room")),
                      }),
                    <select name="room" aria-label="Classroom">
                      {rooms.map((r) => (
                        <option key={r.id} value={r.id}>
                          {r.building_name} / {r.name}
                        </option>
                      ))}
                    </select>,
                  )
                ) : (
                  <Empty icon={DoorOpen} title="No classrooms available">
                    {principal
                      ? "Create classrooms in Campus before requesting sensors."
                      : "Ask your principal to assign a classroom first."}
                  </Empty>
                ),
              )}
            <h2>
              <Radio size={19} />
              Sensor requests
            </h2>
            {source("sensor-requests", (data) => requests(data.requests))}
          </>
        )}
        {["campus", "rooms"].includes(page) && (
          <>
            {principal &&
              !detail &&
              source("buildings", ({ buildings }) => (
                <div className="room-setup">
                  <div>
                    <h2>
                      <School size={19} />
                      Buildings
                    </h2>
                    {form(
                      "Add building",
                      (f) => write("buildings", "POST", Object.fromEntries(f)),
                      <input
                        name="name"
                        required
                        placeholder="Building name"
                        aria-label="Building name"
                      />,
                    )}
                  </div>
                  <div>
                    <h2>
                      <DoorOpen size={19} />
                      New classroom
                    </h2>
                    {!buildings.length ? (
                      <p>Add your first building to create a classroom.</p>
                    ) : (
                      form(
                        "Add classroom",
                        (f) => write("rooms", "POST", Object.fromEntries(f)),
                        <>
                          <select aria-label="Building" name="building_id">
                            {buildings.map((b) => (
                              <option key={b.id} value={b.id}>
                                {b.name}
                              </option>
                            ))}
                          </select>
                          <input
                            name="floor"
                            placeholder="Floor"
                            aria-label="Floor"
                          />
                          <input
                            name="name"
                            required
                            placeholder="Room name"
                            aria-label="Room name"
                          />
                        </>,
                      )
                    )}
                  </div>
                </div>
              ))}
            {source("campus", (data) => {
              const room = data.rooms.find((r) => r.id === detail);
              return detail ? (
                <>
                  <button onClick={() => navigate(page)}>All classrooms</button>
                  {room ? (
                    <>
                      <h2>
                        {room.building_name} / {room.name}
                      </h2>
                      <p>
                        {room.floor && "Floor " + room.floor} ·{" "}
                        {room.devices.join(", ") ||
                          "No active sensor assignment"}
                      </p>
                      {room.attention.length > 0 && (
                        <>
                          <h2>Latest unresolved incidents</h2>
                          {room.attention.map((id) => (
                            <button
                              key={id}
                              onClick={() => navigate("incidents", id)}
                            >
                              Open incident #{id}
                            </button>
                          ))}
                        </>
                      )}
                      {form("Request sensor", () =>
                        write("sensor-requests", "POST", { room_id: room.id }),
                      )}
                      {source("sensor-requests", (data) =>
                        requests(
                          data.requests.filter((r) => r.room_id === detail),
                        ),
                      )}
                    </>
                  ) : (
                    <p>Classroom unavailable</p>
                  )}
                </>
              ) : (
                <>
                  <h2>
                    <DoorOpen size={19} />
                    Classrooms
                  </h2>
                  <p>
                    Up to 200 rooms · Assignment does not confirm connectivity
                  </p>
                  {filter}
                  {rooms(
                    data.rooms.filter((r) =>
                      matches(r.name + " " + r.building_name),
                    ),
                  )}
                </>
              );
            })}
          </>
        )}
        {page === "people" && (
          <div className="split">
            <section className="card">
              <h2>
                <Mail size={19} />
                Teacher invitations
              </h2>
              <p>
                Share the private link with one teacher. It can be used once.
              </p>
              {form(
                "Invite teacher",
                (f) => write("invites", "POST", Object.fromEntries(f)),
                <input
                  name="email"
                  type="email"
                  placeholder="Teacher email"
                  aria-label="Teacher email"
                  required
                />,
              )}
              {source("invites", (data) => (
                <Rows
                  items={data.invites.filter(
                    (i) => !i.used_at && Date.parse(i.expires_at) > Date.now(),
                  )}
                  empty="No pending invitations"
                  hint="Unused invitations appear here until they expire."
                >
                  {(i) => (
                    <>
                      <strong>{i.email}</strong>Expires{" "}
                      {new Date(i.expires_at).toLocaleString()}
                      <button
                        onClick={() =>
                          write(
                            "invites/" + i.id,
                            "DELETE",
                            null,
                            "Revoke this invitation?",
                          )
                        }
                      >
                        Revoke
                      </button>
                    </>
                  )}
                </Rows>
              ))}
            </section>
            <section className="card">
              <h2>
                <Users size={19} />
                Teachers
              </h2>
              <p>Teachers only receive alerts for assigned classrooms.</p>
              {filter}
              {source("staff", (data) =>
                source("rooms", ({ rooms }) => (
                  <Rows
                    items={data.staff.filter((t) =>
                      matches(t.full_name + " " + t.username),
                    )}
                    empty={query ? "No teachers match" : "No teachers yet"}
                    hint={
                      query
                        ? "Search by username or full name."
                        : "Teachers will appear after accepting an invitation."
                    }
                  >
                    {(t) => {
                      const path = "staff/" + encodeURIComponent(t.username);
                      return (
                        <>
                          <strong className="identity-block">
                            {t.full_name}
                            <small>@{t.username}</small>
                          </strong>
                          <span className={"state " + t.status}>
                            {t.status}
                          </span>
                          {action(
                            path + "/status",
                            t.status === "active" ? "disabled" : "active",
                          )}
                          <details key={version}>
                            <summary>Assignments ({t.rooms.length})</summary>
                            {form(
                              "Save rooms",
                              (f) =>
                                write(
                                  path + "/rooms",
                                  "PUT",
                                  { room_ids: f.getAll("id").map(Number) },
                                  "Replace classroom access?",
                                ),
                              rooms.map((r) => (
                                <label key={r.id}>
                                  <input
                                    type="checkbox"
                                    name="id"
                                    value={r.id}
                                    defaultChecked={t.rooms.some(
                                      (x) => x.id === r.id,
                                    )}
                                  />
                                  {r.building_name} / {r.name}
                                </label>
                              )),
                            )}
                          </details>
                        </>
                      );
                    }}
                  </Rows>
                )),
              )}
            </section>
          </div>
        )}
        {principal &&
          page === "devices" &&
          source("campus", (data) => (
            <>
              <h2>Classroom assignments</h2>
              <Rows
                items={data.rooms}
                empty="No classrooms to display"
                hint="Create classrooms in Campus to view assignments."
              >
                {(r) => (
                  <>
                    <strong>
                      {r.building_name} / {r.name}
                    </strong>
                    {r.devices.join(", ") || "No active assignment"}
                    <button onClick={() => navigate("campus", r.id)}>
                      View classroom
                    </button>
                  </>
                )}
              </Rows>
            </>
          ))}
        {page === "profile" &&
          source("profile", (p) => (
            <div className="split account">
              <section className="card">
                <h2>
                  {p.username} · {p.role}
                </h2>
                {form(
                  "Update profile",
                  (f) => write("profile", "PUT", Object.fromEntries(f)),
                  <>
                    <label>
                      Full name{" "}
                      <input
                        name="full_name"
                        aria-label="Full name"
                        placeholder="Full name"
                        minLength={2}
                        maxLength={120}
                        defaultValue={p.full_name || ""}
                        required
                      />
                    </label>
                    <label>
                      Email{" "}
                      <input
                        name="email"
                        aria-label="Email"
                        type="email"
                        placeholder="Email"
                        defaultValue={p.email || ""}
                        required
                      />
                    </label>
                  </>,
                )}
              </section>
              <section className="card">
                <h2>Change password</h2>
                <p>Choose at least 12 characters.</p>
                {form(
                  "Change password",
                  (f) =>
                    write("profile/password", "PUT", Object.fromEntries(f)),
                  <>
                    <label>
                      Current password{" "}
                      <input
                        autoComplete="current-password"
                        name="current_password"
                        type="password"
                        placeholder="Current password"
                        aria-label="Current password"
                        required
                      />
                    </label>
                    <label>
                      New password{" "}
                      <input
                        autoComplete="new-password"
                        name="new_password"
                        type="password"
                        placeholder="New password"
                        aria-label="New password"
                        minLength={12}
                        required
                      />
                    </label>
                  </>,
                )}
              </section>
            </div>
          ))}
      </fieldset>
    </section>
  );
}
