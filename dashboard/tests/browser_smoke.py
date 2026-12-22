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
    page.goto(url)
    page.get_by_label("Username").fill(role)
    page.get_by_label("Password").fill(password)
    page.get_by_role("button", name="Sign in").click()
    expect(page.locator(".connection")).to_have_text("Listening")
    expect(page.locator(".empty h3").first).to_have_text("Nothing to note")
    check_width(page)


def run(store, browser):
    feed = Feed()
    password = secrets.token_hex(20)
    for role in ("teacher", "admin"):
        store.create_user(role, password, role)
    with serving(store, feed) as url:
        teacher = browser.new_page(viewport={"width": 360, "height": 740})
        admin = browser.new_page(viewport={"width": 1366, "height": 768})
        sign_in(teacher, url, "teacher", password)
        sign_in(admin, url, "admin", password)
        note = {
            "level": "high",
            "category": "Test alert",
            "reason": "Simulation",
            "summary": "Test",
        }
        audio = to_wav(bytes(32000))
        store.add("incident-1", note, time.time() - 2 * 86400, "demo", audio)
        feed.publish({"type": "refresh"})
        for page in (teacher, admin):
            page.get_by_text("Open note").click()
            expect(page.locator("audio")).to_have_count(1)
            check_width(page)
        expect(teacher.get_by_text("Delete")).to_have_count(0)
        expect(teacher.get_by_text("Settings")).to_have_count(0)
        teacher.locator("audio").evaluate("audio => audio.play()")
        teacher.get_by_text("Harmless", exact=True).click()
        expect(admin.locator(".entry")).to_contain_text("Reviewed: Harmless")
        admin.get_by_text("Audit log").click()
        expect(admin.locator("tbody")).to_contain_text("played")
        expect(admin.locator("tbody")).to_contain_text("reviewed as harmless")
        admin.get_by_text("Settings").click()
        admin.locator("[name=retention_days]").fill("1")
        admin.locator("[name=min_level]").select_option("high")
        admin.on("dialog", lambda dialog: dialog.accept())
        admin.get_by_text("Save settings").click()
        expect(admin.get_by_text("Settings saved.")).to_be_visible()
        expect(teacher.locator("audio")).to_have_count(0)
        assert store.settings() == {"retention_days": 1, "min_level": "high"}
        store.add("incident-2", note, time.time(), "demo", audio)
        feed.publish({"type": "refresh"})
        admin.get_by_text("Open note").click()
        expect(teacher.locator(".entry")).to_have_count(1)
        admin.get_by_text("Delete").click()
        expect(teacher.locator(".entry")).to_have_count(0)
        for page in (admin, teacher):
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
