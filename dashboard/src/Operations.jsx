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

function Rows({ items, children }) {
  return items.length ? (
    items.map((item, i) => (
      <div className="record" key={item.id ?? item.username + i}>
        {children(item)}
      </div>
    ))
  ) : (
    <p className="pad">No matching records.</p>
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

export default function Operations({ page, user, detail, navigate }) {
  const [version, refresh] = useState(0),
    [query, search] = useState("");
  const [busy, setBusy] = useState(false),
    [notice, setNotice] = useState(""),
    [link, setLink] = useState("");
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
        if (await submit(new FormData(el))) el.reset();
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
      <Rows items={items}>
        {(r) => (
          <>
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
    <Rows items={items}>
      {(r) => (
        <>
          <strong>
            {r.school_name} · {r.building_name} / {r.room_name}
          </strong>
          <span>
            #{r.id} · {r.status} ·{" "}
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
        <h1>{labels[page]}</h1>
        <button
          onClick={() => {
            refresh((v) => v + 1);
            setNotice("");
            setLink("");
          }}
        >
          Refresh
        </button>
      </div>
      {notice && <p role="status">{notice}</p>}
      {link && (
        <label>
          Share privately once
          <input readOnly value={link} onFocus={(e) => e.target.select()} />
        </label>
      )}
      <fieldset disabled={busy}>
        {page === "overview" &&
          source("schools", ({ schools }) => (
            <>
              <div className="metrics">
                {["pending", "active", "suspended", "rejected"].map(
                  (status) => (
                    <div className="metric" key={status}>
                      {status}
                      <strong>
                        {schools.filter((s) => s.status === status).length}
                      </strong>
                    </div>
                  ),
                )}
              </div>
              <h2>Awaiting approval</h2>
              <Rows items={schools.filter((s) => s.status === "pending")}>
                {(s) => (
                  <>
                    <strong>{s.name}</strong>
                    <button onClick={() => navigate("schools", s.id)}>
                      Review application
                    </button>
                  </>
                )}
              </Rows>
              <h2>Ready for installation</h2>
              {source("sensor-requests", (data) =>
                requests(data.requests.filter((r) => r.status === "approved")),
              )}
            </>
          ))}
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
                  {filter}
                  <Rows items={schools.filter((s) => matches(s.name))}>
                    {(s) => (
                      <>
                        <strong>{s.name}</strong>
                        <span>{s.status}</span>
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
              <Rows items={devices.filter((d) => matches(d.name))}>
                {(d) => (
                  <>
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
          source("platform/system", (data) =>
            Object.entries(data).map(([k, v]) => (
              <div className="record" key={k}>
                <strong>{k.replaceAll("_", " ")}</strong>
                {v == null ? "Unknown" : String(v)}
              </div>
            )),
          )}
        {page === "log" &&
          source("platform/audit", (data) => (
            <>
              <p>Latest 100 school and deployment actions</p>
              <Rows items={data.entries}>
                {(r) => (
                  <>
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
                  <p>No classrooms available.</p>
                ),
              )}
            <h2>Sensor requests</h2>
            {source("sensor-requests", (data) => requests(data.requests))}
          </>
        )}
        {["campus", "rooms"].includes(page) && (
          <>
            {principal &&
              !detail &&
              source("buildings", ({ buildings }) => (
                <>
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
                  {buildings.length > 0 &&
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
                    )}
                </>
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
                  <h2>Classrooms</h2>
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
          <>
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
              <Rows items={data.invites.filter((i) => !i.used_at)}>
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
            <h2>Teachers</h2>
            {source("staff", (data) =>
              source("rooms", ({ rooms }) => (
                <Rows items={data.staff}>
                  {(t) => {
                    const path = "staff/" + encodeURIComponent(t.username);
                    return (
                      <>
                        <strong>
                          {t.full_name} · {t.username}
                        </strong>
                        {t.status}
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
          </>
        )}
        {principal &&
          page === "devices" &&
          source("campus", (data) => (
            <>
              <h2>Classroom assignments</h2>
              <Rows items={data.rooms}>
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
            <>
              <h2>
                {p.username} · {p.role}
              </h2>
              {form(
                "Update profile",
                (f) => write("profile", "PUT", Object.fromEntries(f)),
                <>
                  <input
                    name="full_name"
                    aria-label="Full name"
                    placeholder="Full name"
                    defaultValue={p.full_name}
                    required
                  />
                  <input
                    name="email"
                    aria-label="Email"
                    type="email"
                    placeholder="Email"
                    defaultValue={p.email || ""}
                    required
                  />
                </>,
              )}
              {form(
                "Change password",
                (f) => write("profile/password", "PUT", Object.fromEntries(f)),
                <>
                  <input
                    name="current_password"
                    type="password"
                    placeholder="Current password"
                    aria-label="Current password"
                    required
                  />
                  <input
                    name="new_password"
                    type="password"
                    placeholder="New password"
                    aria-label="New password"
                    minLength={12}
                    required
                  />
                </>,
              )}
            </>
          ))}
      </fieldset>
    </section>
  );
}
