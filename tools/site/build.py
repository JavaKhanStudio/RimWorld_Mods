#!/usr/bin/env python3
"""build.py: the mods' pages joined into one website, a folder of static files.

  tools/site/build.py [--out DIR]

Reads docs/site/site.toml and each mod's page.toml (tools/present/present.py draws the pages) and
writes _site/rimworld/: index.html, one folder per mod, fonts/, 404.html, sitemap.xml, the IndexNow key. The folder carries the
path it is served under, so Cloudflare needs no script (docs/site.md). Refuses a link to a private
repo of ours, a local link or picture that is not in the folder, and a page the sitemap does not name.
"""
import argparse, html, json, re, shutil, sys, tomllib
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/present"))
import present  # noqa: E402

AGPL = "https://www.gnu.org/licenses/agpl-3.0.html"
OURS = re.compile(r'<a href="https://github\.com/JavaKhanStudio/([^"/]+)[^"]*">(.*?)</a>')


def die(msg):
    sys.exit(f"build.py: {msg}")


def facts(p, mod_dir, url):
    """A mod for search engines (schema.org): only what its About.xml, page.toml and LICENSE say."""
    licence = next(f for f in (mod_dir / "LICENSE", ROOT / "LICENSE") if f.is_file())
    if "GNU AFFERO GENERAL PUBLIC LICENSE" not in licence.read_text(encoding="utf-8")[:200]:
        die(f"{licence} is not the AGPL the page's data names")
    d = {"@type": "SoftwareApplication", "name": p["name"].replace("\u200b", ""), "description": p["tagline"], "url": url,
         "image": url + "preview.png", "applicationCategory": "Game mod", "softwareRequirements": f"RimWorld {', '.join(p['about']['games'])}",
         "author": {"@type": "Person", "name": p["about"]["author"]}, "license": AGPL}
    if present.workshop_url(p):   # nothing to install is said until there is something
        d["installUrl"] = present.workshop_url(p)
    return d


def head(css, title, words, url, image, data):
    e = html.escape
    ld = json.dumps({"@context": "https://schema.org", **data}, ensure_ascii=False).replace("<", "\\u003c")
    return (f"\n<style>{css}</style>\n"
            f'<meta name="description" content="{e(words)}">\n<link rel="canonical" href="{e(url)}">\n'
            f'<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(words)}">'
            f'<meta property="og:url" content="{e(url)}"><meta property="og:image" content="{e(image)}">\n'
            f'<script type="application/ld+json">{ld}</script>\n')


def poster(m):
    """One mod on the home page: its own hero in its own colour, the whole of it a link."""
    p = m["p"]
    art = re.sub(r'href="(art/)', rf'href="{m["slug"]}/\1', p.get("hero", ""))
    art = re.sub(r'src="(art/)', rf'src="{m["slug"]}/\1', art)
    block = present.title_block({**p, "hero": art}, "hero").replace("<h1>", "<h2>").replace("</h1>", "</h2>")
    line = f'<p class="line">{present.to_html(p["tagline"])}</p>'
    go = '<span class="go">See the mod</span>'
    colours = f'--accent: {p["accent"]}; --accent2: {p.get("accent2", p["accent"])}'
    return f'<a class="mod" href="{m["slug"]}/" style="{html.escape(colours)}">{block}{line}{go}</a>'


def check(out, public, base):
    """Every local link and picture is a file of the site, and no link goes to a private repo of ours; every page
    names one address of its own (canonical, og:url), and the sitemap lists those and nothing else; every page, the 404
    too, shows the disclaimer Ludeon's licence asks for."""
    bad, pages = [], []
    for f in out.rglob("*.html"):
        if f"<p>{present.DISCLAIMER}</p>" not in f.read_text(encoding="utf-8"):
            bad.append(f"{f.relative_to(out)}: no Ludeon disclaimer")
        if f.name == "index.html":
            text, at = f.read_text(encoding="utf-8"), base + f.relative_to(out).as_posix().removesuffix("index.html")
            says = re.findall(r'<link rel="canonical" href="([^"]*)"', text) + re.findall(r'<meta property="og:url" content="([^"]*)"', text)
            if says != [at, at]:
                bad.append(f"{f.relative_to(out)}: canonical and og:url say {says}, its address is {at}")
            pages.append(at)
        bad += [f"{f.relative_to(out)}: {r}, a private repo" for r in
                re.findall(r"github\.com/JavaKhanStudio/([\w.-]+)", f.read_text(encoding="utf-8")) if r not in public]
        for ref in re.findall(r'\b(?:href|src)="([^"#][^"]*)"|url\(([^)#"\']+)\)', f.read_text(encoding="utf-8")):
            ref = ref[0] or ref[1]
            if urlsplit(ref).scheme:
                continue
            to = out / ref.removeprefix("/rimworld/") if ref.startswith("/") else f.parent / ref
            if not (to / "index.html" if ref.endswith("/") else to).is_file():
                bad.append(f"{f.relative_to(out)}: {ref}")
    listed = re.findall(r"<loc>([^<]*)</loc>", (out / "sitemap.xml").read_text(encoding="utf-8"))
    bad += [f"sitemap.xml: {u} is listed or built, not both" for u in set(listed) ^ set(pages)]
    if bad:
        die("wrong in the site:\n  " + "\n  ".join(bad))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=ROOT / "_site")
    a = ap.parse_args()
    s = tomllib.loads((ROOT / "docs/site/site.toml").read_text(encoding="utf-8"))
    out = a.out.resolve() / "rimworld"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    # .hero h1 in a look is the mod's name; on the home page that is an h2.
    look = present.DEFAULT_LOOK
    raw = (present.HERE / "base.css").read_text() + (present.HERE / "looks" / look / "look.css").read_text()
    (out / "fonts").mkdir()
    for font in sorted(set(re.findall(r"url\(fonts/([^)]+)\)", raw))):
        shutil.copy(present.HERE / "fonts" / font, out / "fonts")
        shutil.copy(present.HERE / "fonts" / f"OFL-{re.split(r'[-.]', font)[0].lower()}.txt", out / "fonts")
    css = (ROOT / "tools/site/home.css").read_text()

    mods = [m for m in s["mod"] if m.get("show", True)]
    private = {}
    for m in s["mod"]:
        m["dir"] = (ROOT / m["page"]).resolve()
        src = tomllib.loads((m["dir"] / "page.toml").read_text(encoding="utf-8")).get("source")
        m["public"] = src is None or src.rsplit("/", 1)[-1] in s["public_repos"]
        if not m["public"]:
            private[src] = m
    for m in mods:
        p = m["p"] = present.load(m["dir"], source=m["public"])
        to = out / m["slug"]
        shutil.copytree(m["dir"] / "art", to / "art")
        mod_dir = (m["dir"] / p.get("mod", "..")).resolve()
        shutil.copy(mod_dir / "About/Preview.png", to / "preview.png")
        url = f"{s['base']}{m['slug']}/"
        status = "" if p.get("workshop") else '<span class="soon">Not on the Steam Workshop yet.</span>'
        m["facts"] = facts(p, mod_dir, url)
        page = present.site(p, p.get("look", look), "../",
                            head(css, p["name"].replace("\u200b", ""), p["tagline"], url, url + "preview.png", m["facts"]),
                            f'<nav class="home-bar"><a href="../">&larr; {html.escape(s["name"])}</a></nav>', status)
        # While a mod's repo is private, its name links to its page here; with no page here, to nothing.
        for src, other in private.items():
            if other in mods:
                page = page.replace(f'href="{src}"', f'href="../{other["slug"]}/"')
        page = OURS.sub(lambda k: k[0] if k[1] in s["public_repos"] else k[2], page)
        (to / "index.html").write_text(page, encoding="utf-8")

    top = (f'<div class="hero top"><div class="hero-words"><h1>{html.escape(s["name"])}</h1>'
           f'<p class="tagline">{present.to_html(s["tagline"])}</p><div class="pitch"><p>{present.to_html(s["pitch"])}</p></div></div></div>')
    foot = ('<footer><p>RimWorld is a game by Ludeon Studios. These mods are not made or endorsed by them.</p>'
            '<p>Our art is <a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a>, '
            'our code <a href="https://www.gnu.org/licenses/agpl-3.0.html">AGPL-3.0</a>.</p>'
            f'<p>{present.DISCLAIMER}</p></footer>')
    style = present.styles(s, look, "").replace(".hero h1", ".hero :is(h1, h2)")
    body = f'{top}\n<div class="wall">{"".join(poster(m) for m in mods)}</div>\n{foot}'
    first = f"{s['base']}{mods[0]['slug']}/preview.png"
    data = {"@type": "CollectionPage", "name": s["name"], "description": s["tagline"], "url": s["base"],
            "hasPart": [m["facts"] for m in mods]}
    (out / "index.html").write_text(present.document(
        f"{s['name']} by JavaKhanStudio", style, body, "site home",
        head(css.replace(".hero h1", ".hero :is(h1, h2)"), s["name"], s["tagline"], s["base"], first, data)), encoding="utf-8")
    lost = (f'<div class="hero top"><div class="hero-words"><h1>Nothing here</h1><p class="tagline">'
            f'<a href="/rimworld/">Back to the mods</a></p></div></div>'
            f'<footer><p>{present.DISCLAIMER}</p></footer>')
    (out / "404.html").write_text(present.document("Not found", present.styles(s, look, "/rimworld/"), lost,
                                  "site home", f"<style>{css}</style>"), encoding="utf-8")
    urls = [s["base"]] + [f"{s['base']}{m['slug']}/" for m in mods]
    (out / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                     + "".join(f"<url><loc>{html.escape(u)}</loc></url>\n" for u in urls) + "</urlset>\n", encoding="utf-8")
    (out / f"{s['indexnow_key']}.txt").write_text(s["indexnow_key"], encoding="utf-8")
    check(out, s["public_repos"], s["base"])
    size = sum(f.stat().st_size for f in out.rglob("*") if f.is_file())
    print(f"{len(mods)} mods, {size / 1e6:.1f} MB -> {out}")


if __name__ == "__main__":
    main()
