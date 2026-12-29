"""Two made-up schools: neither may see or change anything of the other's."""
import secrets
import time

import pytest
from fastapi.testclient import TestClient

from classguard.secure import create_app
from classguard.server import Feed
from tests.test_secure import ORIGIN, database, isolated, secured  # noqa: F401  (fixtures)


def make_school(store, name, device, password):
    def new(sql, *values):
        return store.db.execute(sql + " RETURNING id", values).fetchone()["id"]

    school = new("INSERT INTO cg_schools(name,status) VALUES (%s,'active')", name)
    building = new("INSERT INTO cg_buildings(school_id,name) VALUES (%s,'Block A')", school)
    room = new("INSERT INTO cg_rooms(building_id,name) VALUES (%s,'Room')", building)
    new("INSERT INTO cg_devices(name,room_id) VALUES (%s,%s)", device, room)
    store.create_user(device, password, "principal")
    store.db.execute("UPDATE cg_users SET school_id=%s WHERE username=%s", (school, device))
    note = store.add(device, {"level": "high", "summary": name}, time.time(), device, b"made up")
    return school, note["id"]


def test_two_schools_are_separate(secured):  # noqa: F811
    password = secrets.token_urlsafe(20)
    a, note_a = make_school(secured, "School A", "room1", password)
    b, note_b = make_school(secured, "School B", "room2", password)
    app = create_app(secured, Feed(), {}, ORIGIN)
    with TestClient(app, base_url=ORIGIN, headers={"origin": ORIGIN}) as client:
        assert client.post("/api/login", json={"username": "room1", "password": password}).status_code == 200
        other = f"/api/notes/{note_b}"
        for path in (other, other + "/audio", other + "/history"):
            assert client.get(path).status_code == 404
        assert client.put(other + "/review/real").status_code == 404
        assert client.put(other + "/review/real?revision=0").status_code == 404
        assert client.delete(other).status_code == 404
        assert [n["id"] for n in client.get("/api/notes").json()["notes"]] == [note_a]
        assert client.get("/api/incidents").json()["total"] == 1
        assert client.get("/api/monitor").json()["ids"] == [note_a]
        assert client.get("/api/monitor?after=0").json()["ids"] == [note_a]
        assert sum(g["n"] for g in client.get("/api/analytics").json()["groups"]) == 1
        entries = client.get("/api/audit").json()["entries"]
        assert entries and all(e["note_id"] != note_b and e["username"] != "room2" for e in entries)

        policy = {"retention_days": 5, "min_level": "high"}
        assert client.put("/api/settings", json=policy).json() == policy

    assert secured.settings(b) == {"retention_days": 30, "min_level": "review"}
    assert secured.settings() == policy  # the detection server follows room1's school
    assert secured.detail(note_b, b)["revision"] == 0
    days = "SELECT round((extract(epoch FROM expires_at)-happened_at)/86400) AS d FROM cg_notes WHERE id=%s"
    assert secured.db.execute(days, (note_a,)).fetchone()["d"] == 5
    assert secured.db.execute(days, (note_b,)).fetchone()["d"] == 30


def test_teacher_sees_only_own_rooms(secured):  # noqa: F811
    password = secrets.token_urlsafe(20)
    school, mine = make_school(secured, "School A", "room1", password)
    db = secured.db
    building = db.execute("SELECT id FROM cg_buildings").fetchone()["id"]
    room = db.execute(
        "INSERT INTO cg_rooms(building_id,name) VALUES (%s,'Other') RETURNING id", (building,)
    ).fetchone()["id"]
    db.execute("INSERT INTO cg_devices(name,room_id) VALUES ('room2',%s)", (room,))
    other_id = secured.add("other", {"level": "high"}, time.time(), "room2", b"made up")["id"]
    secured.create_user("teacher1", password, "teacher")
    db.execute("UPDATE cg_users SET school_id=%s WHERE username='teacher1'", (school,))

    app = create_app(secured, Feed(), {}, ORIGIN)
    with TestClient(app, base_url=ORIGIN, headers={"origin": ORIGIN}) as client:
        client.post("/api/login", json={"username": "teacher1", "password": password})
        # No room assigned yet: nothing is visible.
        assert client.get("/api/notes").json()["notes"] == []
        assert client.get(f"/api/notes/{mine}").status_code == 404

        db.execute(
            """INSERT INTO cg_teacher_rooms(username,room_id)
               SELECT 'teacher1',room_id FROM cg_devices WHERE name='room1'"""
        )
        assert client.get(f"/api/notes/{mine}").status_code == 200
        other = f"/api/notes/{other_id}"
        for path in (other, other + "/audio", other + "/history"):
            assert client.get(path).status_code == 404
        assert client.put(other + "/review/real").status_code == 404
        assert client.put(other + "/review/real?revision=0").status_code == 404
        assert [n["id"] for n in client.get("/api/notes").json()["notes"]] == [mine]
        assert client.get("/api/incidents").json()["total"] == 1
        assert client.get("/api/monitor").json()["ids"] == [mine]
        assert client.get("/api/monitor?after=0").json()["ids"] == [mine]
        assert sum(g["n"] for g in client.get("/api/analytics").json()["groups"]) == 1


def test_principal_manages_school_and_operator_cannot(secured):  # noqa: F811
    password = secrets.token_urlsafe(20)
    school, _ = make_school(secured, "School A", "room1", password)
    secured.create_user("principal1", password, "principal")
    secured.db.execute("UPDATE cg_users SET school_id=%s WHERE username='principal1'", (school,))
    secured.create_user("operator1", password, "operator")

    app = create_app(secured, Feed(), {}, ORIGIN)
    with TestClient(app, base_url=ORIGIN, headers={"origin": ORIGIN}) as client:
        for username, expected in (("principal1", 200), ("operator1", 403)):
            client.post("/api/login", json={"username": username, "password": password})
            assert client.get("/api/settings").status_code == expected
            assert client.get("/api/audit").status_code == expected


def test_live_status_stays_with_the_sensor_school(secured):  # noqa: F811
    password = secrets.token_urlsafe(20)
    a, _ = make_school(secured, "School A", "room1", password)
    b, _ = make_school(secured, "School B", "room2", password)
    secured.create_user("principal_a", password, "principal", a)
    secured.create_user("principal_b", password, "principal", b)
    with pytest.raises(ValueError):
        secured.create_user("operator1", password, "operator", a)
    with pytest.raises(ValueError):
        secured.create_user("nobody", password, "teacher", b + 1000)

    full = {"mode": "Live Mode", "verifier": "local", "database": "connected",
            "edge": {"capture_ok": True}, "missed": 1, "error": "made up", "last_stored_at": 1.0}
    none = {"mode": "No Sensor Installed", "verifier": "local", "database": "connected"}
    feed = Feed()
    app = create_app(secured, feed, full, ORIGIN)
    with TestClient(app, base_url=ORIGIN, headers={"origin": ORIGIN}) as client:
        def check(username, expected):
            client.post("/api/login", json={"username": username, "password": password})
            for path in ("/api/monitor", "/api/monitor?after=0", "/api/notes"):
                assert client.get(path).json()["status"] == expected
            with client.websocket_connect("wss://classguard.test/ws") as socket:
                feed.publish({"type": "status", "status": full})
                assert socket.receive_json() == {"type": "status", "status": expected}
                # Let the app process disconnect before TestClient cancels its task.
                socket.close()
                deadline = time.monotonic() + 3
                while feed.clients and time.monotonic() < deadline:
                    time.sleep(0.01)
                assert not feed.clients

        check("principal_a", full)
        check("principal_b", none)
        # Move the sensor: its status follows it to the other school.
        secured.db.execute(
            """UPDATE cg_devices SET room_id=(SELECT room_id FROM cg_devices WHERE name='room2')
               WHERE name='room1'"""
        )
        check("principal_a", none)
        check("principal_b", full)


def test_only_operator_can_unlink_a_sensor(secured):  # noqa: F811
    password = secrets.token_urlsafe(20)
    school, _ = make_school(secured, "School A", "room1", password)
    secured.create_user("operator1", password, "operator")
    app = create_app(secured, Feed(), {}, ORIGIN)
    with TestClient(app, base_url=ORIGIN, headers={"origin": ORIGIN}) as client:
        client.post("/api/login", json={"username": "room1", "password": password})
        assert client.delete("/api/devices/room1/room").status_code == 403
        client.post("/api/login", json={"username": "operator1", "password": password})
        assert client.delete("/api/devices/missing/room").status_code == 404
        assert client.delete("/api/devices/room1/room").status_code == 200
        assert client.delete("/api/devices/room1/room").status_code == 409
    one = lambda sql: secured.db.execute(sql).fetchone()
    assert one("SELECT room_id FROM cg_devices WHERE name='room1'")["room_id"] is None
    entry = one("SELECT username, school_id FROM cg_audit WHERE action='unlinked device room1'")
    assert (entry["username"], entry["school_id"]) == ("operator1", school)


def test_transfer_and_suspension(secured):
    """Use the same session through revocation and the real installation route."""
    password = secrets.token_urlsafe(20)
    a, old = make_school(secured, "A", "room1", password)
    scope = secured.candidate_scope("room1")
    assert scope[0] == a
    b, _ = make_school(secured, "B", "other", password)
    db = secured.db
    room = db.execute("SELECT room_id FROM cg_devices WHERE name='other'").fetchone()["room_id"]
    secured.create_user("ops", password, "operator")
    secured.create_user("unplaced", password, "principal")
    secured.create_user("staff", password, "teacher", b)
    app = create_app(secured, Feed(), {"edge": {"capture_ok": True}}, ORIGIN)
    with TestClient(app, base_url=ORIGIN, headers={"origin": ORIGIN}) as c:
        def login(name):
            assert c.post("/api/login", json={"username": name, "password": password}).status_code == 200

        login("other")
        invite = c.post("/api/invites", json={"email": "fixture@example.test"}).json()
        request = c.post("/api/sensor-requests", json={"room_id": room}).json()
        url = f"/api/sensor-requests/{request['id']}"
        db.execute("UPDATE cg_schools SET status='suspended' WHERE id=%s", (b,))
        for state in ("approved", "rejected"):
            assert c.put(url, json={"status": state}).status_code == 403
        assert c.get("/api/monitor").status_code == 403
        assert c.post("/api/invites/accept", json={
            "token": invite["invite_token"], "username": "test_teacher", "full_name": "Test Teacher",
            "password": password, "building_name": "Block A", "room_name": "Room", "floor": "1"
        }).status_code == 403
        db.execute("UPDATE cg_schools SET status='active' WHERE id=%s", (b,))
        assert c.put(url, json={"status": "approved"}).status_code == 200
        login("ops")
        install = {"status": "installed", "device_name": "room1"}
        assert c.put(url, json=install).status_code == 409
        db.execute("UPDATE cg_devices SET last_seen=now() WHERE name='room1'")
        assert c.delete("/api/devices/room1/room").json() == {"device_name": "room1", "room_id": None}
        assert c.delete("/api/devices/room1/room").status_code == 409
        assert db.execute("SELECT last_seen FROM cg_devices WHERE name='room1'").fetchone()["last_seen"] is None
        assert secured.candidate_scope("room1") is None
        gap = secured.add("gap", {"level": "high"}, time.time(), "room1", b"fixture")["id"]
        db.execute("UPDATE cg_schools SET status='suspended' WHERE id=%s", (b,))
        assert c.put(url, json=install).status_code == 403
        db.execute("UPDATE cg_schools SET status='active' WHERE id=%s", (b,))
        assert c.put(url, json=install).status_code == 200
        with pytest.raises(ValueError, match="Sensor moved"):
            secured.add("late", {"level": "high"}, time.time(), "room1", b"fixture", expected_scope=scope)
        new = secured.add("new", {"level": "high"}, time.time(), "room1", b"fixture")["id"]
        for name in ("ops", "unplaced"):
            login(name)
            assert c.get("/api/monitor").status_code == 403
        login("room1")
        assert c.get("/api/monitor").json()["ids"] == [old]
        assert c.get(f"/api/notes/{new}/audio").status_code == 404
        assert c.get("/api/audit?q=unlinked").json()["total"] == 1
        login("other")
        assert c.get("/api/audit?q=unlinked").json()["total"] == 0
        for note in (old, gap):
            assert c.get(f"/api/notes/{note}").status_code == 404
        assert c.get(f"/api/notes/{new}/audio").content == b"fixture"
        login("staff")
        assert c.get("/api/campus").json()["rooms"] == []
        assert "edge" not in c.get("/api/monitor").json()["status"]
        db.execute("INSERT INTO cg_teacher_rooms VALUES ('staff',%s)", (room,))
        [assigned] = c.get("/api/campus").json()["rooms"]
        assert assigned["id"] == room and "room1" in assigned["devices"]
        assert new in assigned["attention"] and old not in assigned["attention"]
        assert new in c.get("/api/monitor").json()["ids"]
        with c.websocket_connect("wss://classguard.test/ws") as ws:
            db.execute("UPDATE cg_schools SET status='suspended' WHERE id=%s", (b,))
            ws.send_text("refresh")
            assert ws.receive()["code"] == 1008


def test_platform_metadata_only(secured):
    password = secrets.token_urlsafe(20)
    school, _ = make_school(secured, "A", "room1", password)
    secured.create_user("ops", password, "operator")
    secured.create_user("staff", password, "teacher", school)
    app = create_app(secured, Feed(), {"error": "private", "broker": True}, ORIGIN)
    with TestClient(app, base_url=ORIGIN, headers={"origin": ORIGIN}) as c:
        for name in ("room1", "staff", "ops"):
            c.post("/api/login", json={"username": name, "password": password})
            for section in ("devices", "system", "audit"):
                assert c.get("/api/platform/" + section).status_code == (200 if name == "ops" else 403)
        assert c.get("/api/campus").status_code == 403
        assert "private" not in c.get("/api/platform/system").text
        assert c.get("/api/platform/devices").json()["devices"][0]["school"] == "A"
        assert c.get("/api/platform/audit").json()["entries"] == []
        assert c.delete("/api/devices/room1/room").status_code == 200
        assert c.get("/api/platform/audit").json()["entries"][0]["action"] == "unlinked device room1"
        assert c.get("/api/notes").status_code == 403
