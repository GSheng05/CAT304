"""Save every alert on the running dashboard: one table and the recordings.

Usage: save_results.py FOLDER   (the folder is created; run it again to add new alerts)
"""
import csv, getpass, http.cookiejar, json, os, sys, time, urllib.request
from pathlib import Path

sys.path.insert(1, os.getcwd())
import keep_data
from classguard.secure import PUBLIC_FIELDS, Store


def health():
    """System Health needs a sign-in, because the numbers are only in the running server."""
    name = input("To also save System Health, type a School A username. Press Enter to skip: ").strip()
    if not name:
        return None
    url = env["CG_ORIGIN"]
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}),
                                         urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))

    def call(path, body=None):
        data = None if body is None else json.dumps(body).encode()
        request = urllib.request.Request(url + path, data, {"Origin": url, "Content-Type": "application/json"})
        return opener.open(request, timeout=20).read()
    call("/api/login", dict(username=name, password=getpass.getpass("Password (nothing shows while you type): ")))
    status = json.loads(call("/api/notes"))["status"]
    call("/api/logout", {})
    return status


env = keep_data.live()
if not env:
    raise SystemExit("The dashboard is not running, so there is nothing to save.")
folder = Path(sys.argv[1]); (folder / "recordings").mkdir(parents=True, exist_ok=True)
stamp = lambda t: time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(t)) if t else ""
store = Store(env["CG_DSN"], env["CG_KEY"])  # its own connection, so the server is not held up
rows = store.db.execute(f"SELECT {PUBLIC_FIELDS} FROM cg_notes WHERE expires_at > now() ORDER BY happened_at,id").fetchall()
with open(folder / "alerts.csv", "w", newline="", encoding="utf-8-sig") as file:
    out = csv.writer(file)
    out.writerow(["No.", "Time", "Priority", "Category", "Words heard", "Sounds (score)", "Seconds to save",
                  "Recording (s)", "Review", "Reviewed by", "Responder", "Responded at", "Recording file"])
    for row in rows:
        name, event = f"alert-{row['id']:03d}.wav", row["event_id"]
        n = store._public(row)
        if not (folder / "recordings" / name).exists():
            sealed = store.db.execute("SELECT audio FROM cg_notes WHERE id=%s", (n["id"],)).fetchone()
            if sealed:
                (folder / "recordings" / name).write_bytes(store._open(sealed["audio"], b"wav:" + event.encode()))
        words = n.get("transcript") or ""
        out.writerow([n["id"], stamp(n["happened_at"]), n["level"], n["category"], ("'" + words) if words[:1] in "=+-@" and words else words,
                      ", ".join(f"{k} {v:.2f}" for k, v in sorted((n.get("sounds") or {}).items(), key=lambda x: -x[1]) if v >= .1),
                      n.get("delay", ""), round(n.get("audio_seconds") or 0, 1), n.get("outcome") or "", n.get("review_by") or "",
                      n.get("responder") or "", stamp(n.get("responded_at")), name])
store.close()
print(f"Saved {len(rows)} alerts and their recordings.")
try:
    status = health()
except OSError:
    raise SystemExit("System Health was not saved. Check the username and password.")
if status:
    (folder / "system-health.json").write_text(json.dumps(dict(saved_at=stamp(time.time()), **status), indent=2, ensure_ascii=False), encoding="utf-8")
    print("Saved System Health.")
