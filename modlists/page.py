#!/usr/bin/env python3
"""The catalogue's data file (r78): site/catalogue.js, read by site/index.html with a
<script> tag, so the page opens from the disk (file://) with no server. One mod a line,
so a week's git diff reads mod by mod. It is the only copy of the sweep's answer:
a session reads it with load().

  python3 -c "import sys; sys.path.insert(0, 'modlists'); import page; print(len(page.load()['mods']))"
"""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "site", "catalogue.js")
HEAD = "window.CATALOGUE = "
COMBOS = os.path.join(HERE, "site", "collections.js")
COMBOS_HEAD = "window.COMBOS = "
IMG = "https://images.steamusercontent.com/ugc/"
# A mod's field left out of the file when it holds its default: the file must stay under the
# push check's 1 MB. index.html and load() put the defaults back.
DEFAULTS = {"fav": 0, "updated": "", "preview": "", "excerpt": "", "versions": [], "v17": False,
            "v17_from": "", "top": None, "trend": False, "installed": False, "saves": 0,
            "packageId": "", "translation": False, "needs": [], "themes": {}}


def dump(x, sort=True):
    s = json.dumps(x, ensure_ascii=False, separators=(",", ":"), sort_keys=sort)
    # Inside a <script>: no "</script>", no line separators JavaScript reads as a newline.
    return s.replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


def write(cat, out=OUT):
    head = {k: v for k, v in cat.items() if k != "mods"}
    head["img"] = IMG
    head["defaults"] = DEFAULTS
    lines = [HEAD + dump(head, sort=False)[:-1] + ',"mods":[']   # the themes keep themes.toml's order
    lines += [dump(compact(m)) + "," for m in cat["mods"]]
    lines[-1] = lines[-1].rstrip(",")
    lines.append("]};")
    put(out, lines, "shorten EXCERPT in sweep.py or tighten a theme's words")


def write_combos(c, out=COMBOS):
    """site/collections.js (combos.py): one collection a line, then one mod a line for those
    the catalogue does not hold: [title, 1 when it declares 1.7]."""
    table = lambda d: [dump(k) + ":" + dump(v) + "," for k, v in sorted(d.items())]
    head = {k: v for k, v in c.items() if k not in ("collections", "mods")}
    lines = [COMBOS_HEAD + dump(head, sort=False)[:-1] + ',"collections":{'] + table(c["collections"])
    lines[-1] = lines[-1].rstrip(",")
    lines += ['},"mods":{'] + table(c["mods"])
    lines[-1] = lines[-1].rstrip(",")
    put(out, lines + ["}};"], "lower PER_THEME or TITLE in combos.py")


def put(out, lines, cure):
    tmp = out + ".tmp"
    open(tmp, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    os.replace(tmp, out)
    size = os.path.getsize(out)
    print(f"data -> {os.path.relpath(out)} ({size // 1024} KB), page: site/index.html")
    if size > 950 * 1024:
        print(f"WARNING: {os.path.basename(out)} nears the push check's 1 MB: {cure}")


def compact(m):
    m = {k: v for k, v in m.items() if k not in DEFAULTS or v != DEFAULTS[k]}
    if m.get("preview", "").startswith(IMG):
        m["preview"] = m["preview"][len(IMG):]
    if "themes" in m:           # a guess read in the title is the usual case: only the word is kept
        m["themes"] = {k: v["word"] if v.get("where") == "title" else v for k, v in m["themes"].items()}
    return m


def load(path=OUT):
    """The catalogue as the sweep made it: every field back, previews whole."""
    text = open(path, encoding="utf-8").read()
    cat = json.loads(text[len(HEAD):].rstrip().rstrip(";"))
    for i, m in enumerate(cat["mods"]):
        m = cat["mods"][i] = {**json.loads(json.dumps(cat["defaults"])), **m}
        if m["preview"] and not m["preview"].startswith("http"):
            m["preview"] = cat["img"] + m["preview"]
        m["themes"] = {k: {"how": "guessed", "word": v, "where": "title"} if isinstance(v, str) else v
                       for k, v in m["themes"].items()}
    return cat


def load_combos(path=COMBOS):
    text = open(path, encoding="utf-8").read()
    return json.loads(text[len(COMBOS_HEAD):].rstrip().rstrip(";"))
