"""Telegram alerts against a pretend Telegram server and a real temporary PostgreSQL."""
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from classguard.secure import create_app
from classguard.server import Feed
from classguard.telegram import Telegram, alert_text, read_token
from tests.test_secure import ORIGIN, database, incident, isolated, secured  # noqa: F401

TOKEN = "123456:" + "a" * 35


class FakeTelegram:
    def __init__(self):
        self.updates, self.sent, self.fail = [], [], []
        self.next = 1
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                raw = self.rfile.read(int(self.headers["Content-Length"]))
                kind = self.headers["Content-Type"]
                if kind.startswith("multipart/form-data"):
                    data = {}
                    for part in raw.split(b"--" + kind.split("boundary=")[1].encode())[1:-1]:
                        head, _, value = part[2:-2].partition(b"\r\n\r\n")
                        name = head.split(b'name="')[1].split(b'"')[0].decode()
                        data[name] = value if name == "voice" else value.decode()
                else:
                    data = json.loads(raw)
                method = self.path.split("/")[-1]
                assert self.path == f"/bot{TOKEN}/{method}"
                code, answer = 200, {"ok": True, "result": True}
                if method == "getMe":
                    answer["result"] = {"username": "classguard_test_bot"}
                elif method == "getUpdates":
                    fake.updates = [u for u in fake.updates if u["update_id"] >= data["offset"]]
                    if not fake.updates:
                        time.sleep(.05)
                    answer["result"] = list(fake.updates)
                elif fake.fail:
                    code, extra = fake.fail.pop(0)
                    answer = {"ok": False, "error_code": code, "parameters": extra}
                else:
                    fake.sent.append(data)
                body = json.dumps(answer).encode()
                self.send_response(code)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        self.http = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.http.server_port}"
        threading.Thread(target=self.http.serve_forever, daemon=True).start()

    def say(self, chat, text, kind="private"):
        self.updates.append({"update_id": self.next, "message": {"chat": {"id": chat, "type": kind}, "text": text}})
        self.next += 1

    def alerts(self):
        return [m for m in self.sent if m.get("protect_content") and "voice" not in m]

    def clips(self):
        return [m for m in self.sent if "voice" in m]


def wait(check):
    end = time.monotonic() + 8
    while not check():
        assert time.monotonic() < end, "timed out"
        time.sleep(.02)


@pytest.fixture
def setup(secured):  # noqa: F811
    for name in ("teacher", "second"):
        secured.create_user(name, "a long test password", "teacher")
    fake = FakeTelegram()
    bot = Telegram(secured, Feed(), TOKEN, fake.url)
    bot.start()
    wait(lambda: bot.username)
    yield secured, fake, bot
    bot.close()
    bot.threads[0].join(2)
    fake.http.shutdown()


def connect(fake, bot, username, chat):
    fake.say(chat, "/start " + bot.offer(username)["code"])
    wait(lambda: bot.state(username)["connected"])


def last(bot, username="teacher"):
    return (bot.state(username)["last"] or {}).get("state")


def test_connect_and_receive_an_alert_without_private_details(setup):
    store, fake, bot = setup
    incident(store, "before")  # nobody connected yet
    connect(fake, bot, "teacher", 11)
    note = store.add("e1", {"level": "high", "category": "Call for help", "transcript": "secret words",
                            "summary": 'The phrase "help me" was heard.'}, time.time(), "room1", b"x")
    wait(lambda: last(bot) == "sent")
    [message] = fake.alerts()
    assert message["chat_id"] == 11 and note["id"]
    assert "Call for help" in message["text"] and "Room 1" in message["text"]
    assert "secret" not in message["text"] and "help me" not in message["text"]


def test_codes_work_once_expire_and_only_in_private_chats(setup):
    _, fake, bot = setup
    old = bot.offer("teacher")["code"]
    code = bot.offer("teacher")["code"]  # replaces the old one
    assert len(code) == 10
    fake.say(5, "/start " + old)
    fake.say(6, "/start " + code, kind="group")
    fake.say(7, "/start WRONGCODE2")
    fake.say(7, "hello")
    wait(lambda: len(fake.sent) == 2)
    assert not bot.state("teacher")["connected"]
    bot.codes[code] = ("teacher", time.time() - 1)
    fake.say(8, "/start " + code)
    wait(lambda: len(fake.sent) == 3)
    assert not bot.state("teacher")["connected"]
    code = bot.offer("teacher")["code"]
    fake.say(9, "/start " + code.lower())
    wait(lambda: bot.state("teacher")["connected"])
    fake.say(10, "/start " + code)
    wait(lambda: len(fake.sent) == 5)
    assert bot.store.db.execute("SELECT chat_id FROM cg_telegram").fetchall() == [{"chat_id": 9}]


def test_repeats_are_quiet_but_high_priority_always_sends(setup):
    store, fake, bot = setup
    connect(fake, bot, "teacher", 11)
    for event, level in (("a", "review"), ("b", "review"), ("c", "high"), ("d", "high"), ("e", "review")):
        assert incident(store, event, level=level)  # every one is still saved
    wait(lambda: len(fake.alerts()) == 3)
    time.sleep(.3)
    assert ["high priority" in m["text"] for m in fake.alerts()] == [False, True, True]
    assert len(store.recent()) == 5


def test_retries_when_busy_and_gives_up_on_old_alerts(setup):
    store, fake, bot = setup
    connect(fake, bot, "teacher", 11)
    fake.fail = [(429, {"retry_after": 1})]
    incident(store, "busy", level="high")
    wait(lambda: last(bot) == "sent")
    assert len(fake.alerts()) == 1
    fake.fail = [(500, {})]
    incident(store, "late", level="high")
    wait(lambda: bot.state("teacher")["error"])
    store.db.execute("UPDATE cg_telegram_queue SET created_at=now()-interval '11 minutes' WHERE state='waiting'")
    bot.errors.clear()
    store.db.execute("UPDATE cg_telegram_queue SET created_at=now()-interval '1 hour' WHERE state='sent'")
    end = time.monotonic() + 15
    while last(bot) != "failed" and time.monotonic() < end:
        time.sleep(.1)
    assert last(bot) == "failed" and len(fake.alerts()) == 1


def test_blocked_bot_and_stop_disconnect_only_that_person(setup):
    store, fake, bot = setup
    connect(fake, bot, "teacher", 11)
    connect(fake, bot, "second", 22)
    fake.fail = [(403, {})]
    incident(store, "x", level="high")
    wait(lambda: len(fake.alerts()) == 1)
    wait(lambda: [bot.state(u)["connected"] for u in ("teacher", "second")].count(False) == 1)
    chat = 22 if bot.state("second")["connected"] else 11
    fake.say(chat, "/stop")
    wait(lambda: not any(bot.state(u)["connected"] for u in ("teacher", "second")))


def test_a_telegram_fault_never_loses_the_alert(setup):
    store, fake, bot = setup
    store.db.execute("ALTER TABLE cg_telegram_queue RENAME TO moved")
    assert incident(store, "kept", level="high")
    store.db.execute("ALTER TABLE moved RENAME TO cg_telegram_queue")
    assert len(store.recent()) == 1


def test_web_routes(setup):
    from fastapi.testclient import TestClient
    store, fake, bot = setup
    password = {"username": "teacher", "password": "a long test password"}
    with TestClient(create_app(store, Feed(), {}, ORIGIN), base_url=ORIGIN, headers={"origin": ORIGIN}) as c:
        assert c.get("/api/telegram").status_code == 401
        c.post("/api/login", json=password)
        assert c.get("/api/telegram").json() == {"available": False}
        assert c.post("/api/telegram").status_code == 503
    with TestClient(create_app(store, Feed(), {}, ORIGIN, telegram=bot), base_url=ORIGIN, headers={"origin": ORIGIN}) as c:
        assert c.post("/api/telegram").status_code == 401
        c.post("/api/login", json=password)
        assert c.post("/api/telegram/test").status_code == 409
        link = c.post("/api/telegram").json()
        assert link["url"] == "https://t.me/classguard_test_bot?start=" + link["code"]
        fake.say(11, "/start " + link["code"])
        wait(lambda: c.get("/api/telegram").json()["connected"])
        assert c.post("/api/telegram/test").status_code == 204
        assert "test message" in fake.sent[-1]["text"]
        assert TOKEN not in c.get("/api/telegram").text
        assert c.delete("/api/telegram").status_code == 204
        assert not c.get("/api/telegram").json()["connected"]


def test_migration_upgrades_an_older_database_and_service_role_can_use_it(secured, isolated, tmp_path):  # noqa: F811
    import psycopg
    from classguard.secure import Store
    db = secured.db
    db.execute("DROP TABLE cg_telegram_queue, cg_telegram")
    assert incident(secured, "old database")  # works without the new tables
    with pytest.raises(RuntimeError, match="telegram-migration"):
        Telegram(secured, Feed(), TOKEN)
    if not db.execute("SELECT 1 FROM pg_roles WHERE rolname='cg_service'").fetchone():
        db.execute("CREATE ROLE cg_service NOLOGIN")
    sql = Path("deploy/telegram-migration.sql").read_text().replace("\\set ON_ERROR_STOP on", "")
    db.execute(sql)
    schema = db.execute("SELECT current_schema() AS s").fetchone()["s"]
    db.execute(f"GRANT USAGE ON SCHEMA {schema} TO cg_service; GRANT SELECT ON cg_users,cg_settings,cg_schools,cg_buildings,cg_rooms,cg_devices,cg_teacher_rooms TO cg_service;"
               "GRANT SELECT,INSERT,DELETE ON cg_seen,cg_notes TO cg_service; GRANT UPDATE(outcome) ON cg_notes TO cg_service;"
               "GRANT SELECT,INSERT ON cg_audit TO cg_service; GRANT UPDATE(min_level) ON cg_settings TO cg_service")
    secured.create_user("teacher", "a long test password", "teacher")
    service = Store(psycopg.conninfo.make_conninfo(isolated, options=f"-c search_path={schema} -c role=cg_service"),
                    tmp_path / "evidence.key")
    try:
        bot = Telegram(service, Feed(), TOKEN)
        bot.link("teacher", 3)
        note = incident(service, "n", level="high")
        assert bot.state("teacher")["last"]["state"] == "waiting"
        service.delete(note["id"], "teacher")
        assert bot.state("teacher")["last"] is None
        assert bot.unlink(username="teacher")
    finally:
        service.close()


def test_token_file_and_text(tmp_path):
    path = tmp_path / "token"
    path.write_text(TOKEN + "\n")
    path.chmod(0o600)
    assert read_token(path) == TOKEN
    path.write_text("not a token")
    with pytest.raises(ValueError):
        read_token(path)
    assert "please review" in alert_text({"level": "review"}, time.time(), "lab-2")


def test_alerts_stay_inside_the_school_and_the_teachers_rooms(secured):  # noqa: F811
    from tests.test_schools import make_school
    password = "a long test password"
    a, _ = make_school(secured, "School A", "room1", password)
    b, _ = make_school(secured, "School B", "room2", password)
    db = secured.db
    room = {d["name"]: d["room_id"] for d in db.execute("SELECT name,room_id FROM cg_devices")}
    people = [("principal_a", "principal", a, "active", None), ("teacher_a", "teacher", a, "active", "room1"),
              ("no_room_a", "teacher", a, "active", None), ("pending_a", "teacher", a, "pending", "room1"),
              ("left_a", "teacher", a, "disabled", "room1"), ("principal_b", "principal", b, "active", None),
              ("teacher_b", "teacher", b, "active", "room2"), ("operator", "operator", None, "active", None),
              ("no_school", "teacher", None, "active", None)]
    bot = Telegram(secured, Feed(), TOKEN, "http://127.0.0.1:1")  # not started: only the rules are tested
    for chat, (name, role, school, status, own) in enumerate(people, 1):
        secured.create_user(name, password, role)
        db.execute("UPDATE cg_users SET school_id=%s,status=%s WHERE username=%s", (school, status, name))
        if own:
            db.execute("INSERT INTO cg_teacher_rooms(username,room_id) VALUES (%s,%s)", (name, room[own]))
        bot.link(name, chat)

    def told(event, device="room1"):
        note = secured.add(event, {"level": "high", "category": "Call for help"}, time.time(), device, b"x")
        return {r["username"] for r in db.execute(
            "SELECT username FROM cg_telegram_queue WHERE note_id=%s", (note["id"],))}

    assert told("a1") == {"principal_a", "teacher_a"}
    assert "Block A, Room" in db.execute("SELECT body FROM cg_telegram_queue LIMIT 1").fetchone()["body"]
    assert told("b1", "room2") == {"principal_b", "teacher_b"}
    assert told("unplaced", "room9") == {"no_school"}
    # Access removed after queueing but before sending.
    sent = []
    bot.call = lambda method, data, wait=5: sent.append(data["chat_id"])
    db.execute("DELETE FROM cg_teacher_rooms WHERE username='teacher_a'")
    db.execute("UPDATE cg_schools SET status='suspended' WHERE id=%s", (b,))
    bot.deliver(0)
    assert sorted(sent) == [1, 9]
    assert told("b2", "room2") == set()
    # The person's own school sees the connection in its audit log.
    assert "telegram connected" in {e["action"] for e in secured.audit_page(school=a)["entries"]}


def test_operator_cannot_use_phone_alerts(setup):
    from fastapi.testclient import TestClient
    store, _, bot = setup
    store.create_user("ops", "a long test password", "operator")
    with TestClient(create_app(store, Feed(), {}, ORIGIN, telegram=bot), base_url=ORIGIN, headers={"origin": ORIGIN}) as c:
        c.post("/api/login", json={"username": "ops", "password": "a long test password"})
        assert c.get("/api/telegram").status_code == c.post("/api/telegram").status_code == 403


def tone(seconds=3):
    import numpy as np
    from classguard.engine import to_wav
    t = np.arange(16000 * seconds) / 16000
    return to_wav((np.sin(2 * np.pi * 440 * t) * 12000).astype("<i2").tobytes())


def save_clip(store, event, wav=None):
    return store.add(event, {"level": "high", "category": "Call for help"}, time.time(), "room1", wav or tone())


def test_recordings_are_off_until_turned_on_and_play_as_voice_messages(setup):
    import io
    av = pytest.importorskip("av")
    store, fake, bot = setup
    connect(fake, bot, "teacher", 11)
    save_clip(store, "off")
    wait(lambda: last(bot) == "sent")
    assert bot.state("teacher")["mode"] == "text" and not fake.clips()

    bot.set_mode("teacher", "clip")
    note = save_clip(store, "on")
    wait(lambda: fake.clips() and last(bot) == "sent")
    [clip] = fake.clips()
    assert clip["chat_id"] == "11" and clip["protect_content"] == "true"
    assert "Call for help" in clip["caption"] and "Room 1" in clip["caption"]
    assert fake.sent.index(fake.alerts()[-1]) < fake.sent.index(clip)  # text first
    with av.open(io.BytesIO(clip["voice"])) as audio:
        assert audio.streams.audio[0].codec_context.name in ("opus", "libopus")
        assert 2.9 < sum(f.samples / f.sample_rate for f in audio.decode(audio=0)) < 3.2
    assert store.db.execute("SELECT username FROM cg_audit WHERE action='recording sent to telegram' AND note_id=%s",
                            (note["id"],)).fetchall() == [{"username": "teacher"}]


def test_a_recording_problem_never_affects_the_text(setup):
    pytest.importorskip("av")
    store, fake, bot = setup
    connect(fake, bot, "teacher", 11)
    bot.set_mode("teacher", "clip")
    save_clip(store, "broken", b"not audio")
    wait(lambda: last(bot) == "sent")
    assert len(fake.alerts()) == 1 and not fake.clips()
    # Refused by Telegram: the text still counts as sent.
    real, codes = bot.call, [429, 400]

    def flaky(method, data, **kwargs):
        if method == "sendVoice" and codes:
            from classguard.telegram import Refused
            raise Refused(codes.pop(0), 1)
        return real(method, data, **kwargs)
    bot.call = flaky
    save_clip(store, "refused")
    wait(lambda: not codes and last(bot) == "sent")  # retried after 429, stopped after 400
    assert len(fake.alerts()) == 2 and not fake.clips()


def test_recordings_setting_is_per_school_and_admin_only(secured):  # noqa: F811
    from fastapi.testclient import TestClient
    from tests.test_schools import make_school
    password = "a long test password"
    make_school(secured, "School A", "room1", password)
    make_school(secured, "School B", "room2", password)
    secured.create_user("teacher", password, "teacher")
    bot = Telegram(secured, Feed(), TOKEN, "http://127.0.0.1:1")
    with TestClient(create_app(secured, Feed(), {}, ORIGIN, telegram=bot), base_url=ORIGIN, headers={"origin": ORIGIN}) as c:
        c.post("/api/login", json={"username": "teacher", "password": password})
        assert c.put("/api/telegram/mode/clip").status_code == 403
        c.post("/api/login", json={"username": "room1", "password": password})
        assert c.put("/api/telegram/mode/other").status_code == 422
        assert c.put("/api/telegram/mode/clip").status_code == 204
        assert c.get("/api/telegram").json()["mode"] == "clip"
    assert bot.state("room2")["mode"] == bot.state("teacher")["mode"] == "text"
    # Turned off after the text went out: the recording is not sent.
    sent = []
    bot.call = lambda method, data, **kwargs: sent.append(method)
    bot.link("room1", 1)
    save_clip(secured, "race")
    secured.db.execute("UPDATE cg_telegram_queue SET state='clip'")
    bot.set_mode("room1", "text")
    bot.deliver(0)
    assert sent == [] and bot.state("room1")["last"]["state"] == "sent"
