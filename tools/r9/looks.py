#!/usr/bin/env python3
"""r9: three takes of the catalogue's look, each the REAL page (modlists/site/index.html, its data,
its code) with a stylesheet on top, so what is judged is what would land.
  tools/r9/looks.py            writes modlists/site/look-<take>.html and looks.html (side by side); not committed
  tools/r9/looks.py --shoot D  and a picture of each into folder D: desk, phone
"""
import os, sys
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "..", "..", "modlists", "site")
TAKES = ["covers", "ingame", "almanac"]
read = lambda p: open(p, encoding="utf-8").read()


def build():
    page, base = read(os.path.join(SITE, "index.html")), read(os.path.join(HERE, "base.css"))
    small = "?imw=144&imh=144&ima=fit&impolicy=Letterbox"
    assert page.count("</style>") == 1 and small in page
    for t in TAKES:
        out = page.replace("</style>", base + read(os.path.join(HERE, t + ".css")) + "</style>")
        if t == "covers":            # the picture is the card: a sharper one
            out = out.replace(small, "?imw=512&imh=512&ima=fit&impolicy=Letterbox")
        open(os.path.join(SITE, f"look-{t}.html"), "w", encoding="utf-8").write(out)
    frames = "".join(f'<figure><figcaption>{n} {t.upper()} <a href="{f}" target="_blank">open alone</a></figcaption>'
                     f'<iframe src="{f}#theme=qol"></iframe></figure>'
                     for n, t, f in [("old", "today", "index.html")] + [(f"1{'ABC'[i]}", t, f"look-{t}.html") for i, t in enumerate(TAKES)])
    open(os.path.join(SITE, "looks.html"), "w", encoding="utf-8").write(
        '<!doctype html><meta charset="utf-8"><title>Looks of the catalogue</title><style>body{margin:0;background:#333;color:#fff;'
        'font:14px system-ui;display:flex;gap:12px;overflow-x:auto;padding:8px}figure{margin:0;flex:none}figcaption{padding:4px}'
        'a{color:#fc6}iframe{width:1240px;height:92vh;border:0;background:#fff}</style>' + frames)


def shoot(job):
    from playwright.sync_api import sync_playwright
    out, take, theme, size = job
    f = "index.html" if take == "old" else f"look-{take}.html"
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": size[0], "height": size[1]})
        errors = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.goto("file://" + os.path.abspath(os.path.join(SITE, f)) + "#theme=" + theme)
        pg.wait_for_selector(".card")
        pg.locator(".card img").nth(1).click()          # one chosen card, to judge that state too
        pg.wait_for_timeout(2500)
        wide = pg.evaluate("document.documentElement.scrollWidth - innerWidth")
        pg.screenshot(path=out)
        b.close()
    return f"{os.path.basename(out)}: errors {errors or 'none'}, overflow {wide}px"


if __name__ == "__main__":
    build()
    if "--shoot" in sys.argv:
        d = sys.argv[sys.argv.index("--shoot") + 1]
        os.makedirs(d, exist_ok=True)
        jobs = [(f"{d}/{t}-{n}.png", t, th, s) for t in ["old"] + TAKES
                for n, th, s in [("desk", "qol", (1360, 900)), ("phone", "ui_light", (390, 844)), ("roman", "roman", (1360, 900))]]
        with ThreadPoolExecutor(4) as ex:
            print("\n".join(ex.map(shoot, jobs)))
