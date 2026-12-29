"""The ClassGuard server on this laptop, for a Jetson that connects over ssh -R.

Listens on 127.0.0.1 only. The database and recordings are kept in ~/classguard-data.
Recordings are encrypted and expire after 30 days. Usage: live_dashboard.py KIT_FOLDER LOGIN_FILE
"""
import os, re, secrets, shutil, signal, subprocess as sp, sys, threading, time
from contextlib import ExitStack, closing
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(1, os.getcwd())
import httpx
from classguard.secure import Store
from deploy.demo import stop
import keep_data

WEB, MQTT = int(os.environ.get("CG_WEB_PORT") or 48800), int(os.environ.get("CG_MQTT_PORT") or 48883)
# Accounts for an empty database: two made-up schools. The sensor, room1, is in School A.
# Each gets a random password, written once to the login file. Existing accounts are never changed.
PEOPLE = [("admin", "principal", "A"), ("teacher", "teacher", "A"), ("admin2", "principal", "B"),
          ("teacher2", "teacher", "B"), ("operator", "operator", None)]


def fill(db):
    """Schools, rooms and people, so every page has something to show. Returns the passwords."""
    def new(sql, *values):
        with db._tx() as tx:
            return tx.execute(sql + " RETURNING id", values).fetchone()["id"]
    schools, rooms = {}, {}
    for name in "AB":
        schools[name] = new("INSERT INTO cg_schools(name,status) VALUES (%s,'active')", "School " + name)
        building = new("INSERT INTO cg_buildings(school_id,name) VALUES (%s,%s)", schools[name], "Block " + name)
        rooms[name] = new("INSERT INTO cg_rooms(building_id,name,floor) VALUES (%s,'Room 1','1')", building)
    new("INSERT INTO cg_devices(name,room_id) VALUES ('room1',%s)", rooms["A"])
    passwords = {name: secrets.token_urlsafe(12) for name, _, _ in PEOPLE}
    for name, role, school in PEOPLE:
        db.create_user(name, passwords[name], role, schools.get(school))
        if role == "teacher":
            with db._tx() as tx:
                tx.execute("INSERT INTO cg_teacher_rooms(username,room_id) VALUES (%s,%s)", (name, rooms[school]))
    return passwords


def daily_backup(dsn, key):
    """One backup a day while the dashboard is open. A problem here never stops the dashboard."""
    failed = None
    while True:
        try:
            saved = keep_data.backup(dsn, key)
            if saved:
                print("Backup saved:", saved.name, flush=True)
            failed = None
        except (OSError, sp.SubprocessError) as exc:
            if failed != type(exc):
                print(f"BACKUP FAILED ({type(exc).__name__}). Check the free space on drive C.", flush=True)
            failed = type(exc)
        time.sleep(600)


def main():
    kit, login = Path(sys.argv[1]), Path(sys.argv[2])
    tls = Path(os.environ.get("CG_TLS_DIR") or Path.home() / "cat304-live-tls")
    # Certificates last 60 days. Replace them two weeks early, because the Jetson then needs its new copy.
    renewed = sp.run(["openssl", "x509", "-checkend", str(14 * 86400), "-noout", "-in", str(tls / "ca.crt")],
                     capture_output=True).returncode != 0
    if renewed:
        new = tls.with_name(tls.name + ".new")
        if new.exists():
            shutil.rmtree(new)
        sp.run(["sh", "deploy/certs.sh", str(new), "60"], check=True)
        if tls.exists():
            shutil.rmtree(tls)
        new.rename(tls)
    for name in ("ca.crt", "edge.crt", "edge.key"):
        shutil.copyfile(tls / name, kit / name)
    # Closing the window sends SIGHUP. Stop the database cleanly each time.
    for sig in (signal.SIGTERM, signal.SIGHUP):
        signal.signal(sig, lambda *_: sys.exit(0))
    with ExitStack() as stack:
        root = Path(stack.enter_context(TemporaryDirectory()))
        if not keep_data.HOME.exists():
            keep_data.make(keep_data.HOME)
        dsn = stack.enter_context(keep_data.running(keep_data.HOME))
        key = keep_data.HOME / "evidence.key"
        if not key.exists():
            key.write_bytes(secrets.token_bytes(32)); key.chmod(0o600)
        with closing(Store(dsn, key)) as db:
            with db._tx() as tx:
                empty = not tx.execute("SELECT 1 FROM cg_users LIMIT 1").fetchone()
            if empty:
                passwords = fill(db)
                login.write_text(f"ClassGuard first sign-in: http://127.0.0.1:{WEB}\n\n" + "".join(
                    f"{role}{' of School ' + school if school else ''}\nUsername: {name}\nPassword: {passwords[name]}\n\n"
                    for name, role, school in PEOPLE) + "Change these on the Profile page, then delete this file.\n")
                print("New accounts were made. See", login.name, flush=True)
        print("Saved data:", *(f"{n} {what}" for n, what in zip(keep_data.counts(dsn), ("alerts,", "accounts"))), flush=True)
        url = f"http://127.0.0.1:{WEB}"
        env = dict(os.environ, CG_TLS=str(tls), CG_PORT=str(MQTT), CG_HOST="127.0.0.1")
        web = dict(env, CG_ORIGIN=url, CG_BIND="127.0.0.1", CG_DSN=dsn, CG_KEY=str(key))
        # Optional: a Telegram bot token pasted into telegram-token.txt beside the login file.
        token = login.with_name("telegram-token.txt")
        words_in = token.read_text(encoding="utf-8-sig", errors="ignore").split() if token.exists() else []
        found = next((w for w in words_in if re.fullmatch(r"\d+:[A-Za-z0-9_-]{30,}", w)), None)
        if found:
            private = root / "telegram.token"
            private.write_text(found); private.chmod(0o600)
            web["CG_TELEGRAM_TOKEN_FILE"] = str(private)
        print("Telegram alerts:", "on" if found else "off (no token in telegram-token.txt)", flush=True)
        for cmd, e in ((["node", "deploy/broker.mjs"], env),
                       ([sys.executable, "-m", "classguard.verification_server", "--verifier", "local"], web)):
            proc = sp.Popen(cmd, env=e)
            stack.callback(stop, proc)
        for _ in range(240):
            if proc.poll() is not None:
                raise SystemExit("The server stopped while starting")
            try:
                if httpx.get(url + "/api/me", trust_env=False).status_code == 401:
                    break
            except httpx.TransportError:
                time.sleep(.5)
        print("DASHBOARD READY", url, flush=True)
        if renewed:
            print("New certificates were made. Start the Jetson again so that it can connect.", flush=True)
        threading.Thread(target=daily_backup, args=(dsn, key), daemon=True).start()
        proc.wait()


if __name__ == "__main__":
    main()
