#!/usr/bin/env python3
"""r78: screenshot the catalogue page headless, to hand back what it looks like.
  tools/r78/shot.py <out.png> [theme] [--select id,id] [--click] [--pick] [--phone] [--full]
"""
import os, sys
from playwright.sync_api import sync_playwright
page_path = os.path.join(os.path.dirname(__file__), "..", "..", "modlists", "site", "index.html")
out = sys.argv[1]
theme = sys.argv[2] if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else "roman"
sel = sys.argv[sys.argv.index("--select") + 1] if "--select" in sys.argv else ""
url = "file://" + os.path.abspath(page_path) + "#theme=" + theme + ("&sel=" + sel if sel else "")
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 390, "height": 844} if "--phone" in sys.argv else {"width": 1500, "height": 1100})
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(url)
    pg.wait_for_timeout(2500)
    if "--click" in sys.argv:          # the selection works: a click on a card counts it
        before = pg.locator("#count").text_content()
        pg.locator(".card").nth(1).click()
        print("tray:", before, "->", pg.locator("#count").text_content())
    if "--pick" in sys.argv:           # r86: a collection's button selects all its mods, then unselects
        btn = pg.locator(".combo button").first
        want = len(btn.get_attribute("data-pick").split(","))
        btn.click(); on = pg.locator("#count").text_content()
        btn.click(); off = pg.locator("#count").text_content()
        btn.click()
        print("collection of", want, "->", on, "-> again:", off)
        assert on.startswith(f"{want} selected") and off.startswith("0 selected")
    pg.screenshot(path=out, full_page="--full" in sys.argv)
    print("cards:", pg.locator(".card").count(), "errors:", errors or "none")
    b.close()
