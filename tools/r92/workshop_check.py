#!/usr/bin/env python3
"""workshop_check.py: is an installed mod ready for the Steam Workshop? (r92)

  tools/r92/workshop_check.py [Mod] [PAGE_DIR]     default: RimLib docs/pages/rimlib

Reads the game's Mods/<Mod>/ (after tools/build.sh and tools/deploy.sh), because the game's upload
sends that whole folder, and prints one line per check. PAGE_DIR is the page tools/present makes:
its Steam text, whose pictures and links must open for a stranger. Uploads nothing.
Exit 0 only if every check passes. GAME_MODS: another Mods/ folder.
"""
import os
import re
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
GAME_MODS = Path(os.environ.get("GAME_MODS", "/mnt/e/steam/steamapps/common/RimWorld/Mods"))
SHIPS = {"About", "LoadFolders.xml", "Defs", "Patches", "Languages", "Textures", "Sounds", "1.7"}
name = sys.argv[1] if len(sys.argv) > 1 else "RimLib"
page = Path(sys.argv[2]) if len(sys.argv) > 2 else REPO / "docs/pages/rimlib"
mod = GAME_MODS / name
failed = 0


def check(what, bad):
    global failed
    failed += bool(bad)
    print(f"{'FAIL' if bad else 'ok  '} {what}" + "".join(f"\n       - {b}" for b in bad))


def status(url):
    """HTTP status of url as a stranger gets it, 0 when nothing answers."""
    try:
        return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=15).status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception:
        return 0


files = [f for f in mod.rglob("*") if f.is_file()]
check(f"only what the game reads would be uploaded ({len(files)} files, {sum(f.stat().st_size for f in files) // 1000} kB)",
      [str(f.relative_to(mod)) for f in files if f.relative_to(mod).parts[0] not in SHIPS or f.suffix == ".pdb"])
dlls = [f.relative_to(mod).as_posix() for f in files if f.suffix == ".dll"]
check(f"one dll, ours: {', '.join(dlls)}", [] if dlls == [f"1.7/Assemblies/{name}.dll"] else dlls or ["none"])
check("no path of this machine in a dll",
      [f.name for f in files if f.suffix == ".dll" and re.search(rb"[A-Z]:\\Users\\", f.read_bytes(), re.I)])

root = ET.parse(mod / "About/About.xml").getroot()
need = ["name", "author", "packageId", "modVersion", "url", "description", "supportedVersions/li"]
check("About.xml has " + ", ".join(need), [n for n in need if not (root.findtext(n) or "").strip()])
check("each dependency says where it is on Steam",
      [d.findtext("packageId") for d in root.iterfind("modDependencies/li") if not d.findtext("steamWorkshopUrl")])
size = len(root.findtext("description", "").encode())
check(f"description {size} bytes, Steam takes 8000", [] if size < 8000 else ["too long"])

png = mod / "About/Preview.png"
weight = png.stat().st_size if png.exists() else 0
check(f"Preview.png {weight} bytes, Steam takes under 1 MB", [] if 0 < weight < 1_000_000 else ["missing or too big"])

text = (page / "out/steam/workshop.txt").read_text(encoding="utf-8")
urls = sorted(set(re.findall(r"\[img\](.*?)\[/img\]", text) + re.findall(r"\[url=(.*?)\]", text) + [root.findtext("url")]))
with ThreadPoolExecutor(8) as pool:
    got = list(zip(urls, pool.map(status, urls)))
check(f"the page's {len(urls)} pictures and links open for a stranger", [f"{s or 'no answer'} {u}" for u, s in got if s not in (200, 403, 429)])
for u, s in got:
    if s in (403, 429):  # the site turns scripts away: that says nothing about the page
        print(f"look {u} answers {s} to a script: open it in a browser")
number = mod / "About/PublishedFileId.txt"
print("Workshop number: " + (number.read_text().strip() if number.exists() else "none yet, the upload makes a new page"))
sys.exit(bool(failed))
