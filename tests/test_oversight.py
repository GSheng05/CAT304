"""The operator oversees every school without recordings, words or staff names."""
import json
import secrets
import time

from fastapi.testclient import TestClient

from classguard.secure import create_app
from classguard.server import Feed
from tests.test_schools import make_school
from tests.test_secure import ORIGIN, database, isolated, secured  # noqa: F401  (fixtures)

PRIVATE = {"level": "high", "category": "Call for help", "summary": "private-summary", "quote": "private-quote",
           "transcript": "private-words", "reason": "private-reason", "sounds": {"Shout": 0.5}}


def setup(store):
    password = secrets.token_urlsafe(20)
    a, first = make_school(store, "School A", "room1", password)
    b, _ = make_school(store, "School B", "room2", password)
    note = store.add("private-event", PRIVATE, time.time() - 60, "room1", b"made up")["id"]
    store.create_user("ops", password, "operator")
    store.create_user("teacher_a", password, "teacher", a)
    store.db.execute("UPDATE cg_users SET full_name='Private Name' WHERE username='room1'")
    app = create_app(store, Feed(), {}, ORIGIN)

    def sign_in(name):
        client = TestClient(app, base_url=ORIGIN, headers={"origin": ORIGIN})
        assert client.post("/api/login", json={"username": name, "password": password}).status_code == 200
        return client
    return a, b, first, note, sign_in


def test_only_the_operator_has_oversight(secured):  # noqa: F811
    a, b, _, _, sign_in = setup(secured)
    for name in ("room1", "teacher_a"):
        client = sign_in(name)
        for path in ("alerts", f"alerts/{a}", f"alerts/{b}"):
            assert client.get("/api/platform/" + path).status_code == 403
    client = sign_in("ops")
    secured.db.execute("UPDATE cg_users SET status='pending' WHERE username='ops'")
    assert client.get("/api/platform/alerts").status_code == 403
    client.cookies.clear()
    assert client.get("/api/platform/alerts").status_code == 401


def test_counts_and_response_times(secured):  # noqa: F811
    a, b, first, note, sign_in = setup(secured)
    client = sign_in("ops")
    secured.db.execute("UPDATE cg_notes SET responder='room1',responded_at=happened_at+30 WHERE id=%s", (note,))
    secured.review(first, "harmless", "room1", school=a)
    schools = {s["id"]: s for s in client.get("/api/platform/alerts").json()["schools"]}
    one = schools[a]
    assert (one["total"], one["high"], one["unreviewed"], one["responded"]) == (2, 2, 1, 1)
    assert round(one["response_seconds"]) == 30
    assert (schools[b]["total"], schools[b]["response_seconds"]) == (1, None)
    # Old and expired alerts are not counted, and a school without alerts is still listed.
    secured.db.execute("UPDATE cg_notes SET happened_at=happened_at-10*86400 WHERE id=%s", (first,))
    secured.db.execute("UPDATE cg_notes SET expires_at=now()-interval '1 second' WHERE school_id=%s", (b,))
    schools = {s["id"]: s for s in client.get("/api/platform/alerts?days=7").json()["schools"]}
    assert (schools[a]["total"], schools[b]["total"], schools[b]["high"]) == (1, 0, 0)
    assert client.get(f"/api/platform/alerts/{b}").json()["alerts"] == []
    # Applications that were never approved are not part of oversight.
    secured.db.execute("UPDATE cg_schools SET status='pending' WHERE id=%s", (b,))
    assert [s["id"] for s in client.get("/api/platform/alerts").json()["schools"]] == [a]
    assert client.get(f"/api/platform/alerts/{b}").status_code == 404
    for query in ("days=0", "days=366", "limit=101", "offset=-1"):
        assert client.get(f"/api/platform/alerts/{a}?{query}").status_code == 422


def test_alert_list_has_no_recording_words_or_names(secured):  # noqa: F811
    a, b, first, note, sign_in = setup(secured)
    client = sign_in("ops")
    secured.respond(note, "room1", school=a)
    data = client.get(f"/api/platform/alerts/{a}").json()
    assert data["total"] == 2 and [x["id"] for x in data["alerts"]] == [first, note]
    assert set(data["alerts"][1]) == {"id", "category", "level", "happened_at", "outcome", "response_seconds",
                                      "building", "room"}
    assert (data["alerts"][1]["category"], data["alerts"][1]["building"]) == ("Call for help", "Block A")
    both = json.dumps([data, client.get("/api/platform/alerts").json()])
    assert "private" not in both.lower() and "room1" not in both
    assert [x["id"] for x in client.get(f"/api/platform/alerts/{a}?limit=1&offset=1").json()["alerts"]] == [note]
    # Everything else about an alert stays closed, and nothing can be changed.
    path = f"/api/notes/{note}"
    for call in (client.get(path), client.get(path + "/audio"), client.get(path + "/history"), client.delete(path),
                 client.put(path + "/review/real"), client.put(path + "/respond"), client.get("/api/incidents")):
        assert call.status_code == 403


def test_viewing_a_school_is_audited_once_and_shown_to_its_principal(secured):  # noqa: F811
    a, b, _, _, sign_in = setup(secured)
    client = sign_in("ops")
    client.get("/api/platform/alerts")
    for _ in range(3):
        client.get(f"/api/platform/alerts/{a}")
    action = f"viewed alerts of school {a}"

    def seen_by(name):
        return [e["username"] for e in sign_in(name).get("/api/audit").json()["entries"] if e["action"] == action]
    assert seen_by("room1") == ["ops"] and seen_by("room2") == []
    assert [e["action"] for e in client.get("/api/platform/audit").json()["entries"]] == [action]
