const $ = (s) => document.querySelector(s),
  i = (n) => icons[n] || "",
  pages = {
    public: "Public website",
    operator: "Operator",
    principal: "Principal",
    teacher: "Teacher",
    campus: "Campus Explorer",
    incident: "Investigation",
  },
  nav = {
    operator: [
      "Overview",
      "Schools",
      "Deployments",
      "Devices",
      "System",
      "Audit",
    ],
    principal: [
      "Overview",
      "Incidents",
      "Campus",
      "People",
      "Devices",
      "Reports",
    ],
    teacher: ["Overview", "My Classrooms", "Incidents", "Requests"],
  };
const btn = (a, t, c = "", icon = "") =>
    `<button data-do="${a}" class="${c}">${i(icon)}${t}</button>`,
  ic = (a, n, l, c = "") =>
    `<button data-do="${a}" class="icon ${c}" aria-label="${l}" title="${l}">${i(n)}</button>`,
  tag = (t, c = "") =>
    `<span class="tag ${c}"><span class="dot"></span>${t}</span>`,
  tile = (n) => `<span class="tile">${i(n)}</span>`,
  line = (a, n, t, s, r = "", active = false) =>
    btn(
      a,
      `${n ? tile(n) : ""}<span class="grow"><strong>${t}</strong><small>${s}</small></span>${r}${i("ChevronRight")}`,
      "line " + (active ? "active" : ""),
    ),
  panel = (t, b, r = "") =>
    `<section class="panel"><div class="between head"><h2>${t}</h2>${r}</div>${b}</section>`,
  opt = (ar, v) =>
    ar
      .map((x) => `<option ${x === v ? "selected" : ""}>${x}</option>`)
      .join(""),
  sel = (id, label, ar, v) =>
    `<select id="${id}" aria-label="${label}">${opt(ar, v)}</select>`,
  title = (t, s, r = "") =>
    `<div class="between title"><div><h1>${t}</h1><p>${s}</p></div>${r}</div>`,
  escapeText = (s) =>
    s
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;"),
  search = (t) =>
    `<label class="filter">${i("Search")}<input type="search" id="searchBox" aria-label="${t}" placeholder="${t}" value="${escapeText(query)}"></label>`,
  matches = (t) => t.toLowerCase().includes(query.trim().toLowerCase()),
  empty = (t, s = "", b = "") =>
    `<div class="empty">${i("Info")}<h2>${t}</h2><p>${s}</p>${b}</div>`,
  none = () =>
    empty(
      "No matches",
      "Try a different filter.",
      btn("clear", "Clear filters", "outline"),
    ),
  school = "Meranti School",
  date = "18 Nov 2026 · 10:30 MYT",
  modal = $("#modal"),
  scene = $("#scene"),
  scenario = $("#scenario");
scene.innerHTML = Object.entries(pages)
  .map(([k, v]) => `<option value="${k}">${v}</option>`)
  .join("");
$("#reset").innerHTML = i("RefreshCw");
const rooms = ["1A", "1B", "1C", "1D", "1E", "1F", "2A", "2B", "Art", "Music"],
  building = (r) => (r < 8 ? "North Block" : "Arts Block"),
  floor = (r) => (r < 6 ? "Level 1" : r < 8 ? "Level 2" : "Unspecified"),
  room = (r) => `Room ${rooms[r]}`,
  device = (r) => "CG-" + (214 + r),
  assigned = [0, 2, 5];
let cases,
  requests,
  schools,
  role,
  page,
  state,
  query,
  filter,
  selected,
  block,
  level,
  place,
  compact,
  detail,
  period,
  seen,
  audit,
  returnY,
  player,
  mediaUrl,
  clock;
function reset() {
  cases = [
    "Call for help",
    "Sudden impact",
    "Raised voices",
    "Sudden impact",
    "Call for help",
    "Raised voices",
    "Sudden impact",
    "Raised voices",
    "Sudden impact",
  ].map((name, j) => ({
    name,
    r: [0, 2, 6, 4, 8, 0, 3, 4, 2][j],
    day: [18, 18, 17, 16, 16, 14, 13, 12, 10][j],
    time: [
      "10:24",
      "09:12",
      "14:36",
      "13:11",
      "08:45",
      "12:12",
      "13:28",
      "08:15",
      "10:02",
    ][j],
    high: [0, 4].includes(j),
    status: j === 0 ? "New" : j < 3 ? "Under review" : "Resolved",
    staff: j === 0 ? "Unassigned" : "N. Lim",
    history:
      j === 0
        ? []
        : [j < 3 ? "N. Lim began review" : "N. Lim resolved the case"],
    j,
  }));
  requests = [
    { r: 5, status: "Pending", id: 41 },
    { r: 7, status: "Approved", id: 40 },
  ];
  schools = ["Cedar Grove School", "Seri Bayu Academy", "Taman Ria School"].map(
    (name) => ({ name, status: "Pending" }),
  );
  audit = [
    "09:10 · N. Lim approved request #40",
    "08:45 · A. Tan requested a sensor for 1F",
  ];
  seen = {};
  period = 7;
  clock = 30;
  go(location.hash.slice(1));
}
function go(k, keep = false) {
  page = Object.hasOwn(pages, k) ? k : "public";
  if (!keep) role = nav[page] ? page : "principal";
  scene.value = page;
  query = "";
  filter = "All";
  state = "Default";
  block = "North Block";
  level = "Level 1";
  place = 0;
  compact = matchMedia("(max-width:760px)").matches;
  selected = 0;
  detail = !keep;
  returnY = 0;
  scenario.innerHTML = opt(
    [
      "Default",
      "Loading",
      "Empty",
      "Offline",
      "Restricted",
      ...(page === "incident"
        ? ["No grant", "Expired", "Unsupported", "Conflict"]
        : []),
    ],
    state,
  );
  history.replaceState(null, "", "#" + page);
  render(true);
}
const brand = () =>
  btn(
    "home",
    `<svg viewBox="0 0 36 40" aria-hidden="true"><path d="M18 1 34 7v12Q33 32 18 39 3 32 2 19V7Z" fill="#153d32"/><path d="M8 19h4l2-6 4 14 4-17 2 9h4" stroke="#baf0ce" fill="none" stroke-width="2.4" stroke-linejoin="round"/></svg>ClassGuard`,
    "brand",
  );
const publicLinks = () =>
  ["How it works", "For schools", "Privacy", "FAQ"]
    .map((t, j) => btn("jump:" + j, t))
    .join("");
function header() {
  let pub = page === "public",
    active =
      page === "incident"
        ? "Incidents"
        : page === "campus"
          ? "Campus"
          : "Overview";
  return `<header><div class="wrap bar">${brand()}${pub ? `<span class="grow"></span><nav class="inline publicnav wide">${publicLinks()}</nav><span class="grow"></span>${btn("signin", "Sign in") + btn("register", "Register school", "primary wide")}` : `<span class="context">${role === "operator" ? "Platform operations" : school}<span class="mobile"> · ${state === "Default" ? "Connected" : state}</span></span><span class="grow"></span><span class="wide">${state === "Default" ? tag("Connected", "good") : tag(state === "Offline" ? "Disconnected" : "Review state")}</span>${ic("alerts", "Bell", "Notifications", seen[role] ? "" : "unread") + btn("profile", role === "operator" ? "SK" : role === "teacher" ? "AT" : "NL", "avatar")}`}${ic("menu", "Menu", "Navigation", "mobile")}</div>${pub ? "" : `<nav class="wrap navbar">${nav[role].map((t) => btn("nav:" + t, t, t === active ? "active" : "")).join("")}</nav>`}</header>`;
}
function landing() {
  return `<div class="wrap hero"><div><div class="eyebrow">ClassGuard &nbsp; / &nbsp; School safety</div><h1>A clearer signal for school safety.</h1><p>Bring classroom alerts, sensor status and staff follow-up into one place. Keep everyday audio on the device.</p><div class="cluster">${btn("register", "Register your school " + i("ArrowRight"), "primary") + btn("jump:0", "How it works", "outline")}</div></div><div class="photo"><img src="classroom.webp" alt="Illustrative empty classroom in daylight"><div class="caption inline">${tile("ShieldCheck")}<div><strong>Local screening</strong><p style="font-size:13px">Only flagged clips go to the private server.</p></div></div></div></div>
<section class="light section" id="s0"><div class="wrap"><h2>From a sound to a staff decision</h2><div class="grid">${[
    [
      "AudioLines",
      "Screen in the classroom",
      "A microphone and Jetson edge device check sounds and optional speech locally. Ordinary audio rolls out of memory.",
    ],
    [
      "Server",
      "Check the candidate",
      "A private broker sends the selected clip to a local verification server. Whisper and rules flag potential concerns.",
    ],
    [
      "Users",
      "Put staff in control",
      "Authorised staff check context, acknowledge alerts and document outcomes. Detection can miss events or raise false alarms.",
    ],
  ]
    .map(([n, t, s]) => `<article>${tile(n)}<h3>${t}</h3><p>${s}</p></article>`)
    .join("")}</div></div></section>
<section class="wrap section" id="s1"><h2>One campus, different responsibilities</h2><div class="grid">${["operator", "principal", "teacher"].map((k, j) => `<article><h3>${pages[k]}</h3><p>${["Coordinate installations and service recovery.", "Review incidents and check classroom coverage.", "Follow up on alerts in assigned rooms."][j]}</p>${btn("go:" + k, "Preview workspace " + i("ArrowRight"), "link")}</article>`).join("")}</div></section>
<section class="light section" id="s2"><div class="wrap"><h2>Who can review evidence?</h2><p>School and classroom limits apply. Audio requires additional permission. Encrypted evidence expires under the retention policy. AI assessments require human review.</p></div></section>
<section class="wrap section" id="s3"><h2>Frequently asked questions</h2><details><summary>How does my school join?</summary><p>Submit a school application. An operator checks it before principal activation.</p>${btn("register", "Register school", "link")}</details><details><summary>Already invited?</summary>${btn("invite", "Review invitation", "link")}</details><details><summary>About ClassGuard and contact</summary><p>ClassGuard is a CAT304 school safety project at USM. Contact your school administrator for access. The public enquiries address is pending confirmation.</p></details></section>`;
}
const installed = (r) =>
    !requests.some((x) => x.r === r && x.status !== "Installed"),
  health = (r) =>
    !installed(r)
      ? "Unassigned"
      : r === 1
        ? "Offline"
        : r === 4
          ? "Degraded"
          : (r === 9 || requests.some(x => x.r === r))
            ? "Unknown"
            : "Online",
  badge = (r) =>
    tag(
      health(r),
      { Offline: "bad", Online: "good", Degraded: "warn" }[health(r)],
    ),
  last = (r) =>
    !installed(r) || (r === 9 || requests.some(x => x.r === r))
      ? "No contact"
      : r === 1
        ? "Last seen 08:14"
        : "Last seen 10:29";
const openCase = (c) => !["Resolved", "False positive"].includes(c.status),
  scope = () =>
    cases.filter((c) => role !== "teacher" || assigned.includes(c.r)),
  casesAt = (r) => scope().filter((c) => c.r === r && openCase(c)),
  stamp = (c) => c.day + " Nov · " + c.time,
  caseLine = (c) =>
    line(
      "case:" + c.j,
      "",
      c.name,
      room(c.r) + " · " + stamp(c),
      tag(c.high ? "High" : "Medium", c.high ? "bad" : "warn"),
      page === "incident" && selected === c.j,
    );
function requestLine(x) {
  return line(
    "request:" + x.id,
    "Radio",
    "#" + x.id + " · " + room(x.r),
    building(x.r) + " · " + school,
    tag(
      x.status,
      x.status === "Pending" ? "warn" : x.status === "Rejected" ? "" : "good",
    ),
  );
}
const exceptions = () => rooms.map((_, r) => r).filter(r => installed(r) && health(r) !== "Online");
function operator() {
  let entries = schools
    .map((x, j) => ({ ...x, j, type: "School" }))
    .concat(
      requests
        .filter((x) => ["Approved", "Installed"].includes(x.status))
        .map((x) => ({
          ...x,
          name: school + " · " + room(x.r),
          type: "Install",
        })),
    )
    .filter(
      (x) =>
        matches(x.name + " " + x.type + " " + (x.id || "")) &&
        (filter === "All" || filter === x.type),
    );
  return (
    title(
      "Operations",
      "Platform workspace · " + date,
      btn("nav:Devices", "Device inventory", "outline", "Radio"),
    ) +
    `<div class="columns"><div class="stack">${panel("Service exceptions", exceptions().map((r) => line("sensor:" + r, "Radio", device(r) + " · " + room(r), school + " · " + last(r), badge(r))).join(""), tag(exceptions().length + " to check", "warn"))}
${panel("School & installation queue", `<div class="cluster head">${search("Search queue") + sel("filter", "Request type", ["All", "School", "Install"], filter)}</div><div class="line oprow listhead"><span>School / room</span><span>Request</span><span>Status</span><span>Details</span></div>` + (entries.map((x) => btn(x.type === "School" ? "school:" + x.j : "request:" + x.id, `<strong>${x.name}</strong><span>${x.type === "School" ? "Registration" : "Install #" + x.id}</span>${tag(x.status, x.status === "Pending" ? "warn" : "")}<span class="link">View →</span>`, "line oprow")).join("") || none()))}</div><aside class="stack">${
      panel(
        "Platform services",
        ["Private MQTT", "Verification server", "PostgreSQL"]
          .map(
            (t) =>
              `<div class="line"><span class="grow">${t}</span>${tag("Online", "good")}</div>`,
          )
          .join(""),
        btn("nav:System", "Diagnostics", "link"),
      ) +
      panel(
        "Recent activity",
        audit
          .filter((t) => !t.includes("requested"))
          .map((t) => `<div class="line">${t}</div>`)
          .join(""),
        btn("nav:Audit", "Audit", "link"),
      )
    }</aside></div>`
  );
}
function principal() {
  let list = cases.filter((c) => c.day > 18 - period),
    pending = list.filter(openCase),
    count = rooms.filter((_, r) => installed(r)).length;
  return (
    title(
      "School overview",
      school + " · Through " + date,
      sel(
        "period",
        "Reporting period",
        ["Today", "Last 7 days", "Last 14 days"],
        period === 1 ? "Today" : "Last " + period + " days",
      ),
    ) +
    `<div class="stats">${[
      ["Detected", list.length, "Activity"],
      ["Unresolved", pending.length, "Clock3"],
      ["High priority", pending.filter((c) => c.high).length, "Flag"],
      ["Closed", list.length - pending.length, "CheckCircle2"],
    ]
      .map(([t, v, n], j) =>
        btn(
          "metric:" + j,
          `<span class="inline">${i(n)}${t}</span><b class="${j === 2 && v ? "red" : ""}">${v}</b>`,
          "stat",
        ),
      )
      .join("")}</div>
<div class="columns"><div class="stack">${
      panel(
        "Needs attention",
        pending.map(caseLine).join("") || empty("No open cases in this period"),
        btn("nav:Incidents", "All incidents →", "link"),
      ) +
      panel(
        "Incident activity",
        `<div class="pad"><p>Detected events by day · November 2026, MYT</p><div class="chart">${Array.from(
          { length: period },
          (_, j) => {
            let d = 19 - period + j,
              v = list.filter((c) => c.day === d).length;
            return `<button data-do="day:${d}" title="${d} Nov · ${v} detected" aria-label="${d} November, ${v} detected">${v}<i style="height:${v * 48 + 1}px"></i>${d}</button>`;
          },
        ).join("")}</div></div>`,
      )
    }</div><aside class="stack">${panel("Campus coverage", `<div class="pad"><div class="eyebrow">Sensors installed · Now</div><span class="big">${count} / 10</span> rooms<div class="track"><div style="width:${count * 10}%"></div></div><p>${count - exceptions().length} online · 1 offline · 1 degraded · ${exceptions().length - 2} unknown</p><div class="sep">${btn("nav:Campus", "Explore campus " + i("ArrowRight"), "primary")}</div></div>`) + panel("Sensor requests", requests.map(requestLine).join(""))}</aside></div>`
  );
}
function teacher() {
  let list = scope().filter(openCase);
  return (
    title(
      "My day",
      "Assigned classrooms · " + date,
      btn("nav:Requests", "Sensor requests", "outline", "Radio"),
    ) +
    `<div class="columns"><div class="stack">${list.length ? `<section class="alert">${tag(list[0].high ? "High priority" : "Needs review", list[0].high ? "bad" : "warn")}<h2>${list[0].name}</h2><p>${room(list[0].r)} · ${stamp(list[0])} · ${list[0].status}</p>${btn("case:" + list[0].j, "Review incident " + i("ArrowRight"), "primary")}</section>` : empty("No outstanding reviews")}${panel("Other open incidents", list.slice(1).map(caseLine).join("") || empty("No other open cases"), btn("nav:Incidents", "All incidents →", "link"))}</div>${panel("My classrooms", assigned.map((r) => line("sensor:" + r, "School", room(r), installed(r) ? last(r) : "Sensor request", badge(r))).join(""))}</div>`
  );
}
function campus() {
  let rows = rooms
    .map((_, r) => r)
    .filter(
      (r) =>
        building(r) === block &&
        floor(r) === level &&
        matches(room(r) + (installed(r) ? device(r) : "")),
    );
  if (!rows.includes(place)) place = rows[0];
  let r = place;
  return (
    title(
      "Campus Explorer",
      school + " / " + block + " / " + level,
      btn(
        "layout",
        compact ? "Room grid" : "List view",
        "outline",
        compact ? "LayoutGrid" : "List",
      ),
    ) +
    `<div class="cluster title">${sel("building", "Building", ["North Block", "Arts Block"], block) + sel("floor", "Floor", block === "North Block" ? ["Level 1", "Level 2"] : ["Unspecified"], level) + search("Find room or sensor")}</div>
<div class="columns"><section><div class="between title"><h2>${level}</h2><small>${rows.length} rooms · ${date}</small></div><div class="${compact ? "panel" : "rooms"}">${
      rows
        .map((n) => {
          let summary =
            casesAt(n).length +
            " open · " +
            (installed(n) ? device(n) : "No device");
          return compact
            ? line("room:" + n, "", room(n), summary, badge(n), n === r)
            : btn(
                "room:" + n,
                `<div class="between"><strong>${rooms[n]}</strong>${i("ArrowUpRight")}</div><small>${summary}</small>${badge(n)}`,
                "room " + (n === r ? "active" : ""),
              );
        })
        .join("") || none()
    }</div><p class="space">Rooms are grouped by level. Positions do not represent a floor plan.</p></section>
${r === undefined ? "" : `<aside id="roomDetail" tabindex="-1" class="panel"><div class="pad"><div class="eyebrow">${block} / ${level}</div><div class="between"><h2>${room(r)}</h2>${badge(r)}</div><div class="sep">${line("sensor:" + r, "Radio", installed(r) ? device(r) : "No device", last(r))}</div><h3 class="sep">Open incidents</h3></div>${casesAt(r).map(caseLine).join("") || empty("No open cases")}</aside>`}</div>`
  );
}
const choices = ["All", "Unresolved", "High priority", "Closed", "Detected"];
function filtered() {
  return scope().filter(
    (c) =>
      matches(c.name + " " + room(c.r)) &&
      (filter === "All" ||
        (filter.endsWith(" Nov")
          ? filter === c.day + " Nov"
          : c.day > 18 - period &&
            {
              Unresolved: openCase(c),
              "High priority": openCase(c) && c.high,
              Closed: !openCase(c),
              Detected: true,
            }[filter])),
  );
}
function investigation() {
  let list = filtered();
  if (!list.some((c) => c.j === selected)) selected = list[0]?.j;
  let c = cases[selected];
  return (
    title(
      "Incidents",
      (role === "teacher" ? "Assigned rooms" : school) +
        " · " +
        (filter === "All"
          ? "10–18 Nov"
          : filter.endsWith(" Nov")
            ? filter
            : 19 - period + "–18 Nov") +
        " 2026 · MYT",
    ) +
    `<div class="split ${detail && c ? "show" : "browse"}"><aside class="panel"><div class="pad stack">${search("Search incident or room") + sel("filter", "Case filter", filter.endsWith(" Nov") ? [...choices, filter] : choices, filter)}<p>${list.length} results · Newest first</p></div>${list.map(caseLine).join("") || none()}</aside>${c ? caseDetail(c) : ""}</div>`
  );
}
function caseDetail(c) {
  let allowed = role === "principal" && state === "Default",
    call = c.name === "Call for help",
    active = openCase(c);
  return `<article class="detail stack" tabindex="-1">${btn("back", "Incident list", "mobile", "ArrowLeft")}
<div class="between"><span class="inline">${tag(c.high ? "High priority" : "Medium", c.high ? "bad" : "warn")} <span class="muted">CG-${1082 - c.j}</span></span>${tag(c.status, active ? "warn" : "good")}</div>
<h2>${c.name}</h2><div class="sub"><span>${i("MapPin")} ${building(c.r)} / ${room(c.r)}</span><span>${i("Clock3")} ${stamp(c)} MYT</span><span>${device(c.r)}</span></div>
<div class="cluster">${active ? (c.status === "New" ? btn("act:Acknowledged", "Acknowledge", "primary", "Check") : "") + btn("review", "Review", c.status === "New" ? "outline" : "primary") + (role === "principal" ? btn("act:Assigned", "Assign", "outline", "Users") + btn("act:Escalated", "Escalate", "outline", "Flag") : " ") : tag("Review complete", "good")}</div>
<section class="panel"><div class="between head"><h2 style="font-size:17px">Automated assessment</h2><small>Check with staff</small></div>
<div class="pad stack"><p>${call ? "The speech gate flagged a possible request for help. Whisper Small and local rules matched the phrase." : c.name === "Sudden impact" ? "The acoustic gate identified a sharp impact. Sound rules retained the event." : "The acoustic gate flagged loud voices. Context may include harmless excitement."} This assessment can be wrong.</p>
${allowed ? `<div class="light pad"><div class="between"><strong>Synthetic audio · 6 s</strong><small>Preview grant</small></div><div class="row space"><button class="primary circle" data-do="play" aria-label="Play tone">${i("Play")}</button><div class="grow"><canvas class="wave" width="900" height="100" aria-label="Amplitude of a generated tone"></canvas><input type="range" class="seek" min="0" max="6" step=".01" value="0" aria-label="Seek tone"></div><span id="timer">0:00</span></div><small>Generated tone only · No recorded voices</small></div>${call ? '<div><div class="eyebrow">Example transcript · independent text fixture</div>“Can someone help me, please?”</div>' : "<p>No transcript available.</p>"}` : `<div class="notice light">${i("LockKeyhole")} ${{ Expired: "Evidence expired", Unsupported: "Playback unsupported", Conflict: "Review changed in another session. Reload before saving." }[state] || "Restricted evidence · Separate permission required"}</div>`}</div></section>
<section class="panel pad"><div class="between"><h2 style="font-size:18px">Staff review</h2><span>${c.staff}</span></div>${role === "principal" && active ? btn("act:Note", "Add note", "link", "Plus") : ""}<h3 class="sep">Activity</h3>${[...c.history, "Verified · server decision +6 s", "Candidate · edge trigger +4 s", "Detected · event onset"].map((s, j) => `<div class="time"><time>${j < c.history.length ? (s.startsWith("10:") ? s.slice(0, 5) : "Earlier") : c.time}</time><span>${escapeText(s.startsWith("10:") ? s.slice(6) : s)}</span></div>`).join("")}</section></article>`;
}
function sound() {
  const rate = 16000,
    n = 6 * rate,
    buffer = new ArrayBuffer(44 + 2 * n),
    v = new DataView(buffer);
  for (const [p, s] of [
    [0, "RIFF"],
    [8, "WAVEfmt "],
    [36, "data"],
  ])
    Array.from(s).forEach((ch, j) => v.setUint8(p + j, ch.charCodeAt(0)));
  for (const [p, x] of [
    [4, 36 + 2 * n],
    [16, 16],
    [24, rate],
    [28, 2 * rate],
    [40, 2 * n],
  ])
    v.setUint32(p, x, true);
  for (const [p, x] of [
    [20, 1],
    [22, 1],
    [32, 2],
    [34, 16],
  ])
    v.setUint16(p, x, true);
  let ctx = $(".wave").getContext("2d");
  ctx.fillStyle = "#37785e";
  for (let j = 0; j < n; j++) {
    let t = j / rate,
      x =
        1500 *
        Math.sin(2 * Math.PI * 330 * t) *
        Math.sin(t * Math.PI) ** 2 *
        (0.62 + 0.38 * Math.sin(14 * t));
    v.setInt16(44 + 2 * j, x, true);
  }
  for (let k = 0; k < 150; k++) {
    let peak = 0;
    for (let j = k * 640; j < (k + 1) * 640; j++)
      peak = Math.max(peak, Math.abs(v.getInt16(44 + 2 * j, true)));
    ctx.fillRect(k * 6, 50 - peak / 32, 4, Math.max(1, peak / 16));
  }
  mediaUrl = URL.createObjectURL(new Blob([buffer], { type: "audio/wav" }));
  player = new Audio(mediaUrl);
  $(".wave").onclick = (e) =>
    (player.currentTime = (6 * e.offsetX) / e.target.clientWidth);
  $(".seek").oninput = (e) => (player.currentTime = +e.target.value);
  player.ontimeupdate = () => {
    $(".seek").value = player.currentTime;
    $("#timer").textContent = "0:0" + Math.floor(player.currentTime);
  };
  player.onpause = player.onplay = () => {
    let el = $("[data-do=play]");
    el.innerHTML = i(player.paused ? "Play" : "Pause");
    el.ariaLabel = player.paused ? "Play tone" : "Pause tone";
  };
}
function render(top = false) {
  if (player) {
    player.onpause = player.onplay = player.ontimeupdate = null;
    player.pause();
    URL.revokeObjectURL(mediaUrl);
    player = null;
  }
  if (modal.open) modal.close();
  let error = {
    Loading: ["Loading…", "Retrieving the selected view."],
    Offline: [
      "Connection lost",
      "Live updates are paused. Results unavailable.",
    ],
    Empty: ["Nothing to display", "No data for this selection."],
    Restricted: ["Access restricted", "Check your workspace permissions."],
  }[state];
  $("#shell").innerHTML =
    header() +
    `<main id="main" tabindex="-1" class="${page === "public" ? "public" : "wrap"}">${error ? empty(...error, btn("retry", state === "Offline" ? "Retry" : "Return to preview", "outline")) : { public: landing, operator, principal, teacher, campus, incident: investigation }[page]()}</main>`;
  if ($(".wave")) sound();
  $(".navbar .active")?.setAttribute("aria-current", "page");
  $(".avatar")?.setAttribute("aria-label", "Account menu");
  if (top) {
    window.scrollTo(0, 0);
    $("#main").focus({ preventScroll: true });
  }
}

let flash;
function toast(s) {
  clearTimeout(flash);
  $("#toast").textContent = s;
  flash = setTimeout(() => ($("#toast").textContent = ""), 2500);
}
function pop(t, b) {
  modal.innerHTML = `<div class="between"><h2 id="modalTitle">${t}</h2>${ic("close", "X", "Close")}</div>${b}`;
  if (!modal.open) modal.showModal();
  modal.querySelector("button").focus();
}
function confirmTask(t, html, submit, run) {
  pop(
    t,
    `<form>${html}<div class="cluster space"><button class="primary">${submit}</button><button data-do="close" type="button">Cancel</button></div></form>`,
  );
  $("dialog form").onsubmit = (e) => {
    e.preventDefault();
    let v = new FormData(e.target).get("input");
    modal.close();
    run(v);
  };
}
function finish(message) {
  render();
  ($(".detail") || $("#main")).focus({ preventScroll: true });
  toast(message);
}
function review(action) {
  let c = cases[selected];
  if (state === "Conflict")
    return pop(
      "Newer review available",
      "<p>Your change was not saved.</p>" +
        btn("reload", "Reload review", "primary"),
    );
  if (action === "choose")
    return pop(
      "Classify incident",
      [
        "Under review",
        "False positive",
        ...(role === "principal" ? ["Resolved"] : []),
      ]
        .map((x) =>
          line(
            "act:" + x,
            "",
            x,
            x === "Under review"
              ? "Keep open for follow-up"
              : "Close this case",
          ),
        )
        .join(""),
    );
  confirmTask(
    action,
    `<p>${c.name} · ${room(c.r)} · Synthetic case</p>` +
      (action === "Note"
        ? '<label>Review note · fictional text only<input name="input" required maxlength="160" pattern=".*\\S.*"></label>'
        : action === "Assigned"
          ? '<label>Responsible staff<select name="input"><option>N. Lim</option><option>J. Wong</option></select></label>'
          : ""),
    "Confirm",
    (value) => {
      if (action === "Assigned") c.staff = value;
      else if (action !== "Note") c.status = action;
      c.history.unshift(
        "10:" +
          Math.min(59, clock++) +
          " " +
          (role === "teacher" ? "A. Tan" : "N. Lim") +
          " · " +
          action +
          (value ? " · " + value : ""),
      );
      finish("Review updated in this preview");
    },
  );
}
function showNav(t) {
  if (t === "Overview") return go(role);
  if (t === "Campus" || t === "Incidents")
    return go(t === "Campus" ? "campus" : "incident", true);
  if (t === "Deployments") {
    go("operator");
    filter = "Install";
    render();
    $(".oprow").scrollIntoView();
    return;
  }
  if (t === "Schools") {
    go("operator");
    filter = "School";
    render();
    $("#searchBox").focus();
    return;
  }
  let body = {
    Devices:
      role === "operator"
        ? rooms
            .map((_, r) =>
              installed(r)
                ? line("sensor:" + r, "Radio", device(r), room(r), badge(r))
                : "",
            )
            .join("")
        : requests.map(requestLine).join(""),
    System:
      "<p>Last check · " +
      date +
      "</p><p>MQTT connected · PostgreSQL responding · Whisper Small on CPU · 0 queued</p><p>Investigate " + exceptions().length + " classroom devices. No school evidence is visible here.</p>",
    Audit: audit
      .filter((t) =>
        role === "operator"
          ? !t.includes("requested")
          : t.includes("#") || t.includes("requested"),
      )
      .map((t) => `<p>${t}</p>`)
      .join(""),
    People:
      "<p>A. Tan · Active teacher · 1A, 1C, 1F</p><p>J. Wong · Active teacher · All rooms</p>",
    Reports: `<p>10–18 November 2026 · ${school}</p><p>${cases.length} detected · ${cases.filter(openCase).length} unresolved · ${cases.filter((c) => c.status === "False positive").length} classified false positive.</p><p>Review outcomes do not measure detection accuracy.</p>`,
    "My Classrooms": assigned
      .map((r) => line("sensor:" + r, "Radio", room(r), last(r), badge(r)))
      .join(""),
    Requests: requests
      .filter((x) => assigned.includes(x.r))
      .map(requestLine)
      .join(""),
  }[t];
  pop(t, body);
}
function request(id) {
  let x = requests.find((y) => y.id === id);
  let actions =
    role === "principal" && x.status === "Pending"
      ? ["Approved", "Rejected"]
      : role === "operator" && x.status === "Approved"
        ? ["Installed"]
        : [];
  pop(
    "Installation #" + id,
    `<p>${school} / ${building(x.r)} / ${room(x.r)}</p>${tag(x.status)}<p>18 Nov 2026 · MYT</p><p>${x.id === 40 ? "J. Wong" : "A. Tan"} · Requested at 08:45</p>${x.reason ? escapeText(x.reason) : ""}${x.status !== "Pending" ? "<p>N. Lim · " + (x.status === "Rejected" ? "Rejected" : "Approved") + (x.id === 40 ? " at 09:10" : " at 10:30") + "</p>" : ""}${installed(x.r) ? "<p>S. Koh · Installed " + device(x.r) + " at 10:30</p><p>Connectivity unknown · Awaiting first heartbeat</p>" : ""}${actions.map((t, j) => btn("decide:" + id + ":" + t, { Approved: "Approve", Rejected: "Reject", Installed: "Assign " + device(x.r) + " and install" }[t], j ? "outline" : "primary")).join("")}`,
  );
}
const rejectionField = '<label>Demo reason<select name="input"><option>Incomplete information</option><option>Duplicate request</option></select></label>';
function dispatch(a) {
  let [k, v, w] = a.split(":"),
    r = Number(v);
  if (
    ["Offline", "Loading", "Empty", "Restricted"].includes(state) &&
    k !== "retry"
  ) {
    toast("Return to the default preview to continue");
    return;
  }
  switch (k) {
    case "close":
      modal.close();
      break;
    case "home":
      go(page === "public" ? "public" : role);
      break;
    case "go":
      go(v);
      break;
    case "jump":
      modal.close();
      $("#s" + v)?.scrollIntoView();
      break;
    case "signin":
      pop(
        "Staff sign-in",
        "<p>Use the fictional school session. No credentials are collected.</p>" +
          btn("go:teacher", "Continue as A. Tan", "primary") +
          btn("invite", "View invitation"),
      );
      break;
    case "accepted":
      pop("Registration complete", "<p>Your teacher account is active. No rooms are assigned yet. Your principal must confirm classroom access.</p>" + btn("close", "Done", "primary"));
      break;
    case "invite":
      pop(
        "Teacher invitation",
        "<p>Meranti School · Valid until 20 Nov 2026</p>" +
          btn("accepted", "Accept demo invitation", "primary"),
      );
      break;
    case "register":
      confirmTask(
        "School application",
        '<label>Fictional school name<input required pattern=".*\\S.*" name="input" maxlength="50" value="Hillview School"></label><p>Preview only. No details leave this page.</p>',
        "Submit for review",
        (value) => {
          schools.unshift({ name: escapeText(value), status: "Pending" });
          pop(
            "Pending approval",
            "<p>School access stays closed until approval and principal activation.</p>" +
              btn("go:operator", "Preview operator queue", "primary"),
          );
        },
      );
      break;
    case "menu":
      pop(
        "Navigation",
        page === "public"
          ? publicLinks() + btn("register", "Register school")
          : nav[role].map((t) => line("nav:" + t, "", t, pages[role])).join(""),
      );
      break;
    case "nav":
      showNav(v);
      break;
    case "profile":
      pop(
        pages[role],
        "<p>" +
          { principal: "N. Lim", operator: "S. Koh", teacher: "A. Tan" }[role] +
          " · Preview account</p>" +
          (role === "principal" ? btn("nav:Audit", "School audit") : "") +
          btn("go:public", "Sign out", "outline"),
      );
      break;
    case "alerts":
      pop(
        "Notifications",
        (role === "operator"
          ? line(
              "sensor:1",
              "Radio",
              "Device offline",
              "08:14 · Check connection",
            )
          : scope()
              .slice(0, 2)
              .map((c) =>
                line(
                  "case:" + c.j,
                  "Bell",
                  "Incident update",
                  room(c.r) + " · " + stamp(c),
                ),
              )
              .join("")) +
          btn("read", seen[role] ? "Mark unread" : "Mark all read", "link"),
      );
      break;
    case "read":
      seen[role] = !seen[role];
      finish(seen[role] ? "Marked read" : "Marked unread");
      break;
    case "school": {
      let s = schools[r];
      pop(
        s.name,
        `<p>Registration · 18 Nov 2026</p>${s.reason ? escapeText(s.reason) : ""}${tag(s.status)}<div class="cluster space">${s.status === "Pending" ? btn("schoolDecision:" + r + ":Approved", "Approve", "primary") + btn("schoolDecision:" + r + ":Rejected", "Reject", "outline") : s.status === "Active" ? "School active · Principal activation pending" : "Rejected · Access closed"}</div>`,
      );
      break;
    }
    case "schoolDecision":
      confirmTask(
        w === "Approved" ? "Approve school?" : "Reject school?",
        "<p>" + schools[r].name + "</p>" + (w === "Approved" ? "<p>Principal activation is a separate step.</p>" : rejectionField),
        "Confirm",
        (value) => {
          schools[r].reason = value;
          schools[r].status = w === "Approved" ? "Active" : "Rejected";
          audit.unshift("10:30 · S. Koh · " + w + " " + schools[r].name);
          finish("School decision recorded");
        },
      );
      break;
    case "request":
      request(r);
      break;
    case "decide":
      confirmTask(
        "Confirm change",
        "<p>Request #" + r + " → " + w + "</p>" + (w === "Rejected" ? rejectionField : ""),
        "Confirm",
        (value) => {
          const requestRow = requests.find((x) => x.id === r);
          requestRow.reason = value;
          requestRow.status = w;
          audit.unshift(
            "10:30 · " +
              (role === "operator" ? "S. Koh" : "N. Lim") +
              " · " +
              w +
              " #" +
              r,
          );
          finish("Request updated");
        },
      );
      break;
    case "sensor":
      pop(
        room(r),
        `<p>${building(r)} · ${floor(r)} · ${date}</p>${badge(r)}<p>${installed(r) ? device(r) + " · " + last(r) : "No assigned sensor"}</p>${role === "operator" ? "<p>Check power, network and the latest heartbeat before closing a service issue.</p>" : casesAt(r).map(caseLine).join("")}${requests
          .filter(
            (x) =>
              x.r === r &&
              !(
                role === "operator" &&
                ["Pending", "Rejected"].includes(x.status)
              ),
          )
          .map(requestLine)
          .join("")}`,
      );
      break;
    case "layout":
      compact = !compact;
      render();
      $("[data-do=layout]").focus();
      break;
    case "room":
      place = r;
      render();
      $("#roomDetail").focus();
      break;
    case "metric":
    case "day":
      go("incident", true);
      filter = k === "day" ? v + " Nov" : choices[[4, 1, 2, 3][r]];
      render();
      break;
    case "case":
      if (page !== "incident") go("incident", true);
      returnY = scrollY;
      selected = r;
      detail = true;
      render();
      $(".detail")?.focus();
      if (matchMedia("(max-width:760px)").matches) window.scrollTo(0, 0);
      break;
    case "back":
      detail = false;
      render();
      window.scrollTo(0, returnY);
      $(".split aside .active")?.focus({ preventScroll: true });
      break;
    case "play":
      if (player.paused)
        player.play().catch(() => toast("Playback unavailable"));
      else player.pause();
      break;
    case "act":
      review(v);
      break;
    case "review":
      review("choose");
      break;
    case "reload":
      cases[selected].history.unshift("10:30 J. Wong · Added context");
      cases[selected].status = "Under review";
    case "retry":
      state = scenario.value = "Default";
      render();
      break;
    case "clear":
      query = "";
      filter = "All";
      render();
      $("#searchBox").focus();
      break;
  }
}
document.addEventListener("click", (e) => {
  let b = e.target.closest("[data-do]");
  if (b) dispatch(b.dataset.do);
});
document.addEventListener("change", (e) => {
  let { id, value } = e.target;
  switch (id) {
    case "scene":
      return go(value);
    case "scenario":
      state = value;
      break;
    case "period":
      period = value === "Today" ? 1 : parseInt(value.split(" ")[1]);
      break;
    case "filter":
      filter = value;
      break;
    case "building":
      block = value;
      level = block === "North Block" ? "Level 1" : "Unspecified";
      query = "";
      break;
    case "floor":
      level = value;
      query = "";
      break;
    default:
      return;
  }
  render();
  $("#" + id)?.focus({ preventScroll: true });
});
document.addEventListener("input", (e) => {
  if (e.target.id === "searchBox") {
    query = e.target.value;
    let pos = e.target.selectionStart;
    render();
    $("#searchBox").focus({ preventScroll: true });
    $("#searchBox").setSelectionRange(pos, pos);
  }
});
$("#reset").onclick = () => {
  reset();
  toast("Synthetic data reset");
};
$(".skip").onclick = (e) => {
  e.preventDefault();
  $("#main").focus();
};
window.onhashchange = () => go(location.hash.slice(1));
reset();
