"""The public front door, over real local sockets, with two made-up schools."""
import asyncio
import json
import secrets
import socket
import sys
import threading
import time
from pathlib import Path

import httpx
import pytest
import uvicorn
import websockets

from classguard.secure import create_app
from classguard.server import Feed
from tests.test_schools import make_school
from tests.test_secure import database, isolated, secured  # noqa: F401  (fixtures)

sys.path.append(str(Path(__file__).resolve().parents[1] / "laptop/scripts"))
import public_gateway  # noqa: E402

PUBLIC = "https://made-up-name.trycloudflare.com"
HOST = PUBLIC[8:]


def serve(app):
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(app(port), host="127.0.0.1", port=port, log_level="error", server_header=False))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        time.sleep(0.02)
    return server, thread, port


@pytest.fixture
def site(secured):  # noqa: F811
    password = secrets.token_urlsafe(20)
    a, note_a = make_school(secured, "School A", "room1", password)
    b, note_b = make_school(secured, "School B", "room2", password)
    secured.create_user("ops", password, "operator")
    feed = Feed()
    running = [serve(lambda port: create_app(secured, feed, {"mode": "made up"}, f"http://127.0.0.1:{port}"))]
    local = f"http://127.0.0.1:{running[0][2]}"

    def front(**options):
        running.append(serve(lambda port: public_gateway.make_app(PUBLIC, local, **options)))
        return f"http://127.0.0.1:{running[-1][2]}"

    def visitor(address, name=None, ip="203.0.113.1", **headers):
        client = httpx.Client(base_url=address, headers={"host": HOST, "origin": PUBLIC, "cf-connecting-ip": ip, **headers})
        if name:
            answer = client.post("/api/login", json={"username": name, "password": password})
            assert answer.status_code == 200
            assert "; Secure" in answer.headers["set-cookie"] and "HttpOnly" in answer.headers["set-cookie"]
            client.headers["cookie"] = answer.headers["set-cookie"].split(";")[0]
        return client
    yield dict(store=secured, feed=feed, front=front, visitor=visitor, local=local, notes=(note_a, note_b), schools=(a, b))
    for server, thread, _ in reversed(running):
        server.should_exit = True
        thread.join(timeout=5)


def test_roles_and_schools_stay_separate_through_the_front_door(site):
    front, (mine, other) = site["front"](), site["notes"]
    principal, operator = site["visitor"](front, "room1"), site["visitor"](front, "ops")
    assert principal.get("/api/me").json()["username"] == "room1"
    assert principal.get("/api/incidents").json()["total"] == 1
    assert principal.get(f"/api/notes/{mine}").status_code == 200
    assert principal.get(f"/api/notes/{other}").status_code == 404
    assert principal.get("/api/platform/alerts").status_code == 403
    assert operator.get("/api/incidents").status_code == 403
    assert len(operator.get("/api/platform/alerts").json()["schools"]) == 2
    assert principal.put(f"/api/notes/{mine}/respond").status_code == 200
    assert site["visitor"](front).get("/api/incidents").status_code == 401
    policy = principal.get("/api/me").headers["content-security-policy"]
    assert f"wss://{HOST}" in policy and "127.0.0.1" not in policy


def test_sign_ins_never_mix(site):
    front = site["front"]()
    for _ in range(2):
        one, two = site["visitor"](front, "room1"), site["visitor"](front, "ops")
        assert site["visitor"](front).get("/api/me").status_code == 401  # a stranger, straight after sign-ins
        for client, name in ((one, "room1"), (two, "ops"), (one, "room1")):
            assert client.get("/api/me").json()["username"] == name
    assert one.post("/api/logout").status_code == 204
    assert (one.get("/api/me").status_code, two.get("/api/me").status_code) == (401, 200)


def test_recordings_are_blocked_unless_turned_on(site):
    closed, note = site["front"](), site["notes"][0]
    client = site["visitor"](closed, "room1")
    for path in (f"/api/notes/{note}/audio", f"/api/notes/{note}/audio/", f"/api/notes/{note}/%61udio", f"/api/notes/{note}/audio?x=1"):
        assert client.get(path).status_code == 403
    assert not site["store"].db.execute("SELECT 1 FROM cg_audit WHERE action='played'").fetchone()
    answer = site["visitor"](site["front"](recordings=True), "room1").get(f"/api/notes/{note}/audio")
    assert (answer.status_code, answer.content) == (200, b"made up")


def test_other_addresses_and_websites_are_refused(site):
    front = site["front"]()
    client = site["visitor"](front, "room1")
    assert client.get("/api/me", headers={"host": "127.0.0.1"}).status_code == 403
    assert client.get("/api/me", headers={"origin": "https://bad.example"}).status_code == 403
    note = site["notes"][0]
    assert client.put(f"/api/notes/{note}/review/real", headers={"origin": "https://bad.example"}).status_code == 403
    assert client.get("/api/me", headers={"sec-fetch-site": "cross-site"}).status_code == 403
    del client.headers["origin"]
    assert client.put(f"/api/notes/{note}/review/real").status_code == 403
    assert client.post("/api/login", content=b"x" * 70000).status_code == 413
    # The server itself still refuses the public address.
    assert httpx.get(site["local"] + "/api/me", headers={"host": HOST}).status_code == 403
    for wrong in ("http://a.example", "https://a.example/path", "nothing"):
        with pytest.raises(ValueError):
            public_gateway.make_app(wrong, site["local"])
    with pytest.raises(ValueError):
        public_gateway.make_app(PUBLIC, "http://10.0.0.5:48800")


def test_each_visitor_has_a_limit(site):
    front = site["front"]()
    wrong = {"username": "nobody", "password": "wrong"}
    guesser = site["visitor"](front, ip="203.0.113.9")
    codes = [guesser.post("/api/login", json=dict(wrong, username=f"nobody{i}")).status_code for i in range(21)]
    assert codes == [401] * 20 + [429]
    site["visitor"](front, "room1", ip="203.0.113.10")  # someone else can still sign in


def test_tailscale_visitors_cannot_fake_their_address(site):
    app = serve(lambda port: public_gateway.make_app("https://classguard.made-up.ts.net", site["local"]))
    codes = [httpx.post(f"http://127.0.0.1:{app[2]}/api/login", json={"username": f"nobody{i}", "password": "wrong"}, headers={
        "host": "classguard.made-up.ts.net", "origin": "https://classguard.made-up.ts.net",
        "cf-connecting-ip": f"198.51.100.{i}", "x-forwarded-for": f"198.51.100.{i}, 203.0.113.9"}).status_code for i in range(21)]
    app[0].should_exit = True
    assert codes == [401] * 20 + [429]


def test_registration_and_invites_work(site):
    front = site["front"]()
    password = "made-up-password-1"
    form = dict(school_name="School C", principal_username="principal_c", principal_name="Made Up",
                principal_email="c@example.com", password=password)
    school = site["visitor"](front).post("/api/schools", json=form).json()["school"]["id"]
    assert site["visitor"](front, "ops").put(f"/api/schools/{school}/status", json={"status": "active"}).status_code == 200
    token = site["visitor"](front, "room1").post("/api/invites", json={"email": "t@example.com"}).json()["invite_token"]
    joined = site["visitor"](front).post("/api/invites/accept", json=dict(token=token, username="teacher_n", full_name="Made Up", password=password))
    assert joined.status_code == 201


def test_live_updates(site):
    front = site["front"]()
    cookie = site["visitor"](front, "room1").headers["cookie"]

    async def watch(cookie, origin=PUBLIC, host=HOST):
        port = int(front.rsplit(":", 1)[1])
        async with websockets.connect(f"ws://{host}/ws", host="127.0.0.1", port=port, origin=origin, proxy=None,
                                      additional_headers={"Cookie": cookie}) as ws:
            site["feed"].publish({"type": "refresh"})
            return json.loads(await asyncio.wait_for(ws.recv(), 5))
    assert asyncio.run(watch(cookie)) == {"type": "refresh"}
    for args in (("cg=wrong",), (cookie, "https://bad.example"), (cookie, PUBLIC, "bad.example")):
        with pytest.raises(websockets.WebSocketException):
            asyncio.run(watch(*args))
    deadline = time.monotonic() + 5
    while site["feed"].clients and time.monotonic() < deadline:
        time.sleep(0.05)
    assert not site["feed"].clients


def test_server_stopped(site):
    app = serve(lambda port: public_gateway.make_app(PUBLIC, "http://127.0.0.1:9"))
    assert site["visitor"](f"http://127.0.0.1:{app[2]}").get("/api/me").status_code == 502
    app[0].should_exit = True
