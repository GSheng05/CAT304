"""Authenticated dashboard and PostgreSQL store for the split prototype only."""

import asyncio
import hashlib
import hmac
import io
import wave
import json
import logging
import os
import re
import secrets
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager, contextmanager
from pathlib import Path
from threading import Lock
from typing import Literal
from urllib.parse import urlsplit

import psycopg
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from fastapi import (
    Depends,
    Query,
    FastAPI,
    HTTPException,
    Request,
    Response,
    WebSocket,
    WebSocketDisconnect,
)
from fastapi.exceptions import RequestValidationError
from fastapi.staticfiles import StaticFiles
from psycopg.rows import dict_row
from pydantic import BaseModel, Field

from .server import DIST

SESSION_SECONDS = 8 * 3600
USERNAME = r"^[A-Za-z0-9_.-]{1,64}$"
PUBLIC_FIELDS = "id, event_id, happened_at, device, level, outcome, details, category, review_by, reviewed_at, revision, responder, responded_at, extract(epoch FROM expires_at)::double precision AS expires_at"


def _derive(password, salt):
    return hashlib.scrypt(
        password.encode(), salt=salt, n=2**15, r=8, p=3, maxmem=64 * 1024**2, dklen=32
    )


def _digest(token):
    return hashlib.sha256(token.encode()).digest()


def may_see_alerts(actor):
    # The caller separately verifies that unscoped accounts are on a standalone database.
    return (
        actor["role"] in ("teacher", "principal")
        and actor["status"] == "active"
        and actor["school_status"] in (None, "active")
    )


# A row belongs to the caller's school. No school matches only rows without one.
MINE = "school_id IS NOT DISTINCT FROM %s::integer"
# Alerts are also limited to a teacher's own rooms. No teacher means no room limit.
SEEN = MINE + (
    " AND (%s::text IS NULL OR room_id IN"
    " (SELECT room_id FROM cg_teacher_rooms WHERE username=%s))"
)
FROM_DEVICE = object()


def own_rooms_only(actor):
    """The username to limit by, or None for principals and accounts without a school."""
    if actor["role"] == "teacher" and actor["school_id"] is not None:
        return actor["username"]
    return None


def _audit(db, username, action, note_id=None, school=None):
    db.execute(
        """INSERT INTO cg_audit(username,action,note_id,school_id) VALUES (%s,%s,%s,
           coalesce(%s::integer,(SELECT school_id FROM cg_users WHERE username=%s)))""",
        (username, action, note_id, school, username),
    )


def _placement(db, device, *, lock=False):
    return db.execute(
        """SELECT b.school_id, d.room_id FROM cg_devices d JOIN cg_rooms r ON r.id=d.room_id
           JOIN cg_buildings b ON b.id=r.building_id WHERE d.name=%s AND d.status='active'""" + (" FOR SHARE OF d" if lock else ""),
        (device,),
    ).fetchone() or {"school_id": None, "room_id": None}


def _policy(db, school, lock=""):
    if school is None:
        return db.execute("SELECT retention_days,min_level FROM cg_settings" + lock).fetchone()
    return db.execute(
        "SELECT retention_days,min_level FROM cg_schools WHERE id=%s" + lock, (school,)
    ).fetchone()


class AlreadyResponding(Exception):
    """Carries the username of the person who is already going."""


class Store:
    """One serialised PostgreSQL connection per small, single-worker installation."""

    def __init__(self, dsn, key_path):
        path = Path(key_path)
        if os.name == "posix" and path.stat().st_mode & 0o077:
            raise PermissionError("Restrict the evidence key to its owner (chmod 600)")
        key = path.read_bytes()
        if len(key) != 32:
            raise ValueError("Expected a 32-byte evidence key")
        self.cipher = AESGCM(key)
        self.lock = Lock()
        self.dsn = dsn
        self.on_add = self.on_respond = None  # Telegram, when enabled
        self.db = self._connect()
        try:
            with self._tx() as db:
                # Bootstrap once under the installation role. A restricted service
                # role can subsequently run without CREATE or trigger authority.
                if not db.execute("SELECT to_regclass('cg_settings') AS installed").fetchone()[
                    "installed"
                ]:
                    db.execute(Path(__file__).with_name("schema.sql").read_text(encoding="utf8"))
                    db.execute(
                        "INSERT INTO cg_settings(key_check) VALUES (%s)",
                        (self._seal(b"ClassGuard", b"key"),),
                    )
                check = db.execute("SELECT key_check FROM cg_settings").fetchone()
                if not check:
                    raise RuntimeError("Missing key check. Restore the original settings.")
                self._open(check["key_check"], b"key")
        except Exception:
            self.close()
            raise

    def _connect(self):
        # A stalled transaction must not hold the shared database lock forever.
        # PostgreSQL cancels a statement rather than blindly replaying it.
        db = psycopg.connect(self.dsn, autocommit=True, row_factory=dict_row, connect_timeout=5)
        try:
            db.execute("SET statement_timeout = 5000")
            db.execute("SET lock_timeout = 3000")
        except Exception:
            db.close()
            raise
        return db

    @contextmanager
    def _tx(self):
        with self.lock:
            if self.db.closed or self.db.broken:
                # Never blindly replay an ambiguous transaction. Revalidate the key
                # on a newly connected session before allowing any new operation.
                self.db = self._connect()
                try:
                    row = self.db.execute("SELECT key_check FROM cg_settings").fetchone()
                    if not row or self._open(row["key_check"], b"key") != b"ClassGuard":
                        raise RuntimeError("Evidence key check failed after reconnect")
                except Exception:
                    self.db.close()
                    raise
            with self.db.transaction():
                yield self.db

    def close(self):
        self.db.close()

    def _seal(self, raw, aad):
        nonce = os.urandom(12)
        return nonce + self.cipher.encrypt(nonce, raw, aad)

    def _open(self, encrypted, aad):
        return self.cipher.decrypt(encrypted[:12], encrypted[12:], aad)

    def _public(self, row):
        aad = row.pop("event_id").encode()
        details = json.loads(self._open(row.pop("details"), b"note:" + aad))
        if row.get("category") == "Uncategorised" and details.get("category"):
            row["category"] = details["category"]
        return {**details, **row}

    def settings(self, school=FROM_DEVICE):
        with self._tx() as db:
            # The detection server asks without a school: use the school of its sensor.
            if school is FROM_DEVICE:
                school = _placement(db, "room1")["school_id"]
            return _policy(db, school)

    def configure(self, actor, retention_days, min_level, school=None):
        with self._tx() as db:
            if school is None:
                db.execute(
                    "UPDATE cg_settings SET retention_days=%s,min_level=%s", (retention_days, min_level)
                )
            else:
                db.execute(
                    "UPDATE cg_schools SET retention_days=%s,min_level=%s WHERE id=%s",
                    (retention_days, min_level, school),
                )
            # Shortening applies immediately. Lengthening never revives or extends old evidence.
            db.execute(
                """UPDATE cg_notes SET expires_at=least(expires_at,
                          to_timestamp(happened_at) + %s * interval '24 hours')
                    WHERE """ + MINE,
                (retention_days, school),
            )
            _audit(db, actor, f"policy {retention_days} days / {min_level}", school=school)
            self._purge(db)

    def candidate_scope(self, device):
        """Pin the placement before inference without holding locks during inference."""
        with self._tx() as db:
            place = _placement(db, device)
            if place["room_id"] is None and db.execute("SELECT 1 FROM cg_schools LIMIT 1").fetchone():
                return None
            return place["school_id"], place["room_id"]

    def add(self, event_id, note, happened_at, device, wav, *, expected_scope=None):
        if not event_id or not wav or note.get("level") not in ("review", "high"):
            raise ValueError("Incomplete incident")
        with self._tx() as db:
            place = _placement(db, device, lock=expected_scope is not None)
            school = place["school_id"]
            if expected_scope is not None and expected_scope != (school, place["room_id"]):
                raise ValueError("Sensor moved during verification")
            cfg = _policy(db, school, " FOR SHARE")
            expiry = happened_at + cfg["retention_days"] * 86400
            if expiry <= time.time() or (cfg["min_level"] == "high" and note["level"] != "high"):
                return None
            inserted = db.execute(
                "INSERT INTO cg_seen(event_id) VALUES (%s) ON CONFLICT DO NOTHING", (event_id,)
            )
            if not inserted.rowcount:
                return None
            aad = event_id.encode()
            note = dict(note)
            try:
                with wave.open(io.BytesIO(wav), "rb") as audio:
                    note["audio_seconds"] = audio.getnframes() / audio.getframerate()
            except (wave.Error, EOFError):
                note["audio_seconds"] = None
            row = db.execute(
                f"""INSERT INTO cg_notes
                (event_id,happened_at,expires_at,device,level,details,audio,category,school_id,room_id)
                VALUES (%s,%s,to_timestamp(%s),%s,%s,%s,%s,%s,%s,%s) RETURNING {PUBLIC_FIELDS}""",
                (
                    event_id,
                    happened_at,
                    expiry,
                    device,
                    note["level"],
                    self._seal(json.dumps(note, allow_nan=False).encode(), b"note:" + aad),
                    self._seal(wav, b"wav:" + aad),
                    str(note.get("category") or "Uncategorised")[:100],
                    school,
                    place["room_id"],
                ),
            ).fetchone()
            _audit(db, "system", "verified", row["id"], school)
            if self.on_add:
                self.on_add(db, row, note)
            return self._public(row)

    def recent(self, school=None, teacher=None):
        with self._tx() as db:
            return [
                self._public(r)
                for r in db.execute(f"""SELECT {PUBLIC_FIELDS} FROM cg_notes
                    WHERE expires_at > now() AND {SEEN}
                    ORDER BY happened_at DESC,id DESC LIMIT 100""", (school, teacher, teacher))
            ]

    def detail(self, note_id, school=None, teacher=None):
        with self._tx() as db:
            row = db.execute(f"SELECT {PUBLIC_FIELDS} FROM cg_notes WHERE id=%s AND expires_at > now() AND {SEEN}", (note_id, school, teacher, teacher)).fetchone()
            if not row:
                raise KeyError(note_id)
            return self._public(row)

    def recent_ids(self, school=None, teacher=None):
        with self._tx() as db:
            return [r["id"] for r in db.execute(
                f"SELECT id FROM cg_notes WHERE expires_at > now() AND {SEEN} ORDER BY id DESC LIMIT 100", (school, teacher, teacher))]

    def ids_after(self, after, school=None, teacher=None):
        with self._tx() as db:
            rows = db.execute(f"""SELECT id FROM cg_notes WHERE expires_at > now() AND id > %s AND {SEEN}
                ORDER BY id ASC LIMIT 101""", (after, school, teacher, teacher)).fetchall()
            return [r["id"] for r in rows[:100]], len(rows) > 100

    def search(self, *, q="", category="", level="", outcome="", start=0., end=1e12, sort="newest", limit=25, offset=0, school=None, teacher=None):
        # Search only explicitly indexed metadata. Transcripts remain encrypted.
        order = {"newest": "happened_at DESC,id DESC", "oldest": "happened_at ASC,id ASC",
                 "priority": "CASE WHEN outcome IS NULL OR outcome='unsure' THEN 0 ELSE 1 END,CASE WHEN level='high' THEN 0 ELSE 1 END,happened_at DESC,id DESC"}[sort]
        where = """expires_at > now() AND happened_at >= %s AND happened_at < %s
            AND (%s='' OR strpos(lower(category || ' ' || device || ' ' || id::text),lower(%s))>0)
            AND (%s='' OR category=%s) AND (%s='' OR level=%s)
            AND (%s='' OR coalesce(outcome,'pending')=%s
                OR (%s='unresolved' AND (outcome IS NULL OR outcome='unsure'))
                OR (%s='reviewed' AND outcome IN ('real','harmless'))) AND """ + SEEN
        args = (start,end,q,q,category,category,level,level,outcome,outcome,outcome,outcome,school,teacher,teacher)
        with self._tx() as db:
            total = db.execute("SELECT count(*) AS n FROM cg_notes WHERE " + where,args).fetchone()["n"]
            rows = db.execute(f"SELECT {PUBLIC_FIELDS} FROM cg_notes WHERE {where} ORDER BY {order} LIMIT %s OFFSET %s",
                              (*args,limit,offset)).fetchall()
            return dict(notes=[self._public(r) for r in rows], total=total)

    def analytics(self, start, end, school=None, teacher=None, day_offset_minutes=0):
        offset = day_offset_minutes * 60
        with self._tx() as db:
            rows = db.execute(f"""SELECT category,level,coalesce(outcome,'pending') AS outcome,
                floor((happened_at+%s)/86400)*86400-%s AS day,count(*) AS n FROM cg_notes
                WHERE expires_at > now() AND happened_at >= %s AND happened_at < %s AND {SEEN}
                GROUP BY 1,2,3,4 ORDER BY 4""",(offset,offset,start,end,school,teacher,teacher)).fetchall()
            return {"start":start,"end":end,"groups":rows}

    def history(self, note_id, school=None, teacher=None):
        with self._tx() as db:
            if not db.execute(f"SELECT 1 FROM cg_notes WHERE id=%s AND expires_at > now() AND {SEEN}", (note_id, school, teacher, teacher)).fetchone():
                raise KeyError(note_id)
            return db.execute("""SELECT extract(epoch FROM at)::double precision AS at, username,action
                FROM cg_audit WHERE note_id=%s AND action LIKE 'reviewed as %%'
                ORDER BY id DESC LIMIT 50""", (note_id,)).fetchall()

    def audio(self, note_id, actor, school=None, teacher=None):
        with self._tx() as db:
            row = db.execute(
                f"SELECT event_id,audio FROM cg_notes WHERE id=%s AND expires_at > now() AND {SEEN}",
                (note_id, school, teacher, teacher),
            ).fetchone()
            if not row:
                raise KeyError(note_id)
            _audit(db, actor, "played", note_id)
            return self._open(row["audio"], b"wav:" + row["event_id"].encode())

    def review(self, note_id, outcome, actor, revision=None, school=None, teacher=None):
        with self._tx() as db:
            row = db.execute(
                f"""UPDATE cg_notes SET outcome=%s, review_by=%s,
                              reviewed_at=extract(epoch FROM clock_timestamp()), revision=revision+1 WHERE id=%s
                              AND (%s::integer IS NULL OR revision=%s) AND expires_at > now() AND {SEEN}
                              RETURNING {PUBLIC_FIELDS}""",
                (outcome, actor, note_id, revision, revision, school, teacher, teacher),
            ).fetchone()
            if not row:
                if revision is not None and db.execute(f"SELECT 1 FROM cg_notes WHERE id=%s AND expires_at > now() AND {SEEN}", (note_id, school, teacher, teacher)).fetchone():
                    raise ValueError("Review changed")
                raise KeyError(note_id)
            _audit(db, actor, "reviewed as " + outcome, note_id)
            return self._public(row)

    def respond(self, note_id, actor, going=True, school=None, teacher=None):
        """Say that this person is, or is no longer, going. Returns how many others were told."""
        with self._tx() as db:
            row = db.execute(f"SELECT responder FROM cg_notes WHERE id=%s AND expires_at > now() AND {SEEN} FOR UPDATE",
                             (note_id, school, teacher, teacher)).fetchone()
            if not row:
                raise KeyError(note_id)
            if going and row["responder"] not in (None, actor):
                raise AlreadyResponding(row["responder"])
            if going == (row["responder"] == actor):
                return 0  # a repeated press changes nothing
            db.execute("""UPDATE cg_notes SET responder=%s, responded_at=CASE WHEN %s
                          THEN extract(epoch FROM clock_timestamp()) END WHERE id=%s""",
                       (actor if going else None, going, note_id))
            _audit(db, actor, "responding" if going else "cancelled responding", note_id)
        return self.on_respond(note_id, actor, going) if self.on_respond else 0

    def delete(self, note_id, actor, school=None):
        with self._tx() as db:
            if not db.execute(
                f"DELETE FROM cg_notes WHERE id=%s AND expires_at > now() AND {MINE}", (note_id, school)
            ).rowcount:
                raise KeyError(note_id)
            _audit(db, actor, "deleted", note_id)

    @staticmethod
    def _purge(db):
        removed = db.execute("""WITH expired AS (DELETE FROM cg_notes WHERE expires_at <= now() RETURNING id, school_id)
            INSERT INTO cg_audit(username,action,note_id,school_id)
            SELECT 'system','expired',id,school_id FROM expired""").rowcount
        db.execute("DELETE FROM cg_sessions WHERE expires_at <= now()")
        db.execute("""DELETE FROM cg_seen s WHERE forget_after <= now()
                      AND NOT EXISTS (SELECT FROM cg_notes n WHERE n.event_id=s.event_id)""")
        return removed

    def purge(self):
        with self._tx() as db:
            return self._purge(db)

    def audit_page(self, q="", actor="", action="", start=0., end=1e12, limit=50, offset=0, note_id=None, school=None):
        where = """extract(epoch FROM at) >= %s AND extract(epoch FROM at) < %s
            AND (%s='' OR strpos(lower(username || ' ' || action),lower(%s))>0)
            AND (%s='' OR username=%s) AND (%s='' OR action=%s)
            AND (%s::bigint IS NULL OR note_id=%s) AND """ + MINE
        args=(start,end,q,q,actor,actor,action,action,note_id,note_id,school)
        with self._tx() as db:
            total=db.execute("SELECT count(*) AS n FROM cg_audit WHERE "+where,args).fetchone()["n"]
            rows=db.execute("""SELECT extract(epoch FROM at)::double precision AS at, username,action,note_id
                FROM cg_audit WHERE """+where+" ORDER BY id DESC LIMIT %s OFFSET %s",(*args,limit,offset)).fetchall()
            return dict(entries=rows,total=total)

    def audit(self):
        with self._tx() as db:
            return db.execute("""SELECT extract(epoch FROM at)::double precision AS at,
                username,action,note_id FROM cg_audit ORDER BY id DESC LIMIT 200""").fetchall()

    def live_status(self, school, status, teacher=None):
        """Sensor health is only for the school that the room1 sensor is linked to."""
        with self._tx() as db:
            sensor = _placement(db, "room1")
            if sensor["school_id"] == school and (teacher is None or db.execute(
                "SELECT 1 FROM cg_teacher_rooms WHERE username=%s AND room_id=%s",
                (teacher, sensor["room_id"]),
            ).fetchone()):
                return dict(status)
        shared = {key: status[key] for key in ("verifier", "database") if key in status}
        return {"mode": "No Sensor Installed", **shared}

    def create_user(self, username, password, role, school=None):
        if role == "operator" and school is not None:
            raise ValueError("An operator account has no school")
        if (
            not re.fullmatch(USERNAME, username)
            or username == "system"
            or role not in ("teacher", "principal", "operator")
        ):
            raise ValueError("Invalid username or role")
        if not 12 <= len(password) <= 256:
            raise ValueError("Password must contain 12–256 characters")
        salt = os.urandom(16)
        derived = _derive(password, salt)
        with self._tx() as db:
            if school is not None and not db.execute(
                "SELECT 1 FROM cg_schools WHERE id=%s", (school,)
            ).fetchone():
                raise ValueError("No school has that id")
            db.execute(
                "INSERT INTO cg_users(username,role,salt,password_hash,school_id) VALUES (%s,%s,%s,%s,%s)",
                (username, role, salt, derived, school),
            )
            _audit(db, "system", f"provisioned {role} {username}", school=school)

    def login(self, username, password, old_token):
        with self._tx() as db:
            row = db.execute("SELECT * FROM cg_users WHERE username=%s", (username,)).fetchone()
        derived = _derive(password, row["salt"] if row else bytes(16))
        if not row or not hmac.compare_digest(row["password_hash"], derived):
            return None
        if row["status"] == "disabled":
            return None
        token = secrets.token_urlsafe(32)
        with self._tx() as db:
            db.execute("DELETE FROM cg_sessions WHERE digest=%s", (_digest(old_token),))
            db.execute(
                """INSERT INTO cg_sessions(digest,username,expires_at)
                          VALUES (%s,%s,now()+%s * interval '1 second')""",
                (_digest(token), username, SESSION_SECONDS),
            )
            _audit(db, username, "login")
        return token, self.user(token)

    def user(self, token):
        if not token:
            return None
        with self._tx() as db:
            return db.execute(
                """SELECT u.username, u.role, u.school_id, u.status, s.status AS school_status
                              FROM cg_sessions c JOIN cg_users u USING(username)
                              LEFT JOIN cg_schools s ON s.id=u.school_id
                              WHERE c.digest=%s AND c.expires_at > now() AND u.status <> 'disabled'""",
                (_digest(token),),
            ).fetchone()

    def logout(self, token):
        with self._tx() as db:
            row = db.execute(
                "DELETE FROM cg_sessions WHERE digest=%s RETURNING username", (_digest(token),)
            ).fetchone()
            if row:
                _audit(db, row["username"], "logout")


class Credentials(BaseModel):
    username: str = Field(pattern=USERNAME, max_length=64)
    password: str = Field(min_length=1, max_length=256)


class Policy(BaseModel):
    retention_days: int = Field(strict=True, ge=1, le=365)
    min_level: Literal["review", "high"]


def create_app(store, feed, status, origin, dist=DIST, telegram=None):
    site = urlsplit(origin)
    tls = site.scheme == "https"
    if (
        not site.hostname
        or site.username
        or site.path
        or site.query
        or site.fragment
        or (
            not tls
            and (site.scheme != "http" or site.hostname not in {"localhost", "127.0.0.1", "::1"})
        )
    ):
        raise ValueError("Set a single HTTPS origin without a path. HTTP is for loopback only.")
    cookie = "__Host-cg" if tls else "cg"
    attempts = defaultdict(deque)
    login_lock = Lock()

    def refresh():
        feed.publish({"type": "refresh"})

    @asynccontextmanager
    async def lifespan(app):
        feed.loop = asyncio.get_running_loop()

        async def expire():
            while True:
                try:
                    if await asyncio.to_thread(store.purge):
                        refresh()
                except psycopg.Error:
                    logging.error(
                        "ClassGuard purge failed. Check PostgreSQL and restart the service."
                    )
                await asyncio.sleep(60)

        worker = asyncio.create_task(expire())
        try:
            yield
        finally:
            worker.cancel()
            await asyncio.gather(worker, return_exceptions=True)
            feed.loop = None

    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)

    @app.exception_handler(RequestValidationError)
    async def invalid_input(request, exc):
        # The framework's default error body can echo submitted credentials.
        return Response(status_code=422)

    @app.middleware("http")
    async def same_origin(request: Request, call_next):
        h = request.headers
        if (
            h.get("host") != site.netloc
            or request.url.scheme != site.scheme
            or h.get("sec-fetch-site", "same-origin") not in ("none", "same-origin")
            or h.get("origin", origin) != origin
            or (request.method not in ("GET", "HEAD") and h.get("origin") != origin)
        ):
            return Response(status_code=403)
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'; "
            f"connect-src 'self' {'wss' if tls else 'ws'}://{site.netloc}"
        )
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        return response

    def user(request: Request):
        actor = store.user(request.cookies.get(cookie))
        if not actor:
            raise HTTPException(401, "Sign in")
        return actor

    def authorised(actor):
        if not may_see_alerts(actor):
            return False
        if actor["school_id"] is not None:
            return actor["school_status"] == "active"
        # Legacy standalone demos have no tenant rows. Once onboarding starts,
        # unplaced incidents must never be accessible as a shared tenant.
        with store._tx() as db:
            return not db.execute("SELECT 1 FROM cg_schools LIMIT 1").fetchone()

    def staff(actor=Depends(user)):
        if not authorised(actor):
            raise HTTPException(403, "Account cannot access alerts")
        return actor

    def principal(actor=Depends(staff)):
        if actor["role"] != "principal":
            raise HTTPException(403, "Principal required")
        return actor

    @app.post("/api/login")
    def login(request: Request, response: Response, credentials: Credentials):
        if request.headers.get("content-type", "").split(";")[0] != "application/json":
            raise HTTPException(415, "JSON required")
        ip = request.client.host if request.client else "unknown"
        key = (credentials.username, ip)
        with login_lock:
            now = time.monotonic()
            bucket = attempts[key]
            while bucket and bucket[0] < now - 60:
                bucket.popleft()
            if len(bucket) >= 15:
                raise HTTPException(429, "Try again in a minute")
            result = store.login(
                credentials.username, credentials.password, request.cookies.get(cookie, "")
            )
            if not result:
                bucket.append(now)
                raise HTTPException(401, "Invalid username or password")
            attempts.pop(key, None)
        token, actor = result
        response.set_cookie(
            cookie, token, httponly=True, samesite="strict", secure=tls, max_age=SESSION_SECONDS
        )
        return actor

    @app.post("/api/logout")
    def logout(request: Request):
        store.logout(request.cookies.get(cookie, ""))
        response = Response(status_code=204)
        response.delete_cookie(cookie, secure=tls, httponly=True, samesite="strict")
        refresh()
        return response

    @app.get("/api/me")
    def me(actor=Depends(user)):
        return actor

    def bot(actor=Depends(staff)):
        if telegram is None or not telegram.username:
            raise HTTPException(503, "Telegram is not available")
        return telegram

    @app.get("/api/telegram")
    def telegram_state(actor=Depends(staff)):
        return telegram.state(actor["username"]) if telegram else {"available": False}

    @app.post("/api/telegram")
    def telegram_connect(actor=Depends(staff), bot=Depends(bot)):
        return bot.offer(actor["username"])

    @app.delete("/api/telegram")
    def telegram_disconnect(actor=Depends(user)):
        if telegram:
            telegram.unlink(username=actor["username"])
        return Response(status_code=204)

    @app.put("/api/telegram/mode/{mode}")
    def telegram_mode(mode: Literal["text", "clip"], actor=Depends(principal)):
        if telegram is None:
            raise HTTPException(503, "Telegram is not available")
        telegram.set_mode(actor["username"], mode)
        return Response(status_code=204)

    @app.post("/api/telegram/test")
    def telegram_test(actor=Depends(staff), bot=Depends(bot)):
        try:
            sent = bot.test(actor["username"])
        except Exception:
            raise HTTPException(502, "Telegram did not accept the message") from None
        if not sent:
            raise HTTPException(409, "Connect Telegram first")
        return Response(status_code=204)

    @app.get("/api/campus")
    def campus(actor=Depends(staff)):
        teacher = own_rooms_only(actor)
        with store._tx() as db:
            rooms = db.execute("""
                SELECT r.id,r.name,r.floor,b.name AS building_name,s.name AS school_name,
                    ARRAY(SELECT d.name FROM cg_devices d WHERE d.room_id=r.id
                        AND d.status='active' ORDER BY d.name) AS devices,
                    ARRAY(SELECT n.id FROM cg_notes n WHERE n.room_id=r.id
                        AND n.school_id=b.school_id AND n.expires_at>now()
                        AND (n.outcome IS NULL OR n.outcome='unsure')
                        ORDER BY n.happened_at DESC LIMIT 5) AS attention
                FROM cg_rooms r JOIN cg_buildings b ON r.building_id=b.id
                JOIN cg_schools s ON s.id=b.school_id
                WHERE s.id=%s AND s.status='active' AND (%s::text IS NULL OR EXISTS (
                    SELECT 1 FROM cg_teacher_rooms tr WHERE tr.username=%s AND tr.room_id=r.id))
                ORDER BY b.name,r.floor,r.name LIMIT 200
            """, (actor["school_id"], teacher, teacher)).fetchall()
            return {"rooms": rooms}

    def operator(actor=Depends(user)):
        if actor["role"] != "operator" or actor["status"] != "active":
            raise HTTPException(403, "Operator required")
        return actor

    # Oversight of every school. Only these plain columns: never details (words, sounds,
    # summary), audio, or the names of staff. The operator cannot open, review or answer an alert.
    @app.get("/api/platform/alerts")
    def oversight(days: int = Query(30, ge=1, le=365), actor=Depends(operator)):
        with store._tx() as db:
            return {"days": days, "schools": db.execute("""SELECT s.id,s.name,s.status,count(n.id) AS total,
                count(*) FILTER (WHERE n.level='high') AS high,
                count(n.id) FILTER (WHERE n.outcome IS NULL OR n.outcome='unsure') AS unreviewed,
                count(n.responded_at) AS responded,
                percentile_cont(0.5) WITHIN GROUP (ORDER BY n.responded_at-n.happened_at)
                    FILTER (WHERE n.responded_at IS NOT NULL) AS response_seconds,
                max(n.happened_at) AS latest
                FROM cg_schools s LEFT JOIN cg_notes n ON n.school_id=s.id AND n.expires_at>now()
                    AND n.happened_at >= extract(epoch FROM now())-%s
                WHERE s.status IN ('active','suspended') GROUP BY s.id ORDER BY s.name,s.id LIMIT 200""",
                (days * 86400,)).fetchall()}

    @app.get("/api/platform/alerts/{school_id}")
    def school_alerts(school_id: int, days: int = Query(30, ge=1, le=365), limit: int = Query(25, ge=1, le=100),
                      offset: int = Query(0, ge=0), actor=Depends(operator)):
        with store._tx() as db:
            school = db.execute("SELECT id,name,status FROM cg_schools WHERE id=%s AND status IN ('active','suspended')",
                                (school_id,)).fetchone()
            if not school:
                raise HTTPException(404, "School unavailable")
            # The school's principal sees this in their audit log. Refreshing does not repeat it.
            seen = f"viewed alerts of school {school_id}"
            if not db.execute("""SELECT 1 FROM cg_audit WHERE username=%s AND action=%s
                    AND at > now() - interval '10 minutes' LIMIT 1""", (actor["username"], seen)).fetchone():
                _audit(db, actor["username"], seen, school=school_id)
            where = """n.school_id=%s AND n.expires_at>now()
                AND n.happened_at >= extract(epoch FROM now())-%s"""
            total = db.execute("SELECT count(*) AS n FROM cg_notes n WHERE " + where,
                               (school_id, days * 86400)).fetchone()["n"]
            rows = db.execute("""SELECT n.id,n.category,n.level,n.happened_at,n.outcome,
                n.responded_at-n.happened_at AS response_seconds,b.name AS building,r.name AS room
                FROM cg_notes n LEFT JOIN cg_rooms r ON r.id=n.room_id
                LEFT JOIN cg_buildings b ON b.id=r.building_id WHERE """ + where +
                " ORDER BY n.happened_at DESC,n.id DESC LIMIT %s OFFSET %s",
                (school_id, days * 86400, limit, offset)).fetchall()
            return {"school": school, "days": days, "total": total, "alerts": rows}

    @app.get("/api/platform/{section}")
    def platform(section: Literal["devices", "system", "audit"], actor=Depends(operator)):
        with store._tx() as db:
            if section == "system":
                db.execute("SELECT 1")
                return {"database": "connected", **{
                    key: status.get(key) for key in ("broker", "verifier", "degraded", "queue_depth")
                }}
            if section == "devices":
                rows = db.execute("""SELECT d.name,d.status,d.room_id,d.last_seen,
                    r.name AS room,b.name AS building,s.name AS school
                    FROM cg_devices d LEFT JOIN cg_rooms r ON r.id=d.room_id
                    LEFT JOIN cg_buildings b ON b.id=r.building_id
                    LEFT JOIN cg_schools s ON s.id=b.school_id
                    ORDER BY d.name LIMIT 200""").fetchall()
                return {"devices": rows}
            # Restrict platform history to deployment and school decisions.
            rows = db.execute("""SELECT at,username,school_id,action FROM cg_audit
                WHERE note_id IS NULL AND (action LIKE 'unlinked device %'
                    OR action ~ '^(registered school [0-9]+|(school|sensor request) [0-9]+ -> [a-z]+|viewed alerts of school [0-9]+)$')
                ORDER BY id DESC LIMIT 100""").fetchall()
            return {"entries": rows}

    @app.get("/api/settings")
    def settings(actor=Depends(principal)):
        return store.settings(actor["school_id"])

    @app.put("/api/settings")
    def change_settings(policy: Policy, actor=Depends(principal)):
        store.configure(actor["username"], policy.retention_days, policy.min_level, actor["school_id"])
        refresh()
        return store.settings(actor["school_id"])

    @app.get("/api/monitor")
    def monitor(after: int | None = Query(None, ge=0), actor=Depends(staff)):
        school = actor["school_id"]
        ids, more = (store.recent_ids(school, own_rooms_only(actor)), False) if after is None else store.ids_after(after, school, own_rooms_only(actor))
        return {"ids": ids, "more": more, "status": store.live_status(school, status, own_rooms_only(actor))}

    @app.get("/api/analytics")
    def analytics(start: float = Query(0, ge=0), end: float = Query(1e12, gt=0),
                  day_offset_minutes: int = Query(0, ge=-720, le=840), actor=Depends(staff)):
        if end <= start:
            raise HTTPException(422, "Invalid date range")
        return store.analytics(start, end, actor["school_id"], own_rooms_only(actor), day_offset_minutes)

    @app.get("/api/incidents")
    def incidents(q: str = Query("", max_length=100), category: str = Query("", max_length=100),
                  level: Literal["", "review", "high"] = "", outcome: Literal["", "pending", "real", "harmless", "unsure", "unresolved", "reviewed"] = "",
                  start: float = Query(0, ge=0), end: float = Query(1e12, gt=0),
                  sort: Literal["newest", "oldest", "priority"] = "newest",
                  limit: int = Query(25, ge=1, le=100), offset: int = Query(0, ge=0), actor=Depends(staff)):
        if end <= start:
            raise HTTPException(422, "Invalid date range")
        return store.search(q=q, category=category, level=level, outcome=outcome, start=start, end=end,
                            sort=sort, limit=limit, offset=offset, school=actor["school_id"],
                            teacher=own_rooms_only(actor))

    @app.get("/api/audit")
    def audit(q: str = Query("", max_length=100), actor_name: str = Query("", max_length=64),
              action: str = Query("", max_length=100), start: float = Query(0, ge=0),
              end: float = Query(1e12, gt=0), limit: int = Query(50, ge=1, le=100),
              offset: int = Query(0, ge=0), actor=Depends(principal)):
        return store.audit_page(q=q, actor=actor_name, action=action, start=start, end=end, limit=limit, offset=offset, school=actor["school_id"])

    @app.get("/api/notes/{note_id}")
    def detail(note_id: int, actor=Depends(staff)):
        return found(store.detail, note_id, actor["school_id"], own_rooms_only(actor))

    @app.get("/api/notes/{note_id}/history")
    def history(note_id: int, actor=Depends(staff)):
        return {"entries": found(store.history, note_id, actor["school_id"], own_rooms_only(actor))}

    @app.get("/api/notes")
    def notes(actor=Depends(staff)):
        school = actor["school_id"]
        return {"notes": store.recent(school, own_rooms_only(actor)), "status": store.live_status(school, status, own_rooms_only(actor))}

    def found(action, *args):
        try:
            return action(*args)
        except KeyError:
            raise HTTPException(404, "Incident unavailable") from None

    @app.get("/api/notes/{note_id}/audio")
    def audio(note_id: int, actor=Depends(staff)):
        return Response(found(store.audio, note_id, actor["username"], actor["school_id"], own_rooms_only(actor)), media_type="audio/wav")

    @app.put("/api/notes/{note_id}/review/{outcome}")
    def review(note_id: int, outcome: Literal["real", "harmless", "unsure"],
               revision: int | None = Query(None, ge=0), actor=Depends(staff)):
        try:
            record = found(store.review, note_id, outcome, actor["username"], revision,
                           actor["school_id"], own_rooms_only(actor))
        except ValueError:
            raise HTTPException(409, "Another staff member updated this review") from None
        refresh()
        return record

    def answer(note_id, actor, going):
        try:
            told = found(store.respond, note_id, actor["username"], going, actor["school_id"], own_rooms_only(actor))
        except AlreadyResponding:
            raise HTTPException(409, "Someone else is already responding") from None
        refresh()
        return {"told": told}

    @app.put("/api/notes/{note_id}/respond")
    def respond(note_id: int, actor=Depends(staff)):
        return answer(note_id, actor, True)

    @app.delete("/api/notes/{note_id}/respond")
    def cancel_response(note_id: int, actor=Depends(staff)):
        return answer(note_id, actor, False)

    @app.delete("/api/notes/{note_id}")
    def delete(note_id: int, actor=Depends(principal)):
        found(store.delete, note_id, actor["username"], actor["school_id"])
        refresh()
        return Response(status_code=204)

    def watching(token):
        actor = store.user(token)
        return actor if actor and authorised(actor) else None

    @app.websocket("/ws")
    async def live(socket: WebSocket):
        token = socket.cookies.get(cookie)
        if (
            socket.headers.get("host") != site.netloc
            or socket.headers.get("origin") != origin
            or socket.url.scheme != ("wss" if tls else "ws")
            or not await asyncio.to_thread(watching, token)
        ):
            await socket.close(1008)
            return
        messages = asyncio.Queue(maxsize=32)
        feed.clients.add(messages)
        await socket.accept()
        receive = asyncio.create_task(socket.receive_text())
        pending = asyncio.create_task(messages.get())
        try:
            while True:
                done, _ = await asyncio.wait(
                    (receive, pending), timeout=15, return_when=asyncio.FIRST_COMPLETED
                )
                if receive in done:
                    receive.result()
                    receive = asyncio.create_task(socket.receive_text())
                actor = await asyncio.to_thread(watching, token)
                if not actor:
                    await socket.close(1008)
                    return
                if pending in done:
                    message = pending.result()
                    if "status" in message:
                        own = await asyncio.to_thread(store.live_status, actor["school_id"], message["status"], own_rooms_only(actor))
                        message = {**message, "status": own}
                    await socket.send_json(message)
                    pending = asyncio.create_task(messages.get())
        except WebSocketDisconnect:
            pass
        finally:
            feed.clients.discard(messages)
            receive.cancel()
            pending.cancel()
            await asyncio.gather(receive, pending, return_exceptions=True)
    
    from .accounts import create_accounts_router
    app.include_router(create_accounts_router(store, cookie))

    if Path(dist).is_dir():
        app.mount("/", StaticFiles(directory=dist, html=True))
    return app
