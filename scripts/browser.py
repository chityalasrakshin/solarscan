"""Exercise the staged or live release on Chromium without imagery credentials."""

import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def check(browser, url, width):
    mobile = width < 850
    page = browser.new_page(viewport={"width": width, "height": 844}, has_touch=mobile)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.set_default_timeout(60000)
    page.goto(url)
    expect(page.locator("#query")).to_be_enabled(timeout=60000)
    assert page.evaluate("document.body.scrollWidth<=innerWidth")
    page.wait_for_timeout(1400)
    page.screenshot(path=f"data/interim/overview-{width}.png")
    print(
        width,
        page.locator("#total").text_content(),
        "initial bytes",
        page.evaluate("performance.getEntriesByType('resource').reduce((n,e)=>n+e.decodedBodySize,0)"),
        flush=True,
    )
    if mobile:
        page.locator("#collapse").tap()
    page.locator("#rank").click()
    expect(page.locator("#ranking li")).to_have_count(50)
    page.locator("#ranking button").first.click()
    if mobile:
        page.locator("#inspect").tap()
    expect(page.locator("#advice")).to_contain_text("Provisional", timeout=30000)
    page.select_option("#language", "telugu")
    expect(page.locator("#advice")).to_contain_text("ప్రాథమిక", timeout=30000)
    page.select_option("#scenario", "high")
    expect(page.locator("#scenario")).to_be_enabled(timeout=30000)
    if mobile:
        page.locator("#inspect").tap()
    page.fill("#query", "ms-123301331-342240")
    page.press("#query", "Enter")
    expect(page.locator("#selection")).to_have_text("ms-123301331-342240")
    page.click('[data-layer="shade"]')
    page.select_option("#day", index=1)
    expect(page.locator("#angle")).to_contain_text("sun")
    page.click("#export")
    for link in ("csv", "geojson", "top50"):
        with page.expect_download() as event:
            page.click("#" + link)
        assert event.value.failure() is None
    page.keyboard.press("Escape")
    page.fill("#query", "missing")
    page.press("#query", "Enter")
    expect(page.locator("#feedback")).to_contain_text("No matching")
    assert not errors, errors
    page.goto(url + "lite.html?te")
    expect(page.locator("#results button")).to_have_count(50, timeout=30000)
    page.fill("#query", "551904")
    page.locator("#results button").first.click()
    expect(page.locator("#guide")).to_contain_text("ప్రాథమిక", timeout=30000)
    page.click("#lang")
    expect(page.locator("#guide")).to_contain_text("Provisional", timeout=30000)
    assert page.evaluate("document.body.scrollWidth<=innerWidth")
    assert not errors, errors
    page.close()


def launch(p):
    opts = {"args": ["--enable-unsafe-swiftshader"]}
    edge = Path("C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe")
    if edge.is_file():
        opts["executable_path"] = str(edge)
    return p.chromium.launch(**opts)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        url = sys.argv[1]
    else:
        server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory="dist"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        url = f"http://127.0.0.1:{server.server_port}/"
    with sync_playwright() as p:
        browser = launch(p)
        for width in (1440, 390):
            check(browser, url, width)
        browser.close()
        print("Browser checks passed", url)
