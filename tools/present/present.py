#!/usr/bin/env python3
"""present.py: one page.toml per mod -> its website page AND its Steam Workshop page.

  tools/present/present.py PAGE_DIR [--look NAME] [--out DIR] [--check-links]

PAGE_DIR holds page.toml and its art/. The mod's name, version, dependencies and licence line are
read from About/About.xml, never typed twice. Written to PAGE_DIR/out (or --out):
  site/index.html      the website page: one folder, no script, nothing fetched from elsewhere
  steam/workshop.txt   the BBCode to paste as the Workshop description
  steam/img/*.png      the pictures that BBCode shows: the section banners and the cards
  steam/preview.html   that BBCode in a copy of Steam's column, to look at before pasting
  Preview.png          the mod's About/Preview.png, 2.468:1 (copy it there yourself)

A look is looks/NAME/look.css and nothing else: every look dresses the same HTML, so --look (or
`look =` in page.toml) changes the whole page. The format is explained in docs/pages.md.
"""
import argparse, html, json, re, shutil, subprocess, sys, tomllib, urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
STEAM_MAX = 8000          # bytes: k_cchPublishedDocumentDescriptionMax
SITE = HERE.parent.parent / "docs/site/site.toml"   # which mods the website shows, and where
PREVIEW_MAX = 1_000_000   # bytes: SetItemPreview, "must be under 1MB"
DEFAULT_LOOK = "poster"   # Simon, r46
# Word for word from https://rimworldgame.com/eula/ ("you must display the following disclaimer"): never reword it.
DISCLAIMER = ("Portions of the materials used to create this content/mod are trademarks and/or copyrighted works of "
              "Ludeon Studios Inc. All rights reserved by Ludeon. This content/mod is not official and is not endorsed by Ludeon.")


def die(msg):
    sys.exit(f"present.py: {msg}")


# --- the words: **bold**, *italic*, [text](url) and nothing else ---------------------------------
def to_html(s):
    s = html.escape(s.strip(), quote=False)
    s = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", lambda m: f'<a href="{html.escape(m[2])}">{m[1]}</a>', s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    return re.sub(r"\*(.+?)\*", r"<i>\1</i>", s)


def to_bb(s):
    s = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r"[url=\2]\1[/url]", s.strip())
    s = re.sub(r"\*\*(.+?)\*\*", r"[b]\1[/b]", s)
    return re.sub(r"\*(.+?)\*", r"[i]\1[/i]", s)


def paragraphs(s):
    return [re.sub(r"\s*\n\s*", " ", p.strip()) for p in re.split(r"\n\s*\n", s or "") if p.strip()]


# --- what About.xml already says -----------------------------------------------------------------
def about(mod):
    f = mod / "About/About.xml"
    if not f.is_file():
        die(f"no {f}: set `mod =` in page.toml to the mod's folder")
    r = ET.parse(f).getroot()
    deps = []
    for li in r.iterfind("modDependencies/li"):
        url = li.findtext("steamWorkshopUrl") or li.findtext("downloadUrl") or ""
        m = re.search(r"CommunityFilePage/(\d+)", url)
        deps.append((li.findtext("displayName"),
                     f"https://steamcommunity.com/sharedfiles/filedetails/?id={m[1]}" if m else url))
    return {"name": r.findtext("name"), "author": r.findtext("author"),
            "version": r.findtext("modVersion"), "deps": deps,
            "games": [li.text for li in r.iterfind("supportedVersions/li")]}


def load(page_dir, source=True):
    """source=False leaves out the link to the mod's repo: a private one is a 404 to a visitor."""
    f = page_dir / "page.toml"
    if not f.is_file():
        die(f"no {f}")
    p = tomllib.loads(f.read_text(encoding="utf-8"))
    for key in ("tagline", "pitch", "accent"):
        if key not in p:
            die(f"{f}: `{key}` is missing")
    if not source:
        p.pop("source", None)
    p["about"] = about((page_dir / p.get("mod", "..")).resolve())
    p.setdefault("name", p["about"]["name"])
    p["sections"] = p.pop("section", []) + closing(p)
    for s in p["sections"]:
        for c in s.get("card", []):
            if not c.get("scene"):
                die(f"{f}: the card '{c['title']}' has no `scene`: the picture says it, the words come second")
            c["file"] = slug(Path(c["scene"]).stem.removeprefix("scene-"))   # what short_names calls its Steam picture
            c["scene"] = picture(page_dir, c["scene"])
    if p.get("hero"):
        p["hero"] = picture(page_dir, p["hero"])
    return p


def closing(p):
    """The two sections every page ends on, from About.xml: what it needs, and who made what."""
    a = p["about"]
    needs = [f"RimWorld {', '.join(a['games'])}"] + [f"[{n}]({u})" if u else n for n, u in a["deps"]]
    credits = [*p.get("credits", []),
               "Code: [GNU AGPL-3.0](https://www.gnu.org/licenses/agpl-3.0.html). "
               "Art and sounds: [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).",
               "RimWorld is a game by Ludeon Studios. This mod is not made or endorsed by them."]
    if p.get("source"):
        credits.insert(0, f"Made by {a['author']}. [Source and bug reports]({p['source']}).")
    return [{"title": "What it needs", "list": needs}, {"title": "Credits", "list": credits}]


# --- blocks: the same HTML for the website and for Steam's pictures ------------------------------
def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def picture(page_dir, src):
    """An <img>, or the SVG itself: only an SVG written into the page can show the art/ it names."""
    f = page_dir / src
    if not f.is_file():
        die(f"no picture {f}")
    if f.suffix != ".svg":
        return f'<img src="{html.escape(src)}" alt="">'
    svg = f.read_text(encoding="utf-8")
    for href in re.findall(r'href="([^"#][^"]*)"', svg):
        if not (page_dir / href).is_file():
            die(f"{f}: no picture {href}")
    # Two scenes may name a filter alike: one page holds them all.
    return re.sub(r'(\bid="|url\(#|href="#)', lambda m: f"{m[1]}{f.stem}-", svg)


def banner(title):
    return f'<h2 class="banner" id="{slug(title)}"><span>{html.escape(title)}</span></h2>'


def scene(c):
    """The part of a card a visitor reads without reading: the scene and its few big words."""
    return f'<div class="scene">{c["scene"]}<h3><span>{html.escape(c["title"])}</span></h3></div>'


def card(c):
    tag = f'<p class="tag">{to_html(c["tag"])}</p>' if c.get("tag") else ""
    text = "".join(f"<p>{to_html(t)}</p>" for t in paragraphs(c.get("text")))
    facts = "".join(f"<div><dt>{to_html(k)}</dt><dd>{to_html(v)}</dd></div>" for k, v in c.get("facts", []))
    facts = f"<dl>{facts}</dl>" if facts else ""
    return (f'<article class="card" id="card-{slug(c["title"])}">{scene(c)}'
            f'<div class="card-body">{tag}{text}{facts}</div></article>')


def card_words(c):
    """The same words under the card's Steam picture, as text: Steam can search and translate it."""
    out = [f"[i]{to_bb(c['tag'])}[/i]"] if c.get("tag") else []
    out += [to_bb(t) for t in paragraphs(c.get("text"))]
    if c.get("facts"):
        out.append(" · ".join(f"{to_bb(k)}: [b]{to_bb(v)}[/b]" for k, v in c["facts"]))
    return "\n".join(out)


def title_block(p, cls):
    art = f'<div class="hero-art">{p["hero"]}</div>' if p.get("hero") else ""
    over = p.get("over", "")
    # The mark is drawn, so the title leaves out the "(Beta)" that About.xml's name ends on.
    name = p["name"].removesuffix(f" ({p['mark']})") if p.get("mark") else p["name"]
    ribbon = f'<b class="mark">{html.escape(p["mark"])}</b>' if p.get("mark") else ""
    words = "".join(f"<span>{html.escape(w)}</span> " for w in name.removeprefix(over).split())
    cls += " marked" if p.get("mark") else ""
    over = f'<p class="over">{html.escape(over)}</p>' if over else ""
    kind = "" if art else " no-art"
    return (f'<div class="{cls}{kind}">{art}<div class="hero-words">{over}<h1>{words}</h1>'
            f'<p class="tagline">{to_html(p["tagline"])}</p></div>{ribbon}</div>')


def styles(p, look, assets):
    css = (HERE / "base.css").read_text() + (HERE / "looks" / look / "look.css").read_text()
    return (f"<style>{css}\n:root {{ --accent: {p['accent']}; --accent2: {p.get('accent2', p['accent'])}; }}</style>").replace("url(fonts/", f"url({assets}fonts/")


def document(title, style, body, cls, head=""):
    return (f'<!doctype html>\n<html lang="en"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width, initial-scale=1">'
            f"<title>{html.escape(title)}</title>\n{style}{head}</head>\n<body class=\"{cls}\">\n{body}\n</body></html>\n")


def site(p, look, assets="", head="", nav="", status=""):
    """The website page. tools/site/build.py passes the last four: shared fonts, <head> lines, the way home, a word beside the links."""
    out = [nav, title_block(p, "hero"), "<main>", '<div class="pitch">']
    out += [f"<p>{to_html(t)}</p>" for t in paragraphs(p["pitch"])]
    links = [(n, u) for n, u in (("Get it on Steam", workshop_url(p)), ("Source", p.get("source"))) if u]
    out.append('<p class="links">' + "".join(f'<a href="{html.escape(u)}">{n}</a>' for n, u in links) + status + "</p></div>")
    for s in p["sections"]:
        out += ["<section>", banner(s["title"])]
        out += [f"<p>{to_html(t)}</p>" for t in paragraphs(s.get("text"))]
        if s.get("card"):
            out.append('<div class="cards">' + "".join(card(c) for c in s["card"]) + "</div>")
        if s.get("list"):
            out.append("<ul>" + "".join(f"<li>{to_html(i)}</li>" for i in s["list"]) + "</ul>")
        for q, a in s.get("qa", []):
            out.append(f'<div class="qa"><h4>{to_html(q)}</h4><p>{to_html(a)}</p></div>')
        out.append("</section>")
    out.append(f"</main>\n<footer><p>{DISCLAIMER}</p></footer>")
    return document(f"{p['name']}: a RimWorld mod", styles(p, look, assets), "\n".join(out).lstrip("\n"), "site", head)


def workshop_url(p):
    return f"https://steamcommunity.com/sharedfiles/filedetails/?id={p['workshop']}" if p.get("workshop") else None


def web_page(page_dir):
    """The address of this mod's page on our website; None for a mod the site does not show."""
    s = tomllib.loads(SITE.read_text(encoding="utf-8"))
    for m in s["mod"]:
        if m.get("show", True) and (SITE.parents[2] / m["page"]).resolve() == page_dir:
            return f"{s['base']}{m['slug']}/"


def steam(p, images_at, web=None, disclaimer=True):
    """The BBCode, and the blocks to photograph for it: (file name, HTML). `web`: its page on our site."""
    shots, out = [], []

    def shot(name, block):
        shots.append((name, block))
        return f"[img]{images_at}{name}.png[/img]"

    out += [to_bb(t) for t in paragraphs(p["pitch"])]
    for i, s in enumerate(p["sections"], 1):
        part = [shot(str(i) if p.get("short_names") else f"{i}-{slug(s['title'])}", banner(s["title"]))]
        part += [to_bb(t) for t in paragraphs(s.get("text"))]
        for c in s.get("card", []):
            name = f"{i}-{c['file']}" if p.get("short_names") else f"{i}-{slug(s['title'])}-{slug(c['title'])}"
            block = shot(name, scene(c))
            block = f"[url={c['link']}]{block}[/url]" if c.get("link") else block
            part.append(f"{block}\n{card_words(c)}\n")
        if s.get("list"):
            part.append("[list]\n" + "\n".join(f"[*]{to_bb(x)}" for x in s["list"]) + "\n[/list]")
        part += [f"[b]{to_bb(q)}[/b]\n{to_bb(a)}" for q, a in s.get("qa", [])]
        out.append(part[0] + "\n" + ("\n\n" if s.get("qa") else "\n").join(part[1:]))
    if web:
        out.append(to_bb(f"[This mod on our website]({web})"))
    if disclaimer:
        out.append(DISCLAIMER)
    # Steam already leaves a gap under a list: one line break after it, not two.
    return "\n\n".join(out).replace("[/list]\n\n", "[/list]\n") + "\n", shots


# --- a copy of Steam's column (655 px, pictures capped at 630, measured 22 Dec 2026) -------------
def steam_mock(bb, name, images_at):
    t = html.escape(bb, quote=False).replace(images_at, "img/")
    t = re.sub(r"\[img\](.*?)\[/img\]", r'<img src="\1">', t)
    t = re.sub(r"\[url=(.*?)\](.*?)\[/url\]", r'<a href="\1">\2</a>', t)
    t = re.sub(r"\[(/?)(b|i)\]", r"<\1\2>", t)
    t = re.sub(r"\[list\]\n(.*?)\n\[/list\]", lambda m: "<ul>" + m[1].replace("[*]", "<li>").replace("\n", "") + "</ul>", t, flags=re.S)
    left = re.search(r"\[/?[a-z*]+[=\]]", t)
    if left:
        die(f"BBCode the Steam copy cannot read: {left[0]}")
    css = ("body{margin:0;background:#1b2838;color:#acb2b8;font:14px/20px 'Motiva Sans',Arial,Helvetica,sans-serif}"
           "main{width:655px;margin:0 auto;padding:16px 20px 30px}h1{color:#fff;font-size:26px;font-weight:400}"
           "img{max-width:630px;vertical-align:top}a{color:#ebebeb}ul{margin:6px 0;padding-left:26px}b{color:#c6cbd0}"
           ".d{color:#fff;font-size:18px;margin:18px 0 10px}")
    return (f"<!doctype html><meta charset='utf-8'><title>{html.escape(name)} on Steam (copy)</title><style>{css}</style>"
            f"<main><h1>{html.escape(name)}</h1><img src='../Preview.png'><div class='d'>Description</div>{t.replace(chr(10), '<br>')}</main>")


def images_base(p, page_dir, out):
    """Where Steam will fetch the pictures: `images_at` in page.toml, else this repo on GitHub."""
    if p.get("images_at"):
        return p["images_at"].rstrip("/") + "/"
    git = lambda *a: subprocess.run(["git", "-C", str(page_dir), *a], capture_output=True, text=True).stdout.strip()
    m = re.search(r"github\.com[:/](.+?)(?:\.git)?$", git("remote", "get-url", "origin"))
    if not m:
        die("no GitHub remote: set `images_at` in page.toml to the public address of steam/img/")
    rel = (page_dir / "out/steam/img").resolve().relative_to(Path(git("rev-parse", "--show-toplevel")).resolve())
    return f"https://raw.githubusercontent.com/{m[1]}/main/{rel.as_posix()}/"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("page_dir", type=Path)
    ap.add_argument("--look")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--check-links", action="store_true", help="fetch every picture address: Steam shows a hole where one fails")
    a = ap.parse_args()
    page_dir = a.page_dir.resolve()
    p = load(page_dir)
    look = a.look or p.get("look", DEFAULT_LOOK)
    if not (HERE / "looks" / look / "look.css").is_file():
        die(f"no look '{look}': {', '.join(sorted(d.name for d in (HERE / 'looks').iterdir()))}")
    out = (a.out or page_dir / "out").resolve()
    images_at = images_base(p, page_dir, out)
    web = web_page(page_dir)
    bb, shots = steam(p, images_at, web)
    size = len(bb.encode())
    if web and size > STEAM_MAX:   # Ludeon's licence takes the website instead, and the link leads there
        print(f"no room for Ludeon's disclaimer: {size - STEAM_MAX} bytes to cut; it is at the foot of {web}")
        bb, shots = steam(p, images_at, web, disclaimer=False)
        size = len(bb.encode())
    if web and size > STEAM_MAX:   # the page's own words come before the link
        print(f"no room for the link to {web}: {size - STEAM_MAX} bytes to cut")
        bb, shots = steam(p, images_at, disclaimer=False)
        size = len(bb.encode())
    if size > STEAM_MAX:
        die(f"the Steam description is {size} bytes, Steam takes {STEAM_MAX}: cut words or move them into a card")

    for d in ("site", "steam"):
        shutil.rmtree(out / d, ignore_errors=True)
    (out / "steam/img").mkdir(parents=True)
    (out / "site").mkdir()
    if (page_dir / "art").is_dir():
        shutil.copytree(page_dir / "art", out / "site/art")
    css = (HERE / "base.css").read_text() + (HERE / "looks" / look / "look.css").read_text()
    (out / "site/fonts").mkdir()
    for font in sorted(set(re.findall(r"url\(fonts/([^)]+)\)", css))):
        shutil.copy(HERE / "fonts" / font, out / "site/fonts")
        shutil.copy(HERE / "fonts" / f"OFL-{re.split(r'[-.]', font)[0].lower()}.txt", out / "site/fonts")
    (out / "site/index.html").write_text(site(p, look), encoding="utf-8")
    (out / "steam/workshop.txt").write_text(bb, encoding="utf-8")
    (out / "steam/preview.html").write_text(steam_mock(bb, p["name"], images_at), encoding="utf-8")

    # Steam's pictures: every block on one sheet beside the site's art and fonts, each photographed.
    # Preview first: below scenes of fractional height its edge row would be half transparent.
    sheet = f'<div class="shot" data-file="../../Preview">{title_block(p, "hero preview")}</div>'
    sheet += "".join(f'<div class="shot" data-file="{n}">{b}</div>' for n, b in shots)
    sheet_file = out / "site/.sheet.html"
    sheet_file.write_text(document("sheet", styles(p, look, ""), sheet, "sheet"), encoding="utf-8")
    try:
        r = subprocess.run(["node", str(HERE / "shoot.mjs"), "blocks", str(sheet_file), str(out / "steam/img")])
    finally:
        sheet_file.unlink()
    if r.returncode:
        die("the pictures were not made (shoot.mjs)")
    weight = (out / "Preview.png").stat().st_size
    if weight >= PREVIEW_MAX:
        die(f"Preview.png is {weight} bytes, Steam refuses 1 MB and more")
    print(f"{p['name']} in '{look}': site/index.html, {len(shots)} Steam pictures, "
          f"description {size}/{STEAM_MAX} bytes, Preview.png {weight // 1000} kB -> {out}")
    if a.check_links:
        bad = 0
        for n, _ in shots:
            try:
                urllib.request.urlopen(urllib.request.Request(f"{images_at}{n}.png", method="HEAD"), timeout=20)
            except Exception as e:
                bad += 1
                print(f"  not reachable: {images_at}{n}.png ({e})")
        if bad:
            die(f"{bad} of {len(shots)} pictures are not public: Steam would show holes")


if __name__ == "__main__":
    main()
