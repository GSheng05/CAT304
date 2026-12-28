"""Run with Playwright and CHROMIUM_PATH. Optionally pass a capture directory and standalone HTML."""
import os
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

source = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(__file__).with_name("index.html")
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
    print(browser.version)
    page = browser.new_page()
    page.set_default_timeout(2500)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("request", lambda r: errors.append(r.url) if r.url.startswith("http") else None)
    page.goto(source.resolve().as_uri())
    def click(action):
        page.locator(f'[data-do="{action}"]:visible').last.click()
    def screen(name):
        page.select_option("#scene", name)
        assert page.locator("main h1").count(), errors
    for w,h in [(1440,900),(1366,768),(768,1024),(360,740),(390,844)]:
        page.set_viewport_size(dict(width=w,height=h))
        for name in "public operator principal teacher campus incident".split():
            screen(name)
            page.evaluate("document.fonts.ready")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (w,name)
            if len(sys.argv)>1:
                page.screenshot(path=f"{sys.argv[1]}/{w}-{name}.png",full_page=True)
            for state in ["Loading","Empty","Offline","Restricted"]:
                page.select_option("#scenario",state)
                click("retry")
            if name in ["operator","principal","teacher"]:
                if w < 761:
                    click("menu")
                    assert page.locator("dialog .line").count()==(4 if name=="teacher" else 6)
                    page.keyboard.press("Escape")
                else:
                    assert page.locator(".navbar button").count()==(4 if name=="teacher" else 6)
        print(w,"passed",flush=True)
    click("play")
    page.wait_for_function("player.currentTime>0")
    click("play")
    for state in ["No grant","Expired","Unsupported","Conflict"]:
        page.select_option("#scenario",state)
        assert not page.locator("canvas").count()
    click("act:Acknowledged")
    click("reload")
    click("back")
    page.fill("#searchBox","impact")
    click("case:1")
    click("review")
    click("act:Resolved")
    page.locator("dialog form button").first.click()
    click("back")
    assert page.input_value("#searchBox")=="impact"
    screen("teacher")
    click("case:0")
    assert not page.locator("canvas,[data-do='act:Assigned']").count()
    screen("campus")
    page.select_option("#building","Arts Block")
    assert page.inner_text("#floor")=="Unspecified"
    page.select_option("#building","North Block")
    click("room:0")
    click("case:0")
    assert page.locator(".detail").is_visible()
    screen("principal")
    page.select_option("#period","Today")
    assert page.inner_text(".stat b >> nth=0")=="2"
    click("request:41")
    click("decide:41:Approved")
    page.locator("dialog form button").first.click()
    screen("operator")
    page.fill("#searchBox","41")
    click("request:41")
    click("decide:41:Installed")
    page.locator("dialog form button").first.click()
    assert "Installed" in page.inner_text("main")
    click("request:41")
    assert "Awaiting first heartbeat" in page.inner_text("dialog")
    click("close")
    screen("principal")
    assert "5 online" in page.inner_text("main") and "2 unknown" in page.inner_text("main")
    screen("teacher")
    click("sensor:5")
    assert "Unknown" in page.inner_text("dialog") and "No contact" in page.inner_text("dialog")
    click("close")
    screen("public")
    click("signin")
    click("invite")
    click("accepted")
    assert "No rooms are assigned" in page.inner_text("dialog")
    click("close")
    click("register")
    page.locator("dialog form button").first.click()
    click("go:operator")
    assert "Hillview" in page.inner_text("main")
    click("school:0")
    click("schoolDecision:0:Approved")
    page.locator("dialog form button").first.click()
    click("school:0")
    assert "Principal activation pending" in page.inner_text("dialog")
    click("close")
    page.click("#reset")
    screen("principal")
    click("request:41")
    click("decide:41:Rejected")
    page.locator("dialog form button").first.click()
    click("request:41")
    assert "Incomplete information" in page.inner_text("dialog")
    click("close")
    screen("operator")
    assert not page.locator('[data-do="request:41"]').count()
    assert not errors, errors
    print("Interactions passed")
    browser.close()
