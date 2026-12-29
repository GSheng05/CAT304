"""Exercise the integrated team router on disposable local PostgreSQL.

See docs/product/PROGRESS.md. No deployment, real user data or external messaging.
Only observed response field names are exported. Proposed contract changes remain unapproved.
"""
import json
import os
import re
import secrets
import tempfile
from contextlib import closing
from pathlib import Path

from fastapi.testclient import TestClient

from classguard.secure import Store, create_app
from classguard.server import Feed
from tests.test_secure import ORIGIN, temporary_postgres


def journey(store, app):
    observed = {}
    checks = []

    def call(method, path, expected=200, **body):
        response = client.request(method, "/api/" + path, json=body or None)
        # Never print request or response values, including invitation credentials.
        if response.status_code != expected:
            raise RuntimeError(f"{method} {path.split('/')[0]}: expected {expected}, got {response.status_code}")
        result = response.json() if expected != 204 else {}
        if expected < 300 and path not in ("login", "logout"):
            route = response.request.url.path.split("/")
            if len(route) > 3 and route[3] not in ("password", "accept"):
                route[3] = {"staff": "{username}", "devices": "{name}"}.get(route[2], "{id}")
            key = method + " " + "/".join(route)
            observed[key] = dict(status=expected, fields=sorted(result))
            for name, values in result.items():
                if isinstance(values, list) and values and isinstance(values[0], dict):
                    observed[key]["item_fields"] = sorted(values[0])
        return result

    password = secrets.token_urlsafe(24)
    store.create_user("fixture_operator", password, "operator")
    # Privileged bootstrap ends here. Exercise all HTTP calls with deployment grants.
    with store._tx() as db:
        db.execute("CREATE ROLE cg_service NOLOGIN")
        db.execute((Path(__file__).resolve().parents[1] / "deploy/grants.sql").read_text())
        db.execute("SET ROLE cg_service")
        assert db.execute("SELECT current_user AS name").fetchone()["name"] == "cg_service"
    checks.append("HTTP journey with cg_service grants")

    def login(role):
        return call("POST", "login", username="fixture_" + role, password=password)

    with TestClient(app, base_url=ORIGIN, headers={"origin": ORIGIN}) as client:
        registration = call("POST", "schools", 201, school_name="Fixture School", kind="school",
                            address="Test campus", principal_username="fixture_principal",
                            principal_name="Fixture Principal", principal_email="principal@example.test",
                            password=password)
        school = registration["school"]["id"]
        assert registration["principal"]["status"] == "pending"
        login("operator")
        assert school in [s["id"] for s in call("GET", "schools?status=pending")["schools"]]
        assert call("GET", f"schools/{school}")["status"] == "pending"
        call("PUT", f"schools/{school}/status", status="active")
        assert login("principal")["status"] == "active"
        checks.append("approval activates principal")
        building = call("POST", "buildings", 201, name="Test Building")["id"]
        call("PUT", f"buildings/{building}", name="North Block")
        assert call("GET", "buildings")["buildings"][0]["id"] == building
        room = call("POST", "rooms", 201, building_id=building, name="First", floor="1")["id"]
        call("PUT", f"rooms/{room}", building_id=building, name="Second", floor="1")
        assert call("GET", "rooms")["rooms"][0]["id"] == room
        disposable = call("POST", "invites", 201, email="withdrawn@example.test")
        call("DELETE", "invites/" + str(disposable["id"]))
        invite = call("POST", "invites", 201, email="teacher@example.test", expires_in_hours=24)
        assert len(call("GET", "invites")["invites"]) == 1
        call("POST", "logout", 204)
        accepted = call("POST", "invites/accept", 201, token=invite["invite_token"],
                        username="fixture_teacher", full_name="Fixture Teacher", password=password,
                        building_name="North Block", room_name="Second", floor="1")
        assert accepted["room_id"] is None
        login("teacher")
        assert not call("GET", "rooms")["rooms"]
        call("POST", "sensor-requests", 403, room_id=room)
        checks.append("names alone confer no assignment")
        assert call("GET", "profile")["school_id"] == school
        call("PUT", "profile", full_name="Updated Teacher", email="updated@example.test")
        login("principal")
        assert call("GET", "staff")["staff"]
        call("PUT", "staff/fixture_teacher/status", status="disabled")
        call("PUT", "staff/fixture_teacher/status", status="active")
        call("PUT", "staff/fixture_teacher/rooms", room_ids=[room])
        login("teacher")
        assert [r["id"] for r in call("GET", "rooms")["rooms"]] == [room]
        request = call("POST", "sensor-requests", 201, room_id=room)
        assert request["status"] == "requested"
        call("POST", "sensor-requests", 409, room_id=room)
        checks.append("duplicate open request rejected")
        path = f"sensor-requests/{request['id']}"
        login("principal")
        call("PUT", path, status="approved")
        login("operator")
        result = call("PUT", path, status="installed", device_name="fixture_sensor")
        listed = next(x for x in call("GET", "sensor-requests")["requests"] if x["id"] == request["id"])
        assert result["status"] == listed["status"] == "installed"
        assert listed["installed_at"] and listed["decided_at"]
        with store._tx() as db:
            row = db.execute("SELECT room_id,last_seen FROM cg_devices WHERE name='fixture_sensor'").fetchone()
            assert row["room_id"] == room and row["last_seen"] is None
        checks.append("installed binding without heartbeat")
        assert call("DELETE", "devices/fixture_sensor/room")["room_id"] is None
        call("DELETE", "devices/fixture_sensor/room", 409)
        checks.append("operator unlink and repeat conflict")
        login("teacher")
        call("PUT", "profile/password", current_password=password, new_password=secrets.token_urlsafe(24))
    contract = Path(__file__).resolve().parents[1] / "docs/product/API_CONTRACT.md"
    draft = set(re.findall(r"^\| ((?:GET|POST|PUT|DELETE) /api/[^ ]+) \|", contract.read_text().split("### Draft v1 compatibility inventory")[1].split("### P0")[0], re.M))
    if len(draft) != 21 or not draft.issubset(observed):
        raise RuntimeError("Review draft operation coverage")
    return {"scope": "Synthetic integrated API compatibility", "checks": checks,
            "draft_operations_exercised": len(draft),
            "additional_operations": sorted(set(observed) - draft),
            "operations": observed, "decision_projection_differs": result["decided_by"] != listed["decided_by"]}


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions must be enabled")
    with temporary_postgres() as dsn, tempfile.TemporaryDirectory() as temp:
        key = Path(temp) / "key"
        key.write_bytes(os.urandom(32))
        key.chmod(0o600)
        dist = Path(temp) / "dist"
        dist.mkdir()
        with closing(Store(dsn, key)) as store:
            print(json.dumps(journey(store, create_app(store, Feed(), {}, ORIGIN, dist=dist)), indent=2))
