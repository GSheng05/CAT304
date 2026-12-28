"""Integration tests for Person 2 (classguard/accounts.py) against PostgreSQL.

Covers the core security rules:
- Wrong role (403)
- Wrong school (404)
- Expired invite (410)
- Already-used invite (409)
- Pending school cannot access alerts (403)
"""
import os
import secrets
from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from classguard.accounts import _digest
from classguard.secure import _derive, create_app
from classguard.server import Feed
from tests.test_secure import ORIGIN, database, isolated, secured  # noqa: F401


def _seed_user(store, username, password, role, school_id=None, status="active", email=None):
    salt = os.urandom(16)
    pw_hash = _derive(password, salt)
    with store._tx() as db:
        db.execute(
            """INSERT INTO cg_users(username, role, salt, password_hash, school_id, full_name, email, status)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s)""",
            (username, role, salt, pw_hash, school_id, username, email or f"{username}@example.test", status),
        )


def _seed_school(store, name, status="active"):
    with store._tx() as db:
        return db.execute(
            "INSERT INTO cg_schools(name, status) VALUES (%s, %s) RETURNING id",
            (name, status),
        ).fetchone()["id"]


def _seed_invite(store, school_id, email, *, expires_in_hours=24, used_at=None):
    raw_token = secrets.token_urlsafe(32)
    expires_at = datetime.now(timezone.utc) + timedelta(hours=expires_in_hours)
    with store._tx() as db:
        db.execute(
            """INSERT INTO cg_invites(token_digest, school_id, email, role, expires_at, used_at)
               VALUES (%s, %s, %s, 'teacher', %s, %s)""",
            (_digest(raw_token), school_id, email, expires_at, used_at),
        )
    return raw_token


def _login(client, username, password):
    res = client.post("/api/login", json={"username": username, "password": password})
    assert res.status_code == 200, res.text


def test_wrong_role_cannot_approve_school(secured):  # noqa: F811
    pw = secrets.token_urlsafe(20)
    school_a = _seed_school(secured, "School A", "active")
    school_b = _seed_school(secured, "School B", "pending")
    _seed_user(secured, "principal_a", pw, "principal", school_id=school_a)
    _seed_user(secured, "teacher_a", pw, "teacher", school_id=school_a)

    app = create_app(secured, Feed(), {}, ORIGIN)
    with TestClient(app, base_url=ORIGIN, headers={"origin": ORIGIN}) as client:
        for user in ("teacher_a", "principal_a"):
            _login(client, user, pw)
            res = client.put(f"/api/schools/{school_b}/status", json={"status": "active"})
            assert res.status_code == 403


def test_wrong_role_cannot_create_invite(secured):  # noqa: F811
    pw = secrets.token_urlsafe(20)
    school_a = _seed_school(secured, "School A", "active")
    _seed_user(secured, "teacher_a", pw, "teacher", school_id=school_a)
    _seed_user(secured, "operator_1", pw, "operator", school_id=None)

    app = create_app(secured, Feed(), {}, ORIGIN)
    with TestClient(app, base_url=ORIGIN, headers={"origin": ORIGIN}) as client:
        for user in ("teacher_a", "operator_1"):
            _login(client, user, pw)
            res = client.post("/api/invites", json={"email": "new@school.edu.example"})
            assert res.status_code == 403


def test_wrong_school_returns_404(secured):  # noqa: F811
    pw = secrets.token_urlsafe(20)
    school_a = _seed_school(secured, "School A", "active")
    school_b = _seed_school(secured, "School B", "active")
    _seed_user(secured, "principal_a", pw, "principal", school_id=school_a)
    with secured._tx() as db:
        b_building = db.execute(
            "INSERT INTO cg_buildings(school_id, name) VALUES (%s, 'Block B') RETURNING id",
            (school_b,),
        ).fetchone()["id"]
        b_room = db.execute(
            "INSERT INTO cg_rooms(building_id, name, floor) VALUES (%s, 'Room B1', '1') RETURNING id",
            (b_building,),
        ).fetchone()["id"]
    inv_token = _seed_invite(secured, school_b, "b_teacher@school.edu.example")
    inv_id = _digest(inv_token).hex()

    app = create_app(secured, Feed(), {}, ORIGIN)
    with TestClient(app, base_url=ORIGIN, headers={"origin": ORIGIN}) as client:
        _login(client, "principal_a", pw)
        assert client.put(f"/api/buildings/{b_building}", json={"name": "Stolen"}).status_code == 404
        assert client.put(f"/api/rooms/{b_room}", json={"building_id": b_building, "name": "Stolen", "floor": "1"}).status_code == 404
        assert client.delete(f"/api/invites/{inv_id}").status_code == 404


def test_expired_invite_rejected(secured):  # noqa: F811
    school_a = _seed_school(secured, "School A", "active")
    expired_token = _seed_invite(secured, school_a, "late@school.edu.example", expires_in_hours=-1)

    app = create_app(secured, Feed(), {}, ORIGIN)
    with TestClient(app, base_url=ORIGIN, headers={"origin": ORIGIN}) as client:
        res = client.post("/api/invites/accept", json={
            "token": expired_token,
            "username": "late_teacher",
            "full_name": "Late Teacher",
            "password": "example-password-123",
            "building_name": "Block A",
            "room_name": "Room 101",
            "floor": "1",
        })
        assert res.status_code == 410


def test_used_invite_rejected(secured):  # noqa: F811
    school_a = _seed_school(secured, "School A", "active")
    used_token = _seed_invite(
        secured,
        school_a,
        "used@school.edu.example",
        expires_in_hours=24,
        used_at=datetime.now(timezone.utc),
    )

    app = create_app(secured, Feed(), {}, ORIGIN)
    with TestClient(app, base_url=ORIGIN, headers={"origin": ORIGIN}) as client:
        res = client.post("/api/invites/accept", json={
            "token": used_token,
            "username": "duplicate_teacher",
            "full_name": "Duplicate Teacher",
            "password": "example-password-123",
            "building_name": "Block A",
            "room_name": "Room 101",
            "floor": "1",
        })
        assert res.status_code == 409


def test_pending_school_cannot_view_alerts(secured):  # noqa: F811
    pw = secrets.token_urlsafe(20)
    school_p = _seed_school(secured, "Pending School", "pending")
    _seed_user(secured, "principal_p", pw, "principal", school_id=school_p, status="active")

    app = create_app(secured, Feed(), {}, ORIGIN)
    with TestClient(app, base_url=ORIGIN, headers={"origin": ORIGIN}) as client:
        _login(client, "principal_p", pw)
        res = client.get("/api/incidents")
        assert res.status_code == 403


def test_listing_sensor_requests_does_not_freeze_the_server(secured):  # noqa: F811
    """The school check must not wait for the database lock that the list already holds."""
    import threading

    password = "a long test password"
    school = secured.db.execute(
        "INSERT INTO cg_schools(name,status) VALUES ('School A','active') RETURNING id").fetchone()["id"]
    secured.create_user("head", password, "principal", school)
    secured.create_user("teach", password, "teacher", school)
    secured.create_user("ops", password, "operator")
    app = create_app(secured, Feed(), {}, ORIGIN)
    codes = []

    def visit():
        with TestClient(app, base_url=ORIGIN, headers={"origin": ORIGIN}) as client:
            for name in ("ops", "teach", "head"):
                client.post("/api/login", json={"username": name, "password": password})
                codes.append(client.get("/api/sensor-requests").status_code)

    thread = threading.Thread(target=visit, daemon=True)
    thread.start()
    thread.join(15)
    assert codes == [200, 200, 200]
