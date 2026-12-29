"""Run with PYTHONPATH=. after building dashboard. No production services."""
import os
import secrets
import time
from classguard.engine import to_wav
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
    context = browser.new_context(viewport={"width": 1440, "height": 900})
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("dialog", lambda d: d.accept())
    page.set_default_timeout(6000)

    sizes = [(1852,960),(1366,768),(768,1024),(360,740)]
    def inspect_page(name):
        for w,h in sizes:
            page.set_viewport_size({"width":w,"height":h})
            page.evaluate("document.fonts.ready")
            check_width(page)
            capture(page,name,w)
        page.set_viewport_size({"width":1440,"height":900})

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
        for w,h in sizes:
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
        page.get_by_label("Full name").wait_for()
        inspect_page(role+"-profile")

    page.goto(url)
    page.locator(".hero img").wait_for()
    inspect_page("public")
    page.get_by_role("link", name="Sign in",exact=True).click()
    page.get_by_label("Username").wait_for()
    inspect_page("login")
    for name in ("How it works","For schools","Privacy","FAQ"):
        click(name)
        expect(page.locator("[aria-current=page]")).to_have_text(name)
        inspect_page(name.replace(" ","-"))
    page.get_by_role("link",name="Register your school").first.click()
    page.locator('[name="school_name"]').wait_for()
    inspect_page("register")
    fill(school_name="Meranti Demo School",address="Synthetic campus",principal_name="Demo Principal",
         principal_email="principal@example.test",principal_username="principal",password=password)
    click("Submit application")
    page.wait_for_url("**/#/submitted")
    login("operator")
    tabs("operator")
    fill(full_name="Demo Operator",email="operator@example.test")
    click("Update profile")
    page.get_by_text("Changes saved.").wait_for()
    page.reload()
    expect(page.get_by_label("Full name")).to_have_value("Demo Operator")
    click("Overview")
    page.locator(".metric").nth(1).click()
    active("Schools")
    expect(page.get_by_label("School status")).to_have_value("active")
    page.get_by_label("School status").select_option("all")
    click("Schools")
    click("View school")
    page.reload()
    active("Schools")
    inspect_page("school-detail")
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
    inspect_page("classroom-detail")
    click("People")
    fill(email="teacher@example.test")
    click("Invite teacher")
    link = page.get_by_label("Share privately once").input_value()
    click("Sign out")
    page.wait_for_selector('[name="username"]')
    page.goto(link)
    page.locator('[name="full_name"]').wait_for()
    inspect_page("invite")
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
    page.get_by_role("button",name="Unlink").wait_for()
    inspect_page("inventory-assigned")
    click("Sign out")
    # Synthetic fixture in the disposable database, never a model result.
    for i,category in enumerate(["Call for help","Possible distress","Possible hazard"]):
        store.add(f"demo-{i}",dict(level="review" if i else "high",category=category,
            summary="Synthetic review example",reason="Browser test",source="Synthetic fixture"),
            time.time()-300*i,"room1",to_wav(bytes(32000)))
    for role in ("teacher","principal"):
        login(role)
        page.locator(".recent-list button").first.wait_for()
        inspect_page(role+"-populated")
        if role == "teacher":
            click("Review incident")
        else:
            page.locator(".recent-list button").first.click()
        page.locator("audio").wait_for()
        inspect_page(role+"-evidence")
        click("Sign out")
    login("operator")
    click("Devices")
    click("Unlink")
    page.get_by_text("Unassigned",exact=False).first.wait_for()
    page.goto(url+"/#/incidents")
    page.get_by_text("Page unavailable").wait_for()
    other = page.context.new_page()
    other.goto(url + "/#/devices")
    expect(other.locator("h1")).to_have_text("Devices")
    click("Sign out")
    expect(other.get_by_label("Username")).to_be_visible()
    other.goto(url + "/#/login")
    expect(other.get_by_label("Username")).to_be_visible()
    login("operator")
    expect(other.locator("h1")).to_have_text("Overview")
    other.close()
    context.close()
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
