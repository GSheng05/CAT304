"""Person 2: Accounts, registration, invites, buildings/rooms, and sensor requests.

Mounted inside create_app() in classguard/secure.py BEFORE app.mount(...) so GET
routes are not shadowed by the static dashboard bundle.
"""
from __future__ import annotations

import hashlib
import hmac
import os
import re
import secrets
import time
from collections import defaultdict

import psycopg
from datetime import datetime, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from pydantic import BaseModel, Field

from .secure import USERNAME, _audit, _derive


# ---------------------------------------------------------------------------
# Request schemas (aligned with Person 1 schema.sql & Person 3 v2 review)
# ---------------------------------------------------------------------------
class SchoolRegisterRequest(BaseModel):
    school_name: str = Field(min_length=2, max_length=200)
    kind: Literal["school", "university"] = "school"
    address: str = Field(default="", max_length=400)
    principal_username: str = Field(min_length=3, max_length=64)
    principal_name: str = Field(min_length=2, max_length=120)
    principal_email: str = Field(min_length=3, max_length=200)
    password: str = Field(min_length=12, max_length=256)


class SchoolStatusRequest(BaseModel):
    status: Literal["active", "rejected", "suspended"]


class InviteCreateRequest(BaseModel):
    email: str = Field(min_length=3, max_length=200)
    expires_in_hours: int = Field(default=168, ge=1, le=720)


class InviteAcceptRequest(BaseModel):
    token: str = Field(min_length=16, max_length=256)
    username: str = Field(min_length=3, max_length=64)
    full_name: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=12, max_length=256)
    # Optional preference fields (never grant room access on their own)
    building_name: str | None = Field(default=None, max_length=120)
    room_name: str | None = Field(default=None, max_length=120)
    floor: str | None = Field(default=None, max_length=32)


class ProfileUpdateRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=3, max_length=200)


class PasswordChangeRequest(BaseModel):
    current_password: str = Field(min_length=1, max_length=256)
    new_password: str = Field(min_length=12, max_length=256)


class StaffStatusRequest(BaseModel):
    status: Literal["active", "disabled"]


class StaffRoomsRequest(BaseModel):
    room_ids: list[int]


class BuildingRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)


class RoomRequest(BaseModel):
    building_id: int
    name: str = Field(min_length=1, max_length=120)
    floor: str = Field(default="", max_length=32)


class SensorRequestCreate(BaseModel):
    room_id: int


class SensorRequestUpdate(BaseModel):
    status: Literal["approved", "rejected", "installed"]
    device_name: str | None = Field(default=None, max_length=64)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
_SCHOOL_TRANSITIONS: dict[str, set[str]] = {
    "pending": {"active", "rejected"},
    "active": {"suspended"},
    "suspended": {"active"},
    "rejected": set(),
}

_SENSOR_TRANSITIONS: dict[str, set[str]] = {
    "requested": {"approved", "rejected"},
    "approved": {"installed"},
    "rejected": set(),
    "installed": set(),
}


def _digest(token: str) -> bytes:
    return hashlib.sha256(token.encode("utf8")).digest()


def _err(code: str, message: str, http_status: int, fields: dict | None = None):
    raise HTTPException(
        status_code=http_status,
        detail={"error": {"code": code, "message": message, "fields": fields or {}}},
    )


def _audit_scoped(db, username: str, action: str, school_id: int | None = None):
    db.execute(
        "INSERT INTO cg_audit(username, action, school_id) VALUES (%s, %s, %s)",
        (username, action, school_id),
    )


def _validate_username(username: str):
    if not re.fullmatch(USERNAME, username) or username == "system":
        _err("INVALID_INPUT", "Invalid username", 400, {"username": "Invalid format"})


_RATE_BUCKETS: dict[str, list[float]] = defaultdict(list)


def _check_rate(key: str, limit: int, window_seconds: int = 60):
    now = time.monotonic()
    hits = [t for t in _RATE_BUCKETS[key] if now - t < window_seconds]
    if len(hits) >= limit:
        _err("RATE_LIMITED", "Too many requests, please try again later", 429)
    hits.append(now)
    _RATE_BUCKETS[key] = hits


# ---------------------------------------------------------------------------
# Router factory
# ---------------------------------------------------------------------------
def create_accounts_router(store, cookie_name: str) -> APIRouter:
    router = APIRouter(prefix="/api", tags=["accounts"])

    def current_user(request: Request) -> dict:
        token = request.cookies.get(cookie_name)
        actor = store.user(token) if token else None
        if not actor:
            _err("UNAUTHORIZED", "Not signed in", 401)
        if actor.get("status") == "disabled":
            _err("UNAUTHORIZED", "Account disabled", 401)
        return actor

    def require_roles(*allowed: str):
        def _dep(actor: dict = Depends(current_user)) -> dict:
            if actor.get("status") != "active" or actor.get("role") not in allowed:
                _err("FORBIDDEN", "Insufficient permissions", 403)
            return actor
        return _dep

    def require_active_school(actor: dict) -> int:
        school_id = actor.get("school_id")
        if school_id is None:
            _err("FORBIDDEN", "No school assigned", 403)
        with store._tx() as db:
            row = db.execute("SELECT status FROM cg_schools WHERE id=%s", (school_id,)).fetchone()
        if not row or row["status"] != "active":
            _err("FORBIDDEN", "School is not active", 403)
        return school_id

    # 1. Schools ------------------------------------------------------------
    @router.post("/schools", status_code=status.HTTP_201_CREATED)
    def register_school(body: SchoolRegisterRequest, request: Request):
        ip = request.client.host if request.client else "unknown"
        _check_rate(f"signup:{ip}", limit=10, window_seconds=300)
        _validate_username(body.principal_username)
        salt = os.urandom(16)
        pw_hash = _derive(body.password, salt)
        with store._tx() as db:
            if db.execute(
                "SELECT 1 FROM cg_users WHERE username=%s OR lower(email)=lower(%s)",
                (body.principal_username, body.principal_email),
            ).fetchone():
                _err("CONFLICT", "Username or email already exists", 409)
            school = db.execute(
                """INSERT INTO cg_schools(name, kind, address, status)
                   VALUES (%s, %s, %s, 'pending')
                   RETURNING id, name, kind, status""",
                (body.school_name.strip(), body.kind, body.address.strip()),
            ).fetchone()
            principal = db.execute(
                """INSERT INTO cg_users(username, role, salt, password_hash, school_id, full_name, email, status)
                   VALUES (%s, 'principal', %s, %s, %s, %s, %s, 'pending')
                   RETURNING username, role, status""",
                (
                    body.principal_username,
                    salt,
                    pw_hash,
                    school["id"],
                    body.principal_name.strip(),
                    body.principal_email.strip().lower(),
                ),
            ).fetchone()
            _audit_scoped(db, "system", f"registered school {school['id']}", school["id"])
        return {"school": school, "principal": principal}

    @router.get("/schools")
    def list_schools(
        status_filter: Literal["pending", "active", "suspended", "rejected"] | None = Query(None, alias="status"),
        actor: dict = Depends(require_roles("operator")),
    ):
        with store._tx() as db:
            if status_filter:
                rows = db.execute(
                    """SELECT id, name, kind, address, status, created_at
                       FROM cg_schools WHERE status=%s ORDER BY id DESC""",
                    (status_filter,),
                ).fetchall()
            else:
                rows = db.execute(
                    "SELECT id, name, kind, address, status, created_at FROM cg_schools ORDER BY id DESC"
                ).fetchall()
        return {"schools": rows}

    @router.get("/schools/{school_id}")
    def get_school(school_id: int, actor: dict = Depends(require_roles("operator"))):
        with store._tx() as db:
            row = db.execute(
                "SELECT id, name, kind, address, status, retention_days, min_level, created_at FROM cg_schools WHERE id=%s",
                (school_id,),
            ).fetchone()
        if not row:
            _err("NOT_FOUND", "School not found", 404)
        return row

    @router.put("/schools/{school_id}/status")
    def update_school_status(
        school_id: int,
        body: SchoolStatusRequest,
        actor: dict = Depends(require_roles("operator")),
    ):
        with store._tx() as db:
            row = db.execute("SELECT id, status FROM cg_schools WHERE id=%s", (school_id,)).fetchone()
            if not row:
                _err("NOT_FOUND", "School not found", 404)
            if body.status not in _SCHOOL_TRANSITIONS.get(row["status"], set()):
                _err("INVALID_TRANSITION", f"Cannot move school from {row['status']} to {body.status}", 400)
            db.execute("UPDATE cg_schools SET status=%s WHERE id=%s", (body.status, school_id))
            if body.status == "active":
                db.execute(
                    "UPDATE cg_users SET status='active' WHERE school_id=%s AND role='principal' AND status='pending'",
                    (school_id,),
                )
            elif body.status == "suspended":
                db.execute(
                    "DELETE FROM cg_sessions WHERE username IN (SELECT username FROM cg_users WHERE school_id=%s)",
                    (school_id,),
                )
            _audit_scoped(db, actor["username"], f"school {school_id} -> {body.status}", school_id)
        return {"id": school_id, "status": body.status}

    # 2. Invites ------------------------------------------------------------
    @router.post("/invites", status_code=status.HTTP_201_CREATED)
    def create_invite(body: InviteCreateRequest, actor: dict = Depends(require_roles("principal"))):
        school_id = require_active_school(actor)
        _check_rate(f"invite_create:{school_id}:{actor['username']}", limit=30, window_seconds=300)
        raw_token = secrets.token_urlsafe(32)
        digest = _digest(raw_token)
        expires_at = datetime.now(timezone.utc) + timedelta(hours=body.expires_in_hours)
        with store._tx() as db:
            db.execute(
                """INSERT INTO cg_invites(token_digest, school_id, email, role, expires_at)
                   VALUES (%s, %s, %s, 'teacher', %s)""",
                (digest, school_id, body.email.strip().lower(), expires_at),
            )
            _audit_scoped(db, actor["username"], f"created invite for {body.email.strip().lower()}", school_id)
        return {
            "id": digest.hex(),
            "email": body.email.strip().lower(),
            "role": "teacher",
            "expires_at": expires_at.isoformat(),
            "invite_token": raw_token,
            "invite_path": f"/#/invite/{raw_token}",
        }

    @router.get("/invites")
    def list_invites(actor: dict = Depends(require_roles("principal"))):
        school_id = require_active_school(actor)
        with store._tx() as db:
            rows = db.execute(
                """SELECT encode(token_digest, 'hex') AS id, email, role, expires_at, used_at
                   FROM cg_invites WHERE school_id=%s ORDER BY expires_at DESC""",
                (school_id,),
            ).fetchall()
        return {"invites": rows}

    @router.delete("/invites/{invite_id}")
    def delete_invite(invite_id: str, actor: dict = Depends(require_roles("principal"))):
        school_id = require_active_school(actor)
        try:
            digest = bytes.fromhex(invite_id)
        except ValueError:
            _err("NOT_FOUND", "Invite not found", 404)
        with store._tx() as db:
            res = db.execute(
                "DELETE FROM cg_invites WHERE token_digest=%s AND school_id=%s AND used_at IS NULL",
                (digest, school_id),
            )
            if res.rowcount == 0:
                _err("NOT_FOUND", "Invite not found", 404)
            _audit_scoped(db, actor["username"], f"revoked invite {invite_id[:8]}", school_id)
        return {"deleted": True, "id": invite_id}

    @router.post("/invites/accept", status_code=status.HTTP_201_CREATED)
    def accept_invite(body: InviteAcceptRequest, request: Request):
        ip = request.client.host if request.client else "unknown"
        _check_rate(f"invite_accept:{ip}", limit=20, window_seconds=300)
        _validate_username(body.username)
        digest = _digest(body.token)
        now = datetime.now(timezone.utc)
        salt = os.urandom(16)
        pw_hash = _derive(body.password, salt)
        with store._tx() as db:
            inv = db.execute(
                "SELECT token_digest, school_id, email, expires_at, used_at FROM cg_invites WHERE token_digest=%s FOR UPDATE",
                (digest,),
            ).fetchone()
            if not inv:
                _err("INVALID_INVITE", "Invite not found", 400)
            if not db.execute(
                "SELECT 1 FROM cg_schools WHERE id=%s AND status='active' FOR SHARE",
                (inv["school_id"],),
            ).fetchone():
                _err("FORBIDDEN", "School is not active", 403)
            if inv["used_at"] is not None:
                _err("INVITE_USED", "Invite already used", 409)
            if inv["expires_at"] < now:
                _err("INVITE_EXPIRED", "Invite has expired", 410)
            if db.execute(
                "SELECT 1 FROM cg_users WHERE username=%s OR lower(email)=lower(%s)",
                (body.username, inv["email"]),
            ).fetchone():
                _err("CONFLICT", "Username or email already exists", 409)
            db.execute(
                """INSERT INTO cg_users(username, role, salt, password_hash, school_id, full_name, email, status)
                   VALUES (%s, 'teacher', %s, %s, %s, %s, %s, 'active')""",
                (body.username, salt, pw_hash, inv["school_id"], body.full_name.strip(), inv["email"]),
            )
            db.execute("UPDATE cg_invites SET used_at=%s WHERE token_digest=%s", (now, digest))
            _audit_scoped(db, body.username, "accepted invite", inv["school_id"])
        return {
            "username": body.username,
            "role": "teacher",
            "school_id": inv["school_id"],
            "status": "active",
            "room_id": None,
        }

    # 3. Profile & Staff ----------------------------------------------------
    @router.get("/profile")
    def get_profile(actor: dict = Depends(current_user)):
        with store._tx() as db:
            row = db.execute(
                "SELECT username, role, school_id, full_name, email, status FROM cg_users WHERE username=%s",
                (actor["username"],),
            ).fetchone()
        return row

    @router.put("/profile")
    def update_profile(body: ProfileUpdateRequest, actor: dict = Depends(current_user)):
        with store._tx() as db:
            if db.execute(
                "SELECT 1 FROM cg_users WHERE lower(email)=lower(%s) AND username<>%s",
                (body.email, actor["username"]),
            ).fetchone():
                _err("CONFLICT", "Email already in use", 409)
            db.execute(
                "UPDATE cg_users SET full_name=%s, email=%s WHERE username=%s",
                (body.full_name.strip(), body.email.strip().lower(), actor["username"]),
            )
            _audit_scoped(db, actor["username"], "updated profile", actor.get("school_id"))
        return {"updated": True, "full_name": body.full_name.strip(), "email": body.email.strip().lower()}

    @router.put("/profile/password")
    def change_password(body: PasswordChangeRequest, request: Request, actor: dict = Depends(current_user)):
        current_token = request.cookies.get(cookie_name)
        current_digest = _digest(current_token) if current_token else None
        with store._tx() as db:
            row = db.execute(
                "SELECT salt, password_hash FROM cg_users WHERE username=%s",
                (actor["username"],),
            ).fetchone()
            if not row or not hmac.compare_digest(row["password_hash"], _derive(body.current_password, row["salt"])):
                _err("UNAUTHORIZED", "Current password is incorrect", 401)
            new_salt = os.urandom(16)
            new_hash = _derive(body.new_password, new_salt)
            db.execute(
                "UPDATE cg_users SET salt=%s, password_hash=%s WHERE username=%s",
                (new_salt, new_hash, actor["username"]),
            )
            if current_digest is not None:
                db.execute("DELETE FROM cg_sessions WHERE username=%s AND digest<>%s", (actor["username"], current_digest))
            else:
                db.execute("DELETE FROM cg_sessions WHERE username=%s", (actor["username"],))
            _audit_scoped(db, actor["username"], "changed password", actor.get("school_id"))
        return {"updated": True}

    @router.get("/staff")
    def list_staff(actor: dict = Depends(require_roles("principal"))):
        school_id = require_active_school(actor)
        with store._tx() as db:
            staff = db.execute(
                """SELECT username, full_name, email, role, status
                   FROM cg_users WHERE school_id=%s AND role='teacher' ORDER BY username""",
                (school_id,),
            ).fetchall()
            for member in staff:
                member["rooms"] = db.execute(
                    """SELECT r.id, b.name AS building_name, r.name
                       FROM cg_teacher_rooms tr
                       JOIN cg_rooms r ON r.id = tr.room_id
                       JOIN cg_buildings b ON b.id = r.building_id
                       WHERE tr.username=%s ORDER BY b.name, r.name""",
                    (member["username"],),
                ).fetchall()
        return {"staff": staff}

    @router.put("/staff/{username}/status")
    def update_staff_status(
        username: str,
        body: StaffStatusRequest,
        actor: dict = Depends(require_roles("principal")),
    ):
        school_id = require_active_school(actor)
        with store._tx() as db:
            row = db.execute(
                "SELECT username FROM cg_users WHERE username=%s AND school_id=%s AND role='teacher'",
                (username, school_id),
            ).fetchone()
            if not row:
                _err("NOT_FOUND", "Staff member not found", 404)
            db.execute("UPDATE cg_users SET status=%s WHERE username=%s", (body.status, username))
            if body.status == "disabled":
                db.execute("DELETE FROM cg_sessions WHERE username=%s", (username,))
            _audit_scoped(db, actor["username"], f"staff {username} -> {body.status}", school_id)
        return {"username": username, "status": body.status}

    @router.put("/staff/{username}/rooms")
    def assign_staff_rooms(
        username: str,
        body: StaffRoomsRequest,
        actor: dict = Depends(require_roles("principal")),
    ):
        school_id = require_active_school(actor)
        with store._tx() as db:
            if not db.execute(
                "SELECT 1 FROM cg_users WHERE username=%s AND school_id=%s AND role='teacher'",
                (username, school_id),
            ).fetchone():
                _err("NOT_FOUND", "Staff member not found", 404)
            if body.room_ids:
                valid = db.execute(
                    """SELECT r.id FROM cg_rooms r
                       JOIN cg_buildings b ON b.id = r.building_id
                       WHERE b.school_id=%s AND r.id = ANY(%s)""",
                    (school_id, body.room_ids),
                ).fetchall()
                if len(valid) != len(set(body.room_ids)):
                    _err("NOT_FOUND", "One or more rooms do not belong to your school", 404)
            db.execute("DELETE FROM cg_teacher_rooms WHERE username=%s", (username,))
            for rid in set(body.room_ids):
                db.execute(
                    "INSERT INTO cg_teacher_rooms(username, room_id) VALUES (%s, %s)",
                    (username, rid),
                )
            _audit_scoped(db, actor["username"], f"assigned rooms to {username}", school_id)
        return {"username": username, "room_ids": sorted(set(body.room_ids))}

    # 4. Buildings & Rooms --------------------------------------------------
    @router.get("/buildings")
    def list_buildings(actor: dict = Depends(require_roles("principal", "teacher"))):
        school_id = require_active_school(actor)
        with store._tx() as db:
            if actor["role"] == "teacher":
                rows = db.execute(
                    """SELECT DISTINCT b.id, b.name
                       FROM cg_buildings b
                       JOIN cg_rooms r ON r.building_id = b.id
                       JOIN cg_teacher_rooms tr ON tr.room_id = r.id
                       WHERE b.school_id=%s AND tr.username=%s ORDER BY b.name""",
                    (school_id, actor["username"]),
                ).fetchall()
            else:
                rows = db.execute(
                    "SELECT id, name FROM cg_buildings WHERE school_id=%s ORDER BY name",
                    (school_id,),
                ).fetchall()
        return {"buildings": rows}

    @router.post("/buildings", status_code=status.HTTP_201_CREATED)
    def create_building(body: BuildingRequest, actor: dict = Depends(require_roles("principal"))):
        school_id = require_active_school(actor)
        with store._tx() as db:
            try:
                row = db.execute(
                    "INSERT INTO cg_buildings(school_id, name) VALUES (%s, %s) RETURNING id, name",
                    (school_id, body.name.strip()),
                ).fetchone()
            except psycopg.errors.UniqueViolation:
                _err("CONFLICT", "Building name already exists in this school", 409)
            _audit_scoped(db, actor["username"], f"created building {row['name']}", school_id)
        return row

    @router.put("/buildings/{building_id}")
    def update_building(
        building_id: int,
        body: BuildingRequest,
        actor: dict = Depends(require_roles("principal")),
    ):
        school_id = require_active_school(actor)
        with store._tx() as db:
            try:
                row = db.execute(
                    "UPDATE cg_buildings SET name=%s WHERE id=%s AND school_id=%s RETURNING id, name",
                    (body.name.strip(), building_id, school_id),
                ).fetchone()
            except psycopg.errors.UniqueViolation:
                _err("CONFLICT", "Building name already exists in this school", 409)
            if not row:
                _err("NOT_FOUND", "Building not found", 404)
            _audit_scoped(db, actor["username"], f"updated building {building_id}", school_id)
        return row

    @router.get("/rooms")
    def list_rooms(actor: dict = Depends(require_roles("principal", "teacher"))):
        school_id = require_active_school(actor)
        with store._tx() as db:
            if actor["role"] == "teacher":
                rows = db.execute(
                    """SELECT r.id, r.building_id, b.name AS building_name, r.name, r.floor
                       FROM cg_rooms r
                       JOIN cg_buildings b ON b.id = r.building_id
                       JOIN cg_teacher_rooms tr ON tr.room_id = r.id
                       WHERE b.school_id=%s AND tr.username=%s ORDER BY b.name, r.name""",
                    (school_id, actor["username"]),
                ).fetchall()
            else:
                rows = db.execute(
                    """SELECT r.id, r.building_id, b.name AS building_name, r.name, r.floor
                       FROM cg_rooms r
                       JOIN cg_buildings b ON b.id = r.building_id
                       WHERE b.school_id=%s ORDER BY b.name, r.name""",
                    (school_id,),
                ).fetchall()
        return {"rooms": rows}

    @router.post("/rooms", status_code=status.HTTP_201_CREATED)
    def create_room(body: RoomRequest, actor: dict = Depends(require_roles("principal"))):
        school_id = require_active_school(actor)
        with store._tx() as db:
            if not db.execute(
                "SELECT 1 FROM cg_buildings WHERE id=%s AND school_id=%s",
                (body.building_id, school_id),
            ).fetchone():
                _err("NOT_FOUND", "Building not found", 404)
            try:
                row = db.execute(
                    "INSERT INTO cg_rooms(building_id, name, floor) VALUES (%s, %s, %s) RETURNING id, building_id, name, floor",
                    (body.building_id, body.name.strip(), body.floor.strip()),
                ).fetchone()
            except psycopg.errors.UniqueViolation:
                _err("CONFLICT", "Room name already exists in this building", 409)
            _audit_scoped(db, actor["username"], f"created room {row['name']}", school_id)
        return row

    @router.put("/rooms/{room_id}")
    def update_room(
        room_id: int,
        body: RoomRequest,
        actor: dict = Depends(require_roles("principal")),
    ):
        school_id = require_active_school(actor)
        with store._tx() as db:
            if not db.execute(
                "SELECT 1 FROM cg_buildings WHERE id=%s AND school_id=%s",
                (body.building_id, school_id),
            ).fetchone():
                _err("NOT_FOUND", "Building not found", 404)
            try:
                row = db.execute(
                    """UPDATE cg_rooms r SET building_id=%s, name=%s, floor=%s
                       FROM cg_buildings b
                       WHERE r.id=%s AND r.building_id = b.id AND b.school_id=%s
                       RETURNING r.id, r.building_id, r.name, r.floor""",
                    (body.building_id, body.name.strip(), body.floor.strip(), room_id, school_id),
                ).fetchone()
            except psycopg.errors.UniqueViolation:
                _err("CONFLICT", "Room name already exists in this building", 409)
            if not row:
                _err("NOT_FOUND", "Room not found", 404)
            _audit_scoped(db, actor["username"], f"updated room {room_id}", school_id)
        return row

    # 5. Sensor Requests ----------------------------------------------------
    @router.post("/sensor-requests", status_code=status.HTTP_201_CREATED)
    def create_sensor_request(
        body: SensorRequestCreate,
        actor: dict = Depends(require_roles("teacher", "principal")),
    ):
        school_id = require_active_school(actor)
        with store._tx() as db:
            room = db.execute(
                """SELECT r.id FROM cg_rooms r
                   JOIN cg_buildings b ON b.id = r.building_id
                   WHERE r.id=%s AND b.school_id=%s""",
                (body.room_id, school_id),
            ).fetchone()
            if not room:
                _err("NOT_FOUND", "Room not found", 404)
            if actor["role"] == "teacher" and not db.execute(
                "SELECT 1 FROM cg_teacher_rooms WHERE username=%s AND room_id=%s",
                (actor["username"], body.room_id),
            ).fetchone():
                _err("FORBIDDEN", "Not assigned to this room", 403)
            if db.execute(
                "SELECT 1 FROM cg_sensor_requests WHERE room_id=%s AND status IN ('requested', 'approved')",
                (body.room_id,),
            ).fetchone():
                _err("CONFLICT", "An active sensor request already exists for this room", 409)
            row = db.execute(
                """INSERT INTO cg_sensor_requests(room_id, requested_by, status)
                   VALUES (%s, %s, 'requested')
                   RETURNING id, room_id, status, requested_by, requested_at""",
                (body.room_id, actor["username"]),
            ).fetchone()
            _audit_scoped(db, actor["username"], f"requested sensor for room {body.room_id}", school_id)
        return row

    @router.get("/sensor-requests")
    def list_sensor_requests(actor: dict = Depends(require_roles("teacher", "principal", "operator"))):
        # Outside the transaction: this check takes the same lock and would wait for itself.
        school_id = None if actor["role"] == "operator" else require_active_school(actor)
        with store._tx() as db:
            if actor["role"] == "operator":
                rows = db.execute(
                    """SELECT sr.id, b.school_id, s.name AS school_name, sr.room_id,
                              b.name AS building_name, r.name AS room_name,
                              sr.requested_by, sr.status, sr.decided_by, sr.requested_at, sr.decided_at, sr.installed_at
                       FROM cg_sensor_requests sr
                       JOIN cg_rooms r ON r.id = sr.room_id
                       JOIN cg_buildings b ON b.id = r.building_id
                       JOIN cg_schools s ON s.id = b.school_id
                       ORDER BY sr.id DESC"""
                ).fetchall()
            elif actor["role"] == "teacher":
                rows = db.execute(
                    """SELECT sr.id, b.school_id, s.name AS school_name, sr.room_id,
                              b.name AS building_name, r.name AS room_name,
                              sr.requested_by, sr.status, sr.decided_by, sr.requested_at, sr.decided_at, sr.installed_at
                       FROM cg_sensor_requests sr
                       JOIN cg_rooms r ON r.id = sr.room_id
                       JOIN cg_buildings b ON b.id = r.building_id
                       JOIN cg_schools s ON s.id = b.school_id
                       WHERE b.school_id=%s AND sr.requested_by=%s ORDER BY sr.id DESC""",
                    (school_id, actor["username"]),
                ).fetchall()
            else:
                rows = db.execute(
                    """SELECT sr.id, b.school_id, s.name AS school_name, sr.room_id,
                              b.name AS building_name, r.name AS room_name,
                              sr.requested_by, sr.status, sr.decided_by, sr.requested_at, sr.decided_at, sr.installed_at
                       FROM cg_sensor_requests sr
                       JOIN cg_rooms r ON r.id = sr.room_id
                       JOIN cg_buildings b ON b.id = r.building_id
                       JOIN cg_schools s ON s.id = b.school_id
                       WHERE b.school_id=%s ORDER BY sr.id DESC""",
                    (school_id,),
                ).fetchall()
        return {"requests": rows}

    @router.put("/sensor-requests/{request_id}")
    def update_sensor_request(
        request_id: int,
        body: SensorRequestUpdate,
        actor: dict = Depends(require_roles("principal", "operator")),
    ):
        now = datetime.now(timezone.utc)
        with store._tx() as db:
            sr = db.execute(
                """SELECT sr.id, sr.room_id, sr.status, b.school_id
                   FROM cg_sensor_requests sr
                   JOIN cg_rooms r ON r.id = sr.room_id
                   JOIN cg_buildings b ON b.id = r.building_id
                   WHERE sr.id=%s FOR UPDATE""",
                (request_id,),
            ).fetchone()
            if not sr:
                _err("NOT_FOUND", "Sensor request not found", 404)
            if actor["role"] == "principal" and sr["school_id"] != actor.get("school_id"):
                _err("NOT_FOUND", "Sensor request not found", 404)
            # Ask here directly. require_active_school takes the same lock and would wait for itself.
            if not db.execute(
                "SELECT 1 FROM cg_schools WHERE id=%s AND status='active' FOR SHARE",
                (sr["school_id"],),
            ).fetchone():
                _err("FORBIDDEN", "School is not active", 403)
            if body.status in ("approved", "rejected") and actor["role"] != "principal":
                _err("FORBIDDEN", "Only principals can approve or reject requests", 403)
            if body.status == "installed" and actor["role"] != "operator":
                _err("FORBIDDEN", "Only operators can mark sensors installed", 403)
            if body.status not in _SENSOR_TRANSITIONS.get(sr["status"], set()):
                _err("INVALID_TRANSITION", f"Cannot move request from {sr['status']} to {body.status}", 400)

            if body.status == "installed":
                if not body.device_name:
                    _err("INVALID_INPUT", "device_name is required to install", 400)
                dev = db.execute(
                    "SELECT id, room_id FROM cg_devices WHERE name=%s FOR UPDATE",
                    (body.device_name,),
                ).fetchone()
                if dev and dev["room_id"] is not None and dev["room_id"] != sr["room_id"]:
                    _err("CONFLICT", "Device is already assigned to another room", 409)
                if dev:
                    db.execute("UPDATE cg_devices SET room_id=%s, status='active' WHERE id=%s", (sr["room_id"], dev["id"]))
                else:
                    db.execute(
                        "INSERT INTO cg_devices(name, room_id, status) VALUES (%s, %s, 'active')",
                        (body.device_name, sr["room_id"]),
                    )
                db.execute(
                    "UPDATE cg_sensor_requests SET status='installed', installed_at=%s WHERE id=%s",
                    (now, request_id),
                )
            else:
                db.execute(
                    "UPDATE cg_sensor_requests SET status=%s, decided_by=%s, decided_at=%s WHERE id=%s",
                    (body.status, actor["username"], now, request_id),
                )
            _audit_scoped(db, actor["username"], f"sensor request {request_id} -> {body.status}", sr["school_id"])
        return {
            "id": request_id,
            "status": body.status,
            "device_name": body.device_name,
            "decided_by": actor["username"],
        }

    # 6. Devices ------------------------------------------------------------
    @router.delete("/devices/{device_name}/room")
    def unlink_device(device_name: str, actor: dict = Depends(require_roles("operator"))):
        with store._tx() as db:
            dev = db.execute(
                "SELECT id, room_id FROM cg_devices WHERE name=%s FOR UPDATE", (device_name,)
            ).fetchone()
            if not dev:
                _err("NOT_FOUND", "Device not found", 404)
            if dev["room_id"] is None:
                _err("CONFLICT", "Device is not linked to a room", 409)
            school_id = db.execute(
                """SELECT b.school_id FROM cg_rooms r
                   JOIN cg_buildings b ON b.id = r.building_id WHERE r.id=%s""",
                (dev["room_id"],),
            ).fetchone()["school_id"]
            db.execute("UPDATE cg_devices SET room_id=NULL, last_seen=NULL WHERE id=%s", (dev["id"],))
            _audit_scoped(db, actor["username"], f"unlinked device {device_name}", school_id)
        return {"device_name": device_name, "room_id": None}

    return router
