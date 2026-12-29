"""Smoke test the deployed public shell. Requires no dashboard credentials."""

import secrets
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = "https://satria-d.github.io/"


def check(browser, width):
    ctx = browser.new_context(viewport={"width": width, "height": 850})
    page = ctx.new_page()
    errors, responses = [], {}
    page.on("pageerror", lambda _: errors.append(True))
    page.on("response", lambda r: responses.update({r.url: r}))
    page.set_default_timeout(30000)
    response = page.goto(BASE, wait_until="networkidle")
    assert response.status == 200 and page.is_visible("#gate")
    assert not page.is_visible("#dashboard")
    for key in [
        "",
        "app.mjs",
        "crypto.mjs",
        "model.mjs",
        "description.mjs",
        "style.css",
    ]:
        asset = responses[BASE + key]
        assert asset.status == 200
        assert asset.body() == Path("web", key or "index.html").read_bytes(), key
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    # A random local input tests the Web Crypto failure path without a login request.
    page.fill("#password", secrets.token_urlsafe(26))
    page.click("#submit")
    page.locator("#message").filter(has_text="Password tidak cocok").wait_for(
        state="visible"
    )
    data = responses[BASE + "data.enc.json"]
    assert data.status == 200 and data.body() == Path("web/data.enc.json").read_bytes()
    assert not page.input_value("#password") and not page.is_visible("#dashboard")
    assert not errors
    print(
        "LIVE_CHECK",
        width,
        "assets=match snapshot=match locked=true etag=",
        bool(data.headers.get("etag")),
    )
    ctx.close()


if __name__ == "__main__":
    with sync_playwright() as p:
        chromium = p.chromium.launch()
        try:
            for size in (1366, 390, 320):
                check(chromium, size)
        finally:
            chromium.close()
