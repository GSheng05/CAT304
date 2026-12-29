"""Run after building the dashboard. Uses simulated status and synthetic evidence."""

from unittest.mock import Mock
from uuid import uuid4

import os
import secrets
import tempfile
import time
from contextlib import closing
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

from browser_smoke import check_width, serving
from classguard.secure import Store
from classguard.server import Feed
from tests.test_secure import temporary_postgres
from classguard.detection import acoustic_note
from classguard.verification_server import Processor


def check(store, browser):
    feed = Feed()
    password = secrets.token_hex(20)
    store.create_user("teacher", password, "teacher")
    with serving(store, feed) as url:
        page = browser.new_page()
        page.set_default_timeout(6000)
        page.goto(url.rstrip("/")+"/#/login")
        page.get_by_label("Username").fill("teacher")
        page.get_by_label("Password").fill(password)

        def button(name):
            return page.get_by_role("button", name=name, exact=True)

        button("Sign in").click()
        button("System Health").click()
        expect(page.get_by_text("simulated", exact=True)).to_be_visible()
        frames = page.get_by_text("Receiving frames", exact=True)
        proc = Processor(store, feed, acoustic_note, "acoustic")
        link = Mock()
        link.ready.is_set.return_value = True
        proc.status["database"] = "connected"
        proc.receive(dict(kind="heartbeat", profile="balanced", mode="live", capture_ok=True), b"")
        for live in (True, False):
            if not live:
                proc.last_seen -= 11
            proc.health(link)
            assert proc.status["listening"] is live
            feed.publish({"type": "status", "status": proc.status.copy()})
            expect(page.get_by_text(proc.status["mode"], exact=True).first).to_be_visible()
            expect(frames).to_have_count(int(live))
        check_width(page)

        at = time.time()
        h = dict(context_blocks=21, event=uuid4().hex, at=at, kind="candidate",
                 sounds={"Breaking": 0.65}, db=-30, speech=0.3, screen_ms=1)
        proc.handle(link, h, bytes(320000), at)
        proc.handle(link, dict(h, kind="evidence"), bytes(336000), at)
        button("Open note").click()
        audio = page.locator("audio")
        expect(audio).to_be_visible()
        audio.evaluate("a => a.play()")
        expect(button("Delete")).to_have_count(0)
        button("Harmless").click()
        expect(page.get_by_text("Saved.", exact=True)).to_be_visible()
        page.set_viewport_size(dict(width=360, height=740))
        check_width(page)
        # Hold one monitor request past its deadline. A later read must recover.
        page.evaluate("""() => {
          const original = window.fetch;
          window.fetch = (url, options) => {
            if (!url.startsWith('/api/monitor')) return original(url, options);
            return new Promise((resolve, reject) => {
              options.signal.addEventListener('abort', () => reject(options.signal.reason));
              window.restoreMonitor = () => {
                window.fetch = original;
                resolve(original(url, options));
              };
            });
          };
        }""")
        page.evaluate("window.dispatchEvent(new Event('refresh-notes'))")
        warning = page.get_by_text("Dashboard data is stale.", exact=False)
        expect(warning).to_be_visible(timeout=14000)
        page.evaluate("window.restoreMonitor()")
        page.evaluate("window.dispatchEvent(new Event('refresh-notes'))")
        expect(warning).to_have_count(0)
        page.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder, temporary_postgres() as dsn, sync_playwright() as pw:
        key = Path(folder) / "key"
        key.write_bytes(secrets.token_bytes(32))
        key.chmod(0o600)
        with closing(Store(dsn, key)) as store:
            browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
            try:
                check(store, browser)
            finally:
                browser.close()
    print("Live health and incident review passed")
