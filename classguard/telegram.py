"""Optional Telegram alerts for staff who connect their own account.

Only the alert type, room and time leave the server, unless a school's administrator
turns recordings on. Words and phone numbers are never sent. The server asks Telegram for messages, so it needs no
public address. A Telegram problem never stops an alert from being saved.
"""
import io
import json
import logging
import os
import re
import secrets
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

import psycopg

from .secure import _audit

API = "https://api.telegram.org"
CODE_SECONDS = 600
GIVE_UP = 600  # an older alert would only mislead someone who is away
QUIET = 120  # after any alert, seconds without another review-level message
ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"  # no look-alike characters, for typing on a phone

# The same rules as the dashboard (may_see_alerts and SEEN in secure.py), for note n and user u.
# Checked when an alert is queued and again when it is sent. Keep them in step.
ALLOWED = """u.status='active' AND u.role <> 'operator'
    AND u.school_id IS NOT DISTINCT FROM n.school_id
    AND (u.school_id IS NULL OR EXISTS (
        SELECT 1 FROM cg_schools s WHERE s.id=u.school_id AND s.status='active'))
    AND (u.role <> 'teacher' OR u.school_id IS NULL OR EXISTS (
        SELECT 1 FROM cg_teacher_rooms r WHERE r.username=u.username AND r.room_id=n.room_id))"""


def read_token(path):
    path = Path(path)
    if os.name == "posix" and path.stat().st_mode & 0o077:
        raise PermissionError("Restrict the Telegram token file to its owner (chmod 600)")
    token = path.read_text(encoding="utf8").strip()
    if not re.fullmatch(r"\d+:[A-Za-z0-9_-]{30,}", token):
        raise ValueError("The Telegram token file does not contain a bot token")
    return token


def alert_text(note, happened_at, device, place=None):
    room = place or re.sub(r"^room(\d+)$", r"Room \1", device)
    clock = time.strftime("%I:%M %p, %d %b", time.localtime(happened_at)).lstrip("0")
    head = "🔴 ClassGuard: high priority" if note["level"] == "high" else "🟡 ClassGuard: please review"
    # The category is a fixed label. The summary can quote a student, so it stays here.
    return (f"{head}\n{note.get('category') or 'Possible incident'}\n{room}, {clock}\n\n"
            "This is automatic and can be wrong. Sign in to ClassGuard to listen and review.")


def voice_note(wav):
    """Convert to the Opus format that Telegram plays inside the chat."""
    import av  # installed with faster-whisper

    out = io.BytesIO()
    with av.open(io.BytesIO(wav)) as source, av.open(out, "w", format="ogg") as target:
        stream = target.add_stream("libopus", rate=48000, layout="mono")
        stream.bit_rate = 32000
        resampler = av.AudioResampler(format="s16", layout="mono", rate=48000)
        for frame in source.decode(audio=0):
            for part in resampler.resample(frame):
                target.mux(stream.encode(part))
        for part in resampler.resample(None):
            target.mux(stream.encode(part))
        target.mux(stream.encode(None))
    return out.getvalue()


class Refused(Exception):
    def __init__(self, code, retry_after=None):
        super().__init__(f"Telegram answered {code}")
        self.code, self.retry_after = code, retry_after


class Telegram:
    def __init__(self, store, feed, token, api=API):
        self.store, self.feed = store, feed
        self._url = f"{api}/bot{token}/"  # contains the token: never log it
        self.username = None
        self.errors = {}  # one entry per thread, so a working one cannot hide a broken one
        self.codes = {}  # code -> (username, expiry). A restart only means pressing Connect again.
        self.lock = threading.Lock()
        self.stopped, self.wake = threading.Event(), threading.Event()
        with store._tx() as db:
            if not db.execute("SELECT to_regclass('cg_telegram') AS t").fetchone()["t"]:
                raise RuntimeError("Run deploy/telegram-migration.sql before enabling Telegram")
        store.on_add = self.enqueue
        self.threads = [threading.Thread(target=self._loop, args=(step,), daemon=True)
                        for step in (self.listen, self.deliver)]

    def start(self):
        for thread in self.threads:
            thread.start()

    def close(self):
        self.stopped.set()
        self.wake.set()
        self.store.on_add = None
        # The long poll may still be waiting. It is a daemon thread and holds no lock.
        self.threads[1].join(timeout=6)

    def call(self, method, data, wait=5, voice=None):
        body, kind = json.dumps(data).encode(), "application/json"
        if voice is not None:
            edge = secrets.token_hex(16)
            fields = "".join(f'--{edge}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n'
                             f'{v if isinstance(v, str) else json.dumps(v)}\r\n' for k, v in data.items())
            body = (f'{fields}--{edge}\r\nContent-Disposition: form-data; name="voice"; '
                    'filename="alert.ogg"\r\nContent-Type: audio/ogg\r\n\r\n').encode() + voice + (
                        f"\r\n--{edge}--\r\n".encode())
            kind = "multipart/form-data; boundary=" + edge
        request = urllib.request.Request(self._url + method, body, {"Content-Type": kind})
        try:
            with urllib.request.urlopen(request, timeout=wait) as response:
                return json.load(response)["result"]
        except urllib.error.HTTPError as exc:
            try:
                retry = json.load(exc)["parameters"]["retry_after"]
            except (ValueError, KeyError, TypeError, OSError):
                retry = None
            raise Refused(exc.code, retry) from None

    def _loop(self, step):
        offset = 0
        while not self.stopped.is_set():
            pause = 0
            problem = None
            try:
                if not self.username:
                    self.username = self.call("getMe", {})["username"]
                offset = step(offset)
                self.errors.pop(step.__name__, None)
            except Refused as exc:
                problem = {401: "The bot token was refused.", 404: "The bot token was refused.",
                              409: "Another program is using this bot."}.get(
                                  exc.code, "Telegram refused a request.")
                pause = min(exc.retry_after or 10, 300)
            except psycopg.Error:
                problem, pause = "The database is unavailable.", 5
            except (OSError, ValueError, KeyError, TypeError):
                problem, pause = "Telegram cannot be reached.", 5
            except Exception as exc:  # keep alerting after an unexpected fault
                logging.error("ClassGuard Telegram fault (%s)", type(exc).__name__)
                problem, pause = "Telegram alerts had a fault.", 5
            if problem:
                self.errors[step.__name__] = problem
                self.stopped.wait(pause)

    # --- Connecting an account ---

    def offer(self, username):
        now = time.time()
        code = "".join(secrets.choice(ALPHABET) for _ in range(10))
        with self.lock:
            self.codes = {c: v for c, v in self.codes.items() if v[1] > now and v[0] != username}
            self.codes[code] = (username, now + CODE_SECONDS)
        return {"url": f"https://t.me/{self.username}?start={code}", "bot": self.username,
                "code": code, "expires_at": now + CODE_SECONDS}

    def listen(self, offset):
        updates = self.call("getUpdates", dict(offset=offset, limit=20, timeout=25,
                                               allowed_updates=["message"]), wait=35)
        for update in updates:
            offset = update["update_id"] + 1
            message = update.get("message") or {}
            chat = message.get("chat") or {}
            if chat.get("type") == "private" and isinstance(message.get("text"), str):
                reply = self.command(chat["id"], message["text"].split())
                if reply:
                    try:
                        self.call("sendMessage", dict(chat_id=chat["id"], text=reply))
                    except (Refused, OSError):
                        pass  # the connection itself is already saved
        return offset

    def command(self, chat, words):
        if words[:1] == ["/stop"]:
            return "Disconnected. You will not get ClassGuard alerts here." if self.unlink(chat=chat) else None
        if words[:1] != ["/start"]:
            return None
        with self.lock:
            username, expiry = self.codes.pop(words[1].upper() if len(words) == 2 else "", (None, 0))
        if expiry < time.time():
            return "Sign in to ClassGuard, open Phone Alerts and press Connect Telegram to get a new link."
        self.link(username, chat)
        return (f"Connected to ClassGuard as {username}. Alerts will arrive here. "
                "Send /stop to disconnect.")

    def link(self, username, chat):
        with self.store._tx() as db:
            # One Telegram account belongs to one staff account, and the newest link wins.
            db.execute("DELETE FROM cg_telegram WHERE chat_id=%s OR username=%s", (chat, username))
            db.execute("INSERT INTO cg_telegram(username,chat_id) VALUES (%s,%s)", (username, chat))
            _audit(db, username, "telegram connected")
        self.feed.publish({"type": "refresh"})

    def unlink(self, username=None, chat=None):
        with self.store._tx() as db:
            row = db.execute("DELETE FROM cg_telegram WHERE username=%s OR chat_id=%s RETURNING username",
                             (username, chat)).fetchone()
            if row:
                _audit(db, row["username"], "telegram disconnected")
        if row:
            self.feed.publish({"type": "refresh"})
        return bool(row)

    MODE = """SELECT coalesce(s.telegram_mode,g.telegram_mode) AS mode FROM cg_settings g
        JOIN cg_users u ON u.username=%s LEFT JOIN cg_schools s ON s.id=u.school_id"""

    def set_mode(self, username, mode):
        """Applies to the administrator's own school."""
        with self.store._tx() as db:
            if not db.execute("""UPDATE cg_schools SET telegram_mode=%s
                    WHERE id=(SELECT school_id FROM cg_users WHERE username=%s)""", (mode, username)).rowcount:
                db.execute("UPDATE cg_settings SET telegram_mode=%s", (mode,))
            _audit(db, username, "telegram recordings " + ("on" if mode == "clip" else "off"))
        self.feed.publish({"type": "refresh"})

    def state(self, username):
        with self.store._tx() as db:
            mode = db.execute(self.MODE, (username,)).fetchone()["mode"]
            connected = db.execute("SELECT 1 FROM cg_telegram WHERE username=%s", (username,)).fetchone()
            last = db.execute("""SELECT note_id,state,extract(epoch FROM created_at)::double precision AS at
                FROM cg_telegram_queue WHERE username=%s ORDER BY created_at DESC LIMIT 1""", (username,)).fetchone()
        return {"available": True, "bot": self.username, "error": next(iter(list(self.errors.values())), None),
                "connected": bool(connected), "last": last, "mode": mode}

    def test(self, username):
        """Send a test message. Returns False when the account is not connected."""
        with self.store._tx() as db:
            row = db.execute("SELECT chat_id FROM cg_telegram WHERE username=%s", (username,)).fetchone()
        if row:
            self.call("sendMessage", dict(
                chat_id=row["chat_id"], text="ClassGuard test message. Your alerts will arrive here."))
        return bool(row)

    # --- Sending alerts ---

    def enqueue(self, db, row, note):
        """Called inside the transaction that saves the alert."""
        try:
            with db.transaction():  # a savepoint, so a fault here cannot undo the alert
                place = db.execute("""SELECT b.name || ', ' || r.name AS place FROM cg_notes n
                    JOIN cg_rooms r ON r.id=n.room_id JOIN cg_buildings b ON b.id=r.building_id
                    WHERE n.id=%s""", (row["id"],)).fetchone()
                db.execute(f"""INSERT INTO cg_telegram_queue(note_id,username,body)
                    SELECT n.id,u.username,%s FROM cg_telegram t JOIN cg_users u USING(username)
                    JOIN cg_notes n ON n.id=%s WHERE {ALLOWED} AND (%s OR NOT EXISTS (
                        SELECT 1 FROM cg_telegram_queue q WHERE q.username=u.username
                        AND q.created_at > now() - %s * interval '1 second'))""",
                           (alert_text(note, row["happened_at"], row["device"], place and place["place"]), row["id"],
                            note["level"] == "high", QUIET))
        except psycopg.Error as exc:
            logging.error("ClassGuard could not queue a Telegram alert (%s)", type(exc).__name__)
            return
        self.wake.set()

    def due(self, state):
        with self.store._tx() as db:
            return db.execute(f"""SELECT q.note_id,q.username,t.chat_id,q.body FROM cg_telegram_queue q
                JOIN cg_telegram t USING(username) JOIN cg_users u USING(username)
                JOIN cg_notes n ON n.id=q.note_id
                WHERE q.state=%s AND {ALLOWED} ORDER BY q.created_at LIMIT 50""", (state,)).fetchall()

    def mark(self, row, state):
        with self.store._tx() as db:
            db.execute("UPDATE cg_telegram_queue SET state=%s WHERE note_id=%s AND username=%s",
                       (state, row["note_id"], row["username"]))

    def recordings_on(self, username):
        with self.store._tx() as db:
            return db.execute(self.MODE, (username,)).fetchone()["mode"] == "clip"

    def deliver(self, _):
        self.wake.wait(5)
        self.wake.clear()
        with self.store._tx() as db:
            # The text has already arrived when only the recording is late.
            db.execute("""UPDATE cg_telegram_queue SET state=CASE state WHEN 'clip' THEN 'sent' ELSE 'failed' END
                          WHERE state IN ('waiting','clip')
                          AND created_at < now() - %s * interval '1 second'""", (GIVE_UP,))
        for row in self.due("waiting"):
            state = "clip" if self.recordings_on(row["username"]) else "sent"
            try:
                self.call("sendMessage", dict(
                    chat_id=row["chat_id"], text=row["body"], protect_content=True))
            except Refused as exc:
                if exc.code not in (400, 403):
                    raise  # busy or a server fault: keep it waiting and try again
                state = "failed"
                if exc.code == 403:  # they blocked the bot
                    self.unlink(chat=row["chat_id"])
            self.mark(row, state)
        # Recordings go second, so converting or uploading one never delays an alert.
        # One at a time: a new alert is picked up before the next recording.
        for row in self.due("clip")[:1]:
            self.send_clip(row)
            self.wake.set()
        return 0

    def send_clip(self, row):
        if self.recordings_on(row["username"]):  # it may have been turned off since
            with self.store._tx() as db:
                note = db.execute("SELECT event_id,audio FROM cg_notes WHERE id=%s AND expires_at > now()",
                                  (row["note_id"],)).fetchone()
            try:
                wav = self.store._open(note["audio"], b"wav:" + note["event_id"].encode())
                voice = voice_note(wav)
            except Exception as exc:  # a missing converter or unreadable clip will not fix itself
                logging.error("ClassGuard could not prepare a Telegram recording (%s)", type(exc).__name__)
                return self.mark(row, "sent")
            try:
                self.call("sendVoice", dict(
                    chat_id=row["chat_id"], caption="\n".join(row["body"].split("\n")[1:3]),
                    protect_content=True, disable_notification=True), wait=30, voice=voice)
            except Refused as exc:
                if exc.code not in (400, 403, 413):
                    raise
            else:
                with self.store._tx() as db:
                    _audit(db, row["username"], "recording sent to telegram", row["note_id"])
        self.mark(row, "sent")
