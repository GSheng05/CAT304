"""Run separately after the dashboard build. Uses temporary credentials and silence."""

import os
import secrets
import socket
import tempfile
import threading
import time
from contextlib import closing, contextmanager
from pathlib import Path

import uvicorn
from playwright.sync_api import expect, sync_playwright

from classguard.engine import to_wav
from classguard.secure import Store, create_app
from classguard.server import Feed
from classguard.server import create_app as laptop_app
from classguard.store import Store as LaptopStore
from tests.test_secure import temporary_postgres


@contextmanager
def serving(store, feed, legacy=False):
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        url = f"http://127.0.0.1:{listener.getsockname()[1]}"
        status = {"listening": True, "broker": True, "verifier": "simulated"}
        app = laptop_app(store, feed, status) if legacy else create_app(store, feed, status, url)
        server = uvicorn.Server(uvicorn.Config(app, log_level="warning"))
        thread = threading.Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True)
        thread.start()
        try:
            for _ in range(100):
                if server.started:
                    break
                time.sleep(0.05)
            assert server.started
            yield url
        finally:
            server.should_exit = True
            thread.join(5)


def check_width(page):
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")


def sign_in(page, url, role, password):
    page.set_default_timeout(5000)
    page.goto(url.rstrip("/")+"/#/login")
    page.get_by_label("Username").fill(role)
    page.get_by_label("Password").fill(password)
    page.get_by_role("button", name="Sign in").click()
    expect(page.locator(".status-line")).to_have_text("Unknown — Insufficient Status Information")
    expect(page.get_by_text("Nothing to note", exact=False)).to_be_visible()
    check_width(page)


def capture(page, name, width):
    if destination := os.environ.get("CG_SCREENSHOTS"):
        page.screenshot(path=Path(destination) / f"{name}-{width}.png", full_page=True)


def restricted_sessions(browser, url):
    # Synthetic future account responses must never initialise a legacy feed.
    page = browser.new_page()
    requests = []
    page.on("request", lambda req: requests.append(req.url) if "/api/" in req.url else None)
    page.on("websocket", lambda ws: requests.append(ws.url))
    for role, status, school, expected in [
        ("teacher", "pending", "pending", "School approval pending"),
        ("teacher", "active", "suspended", "School access suspended"),
        ("principal", "active", "rejected", "School application rejected"),
        ("teacher", "disabled", "active", "Account inactive"),
        ("operator", "active", None, "Operator workspace required"),
        ("principal", "active", "active", "School workspace required"),
        ("teacher", "active", "active", "School workspace required"),
        ("other", "active", None, "Unsupported account"),
    ]:
        actor = dict(username="fixture", role=role, status=status, school_status=school)
        page.route("**/api/me", lambda route: route.fulfill(json=actor))
        page.goto(url)
        expect(page.get_by_role("heading", name=expected)).to_be_visible()
        if school == "pending":
            for width, height in [(1440, 900), (768, 1024), (360, 740)]:
                page.set_viewport_size({"width": width, "height": height})
                check_width(page)
                capture(page, "restricted", width)
        page.unroute("**/api/me")
    page.route("**/api/me", lambda route: route.fulfill(status=404))
    page.goto(url)
    expect(page.get_by_text("Could not check your session.")).to_be_visible()
    assert requests and all(path.endswith("/api/me") for path in requests)
    page.close()


def run(store, browser):
    feed = Feed()
    password = secrets.token_hex(20)
    db = store.db
    school = db.execute("INSERT INTO cg_schools(name,status) VALUES ('Fixture','active') RETURNING id").fetchone()["id"]
    building = db.execute("INSERT INTO cg_buildings(school_id,name) VALUES (%s,'A') RETURNING id", (school,)).fetchone()["id"]
    room = db.execute("INSERT INTO cg_rooms(building_id,name) VALUES (%s,'B') RETURNING id", (building,)).fetchone()["id"]
    db.execute("INSERT INTO cg_devices(name,room_id) VALUES ('room1',%s)", (room,))
    for role in ("teacher", "principal"):
        store.create_user(role, password, role, school)
    db.execute("INSERT INTO cg_teacher_rooms(username,room_id) VALUES ('teacher',%s)", (room,))
    with serving(store, feed) as url:
        restricted_sessions(browser, url)
        teacher = browser.new_page(viewport={"width": 360, "height": 740})
        principal = browser.new_page(viewport={"width": 1366, "height": 768})
        sign_in(teacher, url, "teacher", password)
        sign_in(principal, url, "principal", password)
        note = {
            "level": "high",
            "category": "Test alert",
            "reason": "Simulation",
            "summary": "Test",
        }
        audio = to_wav(bytes(32000))
        store.add("incident-1", note, time.time() - 2 * 86400, "room1", audio)
        feed.publish({"type": "refresh"})
        for page in (teacher, principal):
            page.get_by_text("Open note").click()
            expect(page.locator("audio")).to_have_count(1)
            check_width(page)
        expect(teacher.get_by_text("Delete")).to_have_count(0)
        expect(teacher.get_by_text("Settings")).to_have_count(0)
        teacher.locator("audio").evaluate("audio => audio.play()")
        teacher.get_by_role("button", name="Harmless", exact=True).click()
        expect(principal.get_by_text("Last reviewed by teacher", exact=False)).to_be_visible()
        expect(principal.locator(".detail-body")).to_contain_text("Harmless")
        principal.get_by_role("button", name="Audit Log").click()
        expect(principal.locator("tbody")).to_contain_text("played")
        expect(principal.locator("tbody")).to_contain_text("reviewed as harmless")
        principal.get_by_role("button", name="Settings").click()
        principal.locator("[name=retention_days]").fill("1")
        principal.locator("[name=min_level]").select_option("high")
        principal.on("dialog", lambda dialog: dialog.accept())
        principal.get_by_text("Save settings").click()
        expect(principal.get_by_text("Settings saved.")).to_be_visible()
        expect(teacher.locator("audio")).to_have_count(0)
        assert store.settings(school) == {"retention_days": 1, "min_level": "high"}
        store.add("incident-2", note, time.time(), "room1", audio)
        feed.publish({"type": "refresh"})
        principal.get_by_text("Open note").click()
        teacher.get_by_text("Open note").click()
        expect(teacher.locator("audio")).to_have_count(1)
        principal.get_by_role("button", name="Delete").click()
        expect(teacher.locator("audio")).to_have_count(0)
        for page in (principal, teacher):
            page.get_by_text("Sign out").click()
            expect(page.get_by_label("Username")).to_be_visible()
            page.close()


def check_laptop(browser, folder):
    feed = Feed()
    with closing(LaptopStore(folder)) as store, serving(store, feed, legacy=True) as url:
        page = browser.new_page()
        page.set_default_timeout(5000)
        page.goto(url)
        expect(page.get_by_text("Laptop simulation")).to_be_visible()
        expect(page.locator(".connection")).to_have_text("Listening")
        note = {"level": "review", "category": "Test", "reason": "Simulation", "summary": "Test"}
        saved = store.add(note, time.time(), "demo", to_wav(bytes(32000)), {})
        feed.publish({"type": "note", "note": saved})
        page.get_by_text("Open note").click()
        expect(page.get_by_text("Delete")).to_be_visible()
        expect(page.get_by_text("Sign out")).to_have_count(0)
        page.locator("audio").evaluate("audio => audio.play()")
        page.get_by_role("button", name="Harmless").click()
        expect(page.get_by_text("Review saved.")).to_be_visible()
        assert store.get(saved["id"])["outcome"] == "harmless"
        for width, height in [(1440, 900), (768, 1024), (360, 740)]:
            page.set_viewport_size({"width": width, "height": height})
            check_width(page)
            capture(page, "laptop", width)
        page.once("dialog", lambda dialog: dialog.accept())
        page.get_by_role("button", name="Delete").click()
        expect(page.get_by_text("No retained notes.")).to_be_visible()
        assert not store.recent()
        page.close()


def main():
    with (
        tempfile.TemporaryDirectory() as folder,
        temporary_postgres() as dsn,
        sync_playwright() as pw,
    ):
        key = Path(folder) / "key"
        key.write_bytes(secrets.token_bytes(32))
        key.chmod(0o600)
        with closing(Store(dsn, key)) as store:
            browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
            try:
                run(store, browser)
                check_laptop(browser, Path(folder) / "laptop")
            finally:
                browser.close()
    print("Dashboard browser smoke passed")


if __name__ == "__main__":
    main()
