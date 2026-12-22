#!/usr/bin/env python3
"""guess.py: does a stranger get what a page's scenes say, with every word hidden?

  tools/present/guess.py PAGE_DIR [SCENE ...] [--times N] [--model NAME] [--keep DIR]

Draws each card's scene of PAGE_DIR/page.toml without its title, and asks a small model that is told
nothing (its own empty folder, files named 1.png, 2.png...) what each one says. SCENE is a file name
without .svg; without it, every scene. It prints the card's title above the answers and judges
nothing: read them, and redraw the scenes it gets wrong (docs/pages.md). --keep DIR keeps the pictures.
"""
import argparse, shutil, subprocess, sys, tempfile, tomllib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ASK = ("Read the picture {n}.png. It is one panel of an advert for something you know nothing about. "
       "In one sentence, what is this panel telling you about the white animal or the main subject? "
       "Then, on a second line, that message in two to four words.")

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("page", type=Path)
ap.add_argument("scenes", nargs="*")
ap.add_argument("--times", type=int, default=3)
ap.add_argument("--model", default="haiku")
ap.add_argument("--keep", type=Path)
a = ap.parse_args()

page = a.page.resolve()
conf = tomllib.loads((page / "page.toml").read_text(encoding="utf-8"))
cards = [c for s in conf.get("section", []) for c in s.get("card", [])]
if a.scenes:
    unknown = set(a.scenes) - {Path(c["scene"]).stem for c in cards}
    if unknown:
        sys.exit(f"guess.py: no such scene in page.toml: {', '.join(sorted(unknown))}")
    cards = [c for c in cards if Path(c["scene"]).stem in a.scenes]

with tempfile.TemporaryDirectory(prefix="guess-") as tmp:
    tmp = Path(tmp)
    asked = tmp / "asked"                      # what the model sees: numbered pictures, no name, no word
    asked.mkdir()
    shots = "".join(f'<div class="shot" data-file="{n}">{(page / c["scene"]).read_text(encoding="utf-8")}</div>'
                    for n, c in enumerate(cards, 1))
    sheet = tmp / "sheet.html"
    sheet.write_text(f'<!doctype html><meta charset="utf-8"><base href="{page.as_uri()}/">'
                     f'<style>body{{margin:0}}.shot,svg{{display:block;width:630px;height:300px}}</style>{shots}',
                     encoding="utf-8")
    subprocess.run(["node", str(HERE / "shoot.mjs"), "blocks", str(sheet), str(asked)], check=True)
    if a.keep:
        a.keep.mkdir(parents=True, exist_ok=True)
        for n, c in enumerate(cards, 1):
            shutil.copyfile(asked / f"{n}.png", a.keep / f"{Path(c['scene']).stem}.png")
    def ask(n):
        r = subprocess.run(["claude", "-p", ASK.format(n=n), "--model", a.model, "--allowedTools", "Read"],
                           cwd=asked, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=120)
        if r.returncode:
            raise RuntimeError(f"claude failed: {r.stderr or r.stdout}")
        return " | ".join(l.strip() for l in r.stdout.splitlines() if l.strip())

    # The answers do not depend on each other: asked together, but only a few sessions at a time.
    with ThreadPoolExecutor(max_workers=4) as pool:
        answers = [[pool.submit(ask, n) for _ in range(a.times)] for n in range(1, len(cards) + 1)]
        for c, said in zip(cards, answers):
            print(f"\n== {c['title']}  ({c['scene']})", flush=True)
            for s in said:
                print(f"  - {s.result()}", flush=True)
