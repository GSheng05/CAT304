"""Run with PYTHONPATH=. after building dashboard. No production services."""
import os
import secrets
import tempfile
from contextlib import closing
from pathlib import Path

from playwright.sync_api import expect, sync_playwright
from browser_smoke import serving, check_width, capture
from classguard.secure import Store
from classguard.server import Feed
from tests.test_secure import temporary_postgres


def run(store, url, browser):
    password = secrets.token_urlsafe(20)
    store.create_user("operator", password, "operator")
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("dialog", lambda d: d.accept())
    page.set_default_timeout(6000)

    def click(name):
        page.get_by_role("button", name=name, exact=True).first.click()

    def fill(**data):
        for name, value in data.items():
            page.locator(f'[name="{name}"]').fill(value)

    def login(role):
        page.wait_for_selector('[name="username"]')
        fill(username=role, password=password)
        click("Sign in")
        expect(page.locator("h1")).to_have_text("Overview")

    def active(name):
        current = page.locator("nav button[aria-current=page]")
        expect(current).to_have_count(1)
        expect(current).to_have_text(name)
        expect(current).to_have_css("border-bottom-color", "rgb(21, 61, 50)")
        expect(page.locator("h1").first).to_have_text(name)

    def tabs(role):
        nav = page.locator("nav.tabs")
        names = nav.locator("button").all_text_contents()
        assert len(names) >= 6
        for w,h in [(1440,900),(768,1024),(360,740)]:
            page.set_viewport_size({"width":w,"height":h})
            for name in names:
                if w <= 800:
                    click("Open navigation")
                nav.get_by_role("button",name=name,exact=True).click()
                active(name)
                page.wait_for_timeout(120)
                check_width(page)
                assert not page.locator("main [role=alert]").count(), name
                capture(page,role+"-"+name.replace(" ","-"),w)
        page.set_viewport_size({"width":1440,"height":900})
        click("Overview")
        active("Overview")
        click(names[1])
        active(names[1])
        page.go_back()
        active("Overview")
        page.go_forward()
        active(names[1])
        page.reload()
        active(names[1])
        click("Profile")
        expect(page.locator("h1")).to_have_text("Profile")

    page.goto(url)
    page.wait_for_selector('[name="username"]')
    for name in ("How it works","For schools","Privacy","FAQ"):
        click(name)
        expect(page.locator("[aria-current=page]")).to_have_text(name)
    page.get_by_text("Register your school",exact=False).first.click()
    fill(school_name="Meranti Demo School",address="Synthetic campus",principal_name="Demo Principal",
         principal_email="principal@example.test",principal_username="principal",password=password)
    click("Submit application")
    page.wait_for_url("**/#/submitted")
    login("operator")
    tabs("operator")
    click("Schools")
    click("View school")
    page.reload()
    active("Schools")
    click("Activate")
    expect(page.get_by_text("Suspend",exact=True)).to_be_visible()
    click("Sign out")
    login("principal")
    click("Campus")
    page.get_by_label("Building name").fill("North Block")
    click("Add building")
    page.get_by_label("Room name").fill("Sapphire")
    click("Add classroom")
    click("View classroom")
    active("Campus")
    click("People")
    fill(email="teacher@example.test")
    click("Invite teacher")
    link = page.get_by_label("Share privately once").input_value()
    click("Sign out")
    page.wait_for_selector('[name="username"]')
    page.goto(link)
    fill(full_name="Demo Teacher",username="teacher",password=password)
    click("Accept invitation")
    page.wait_for_url("**/#/joined")
    login("principal")
    tabs("principal")
    click("People")
    page.locator("summary").first.click()
    page.get_by_role("checkbox").first.check()
    click("Save rooms")
    page.get_by_text("Assignments (1)").wait_for()
    click("Sign out")
    login("teacher")
    tabs("teacher")
    click("Requests")
    click("Request sensor")
    page.get_by_text("requested",exact=False).first.wait_for()
    click("Sign out")
    login("principal")
    click("Devices")
    click("Approve")
    page.get_by_text("approved",exact=False).first.wait_for()
    click("Sign out")
    login("operator")
    click("Deployments")
    fill(device_name="room1")
    click("Install")
    page.get_by_text("installed",exact=False).first.wait_for()
    click("Devices")
    click("Unlink")
    page.get_by_text("Unassigned",exact=False).first.wait_for()
    page.goto(url+"/#/incidents")
    page.get_by_text("Page unavailable").wait_for()
    assert not errors, errors
    print("PASS public, operator, principal, teacher, history, onboarding, assignment, install and unlink")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder, temporary_postgres() as dsn, sync_playwright() as pw:
        key = Path(folder) / "key"
        key.write_bytes(secrets.token_bytes(32))
        key.chmod(0o600)
        with closing(Store(dsn, key)) as store, serving(store, Feed()) as url:
            browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
            try:
                run(store, url, browser)
            finally:
                browser.close()
