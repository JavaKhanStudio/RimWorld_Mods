#!/usr/bin/env python3
"""takes.py OUT.png: RimLib's Preview.png with each way to show `mark` (r98), one row a take:
640 px as the game's mod page shows it, then 200 px as a small picture in a list."""
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image

REPO = Path(__file__).resolve().parents[2]
PAGE = REPO / "docs/pages/rimlib"
WAYS = ("title", "sticker", "ribbon")


def take(how):
    with tempfile.TemporaryDirectory() as t:
        page = Path(t) / "page"
        page.mkdir()
        (page / "art").symlink_to(PAGE / "art")
        toml = re.sub(r"^mark(_as)? = .*\n", "", (PAGE / "page.toml").read_text(encoding="utf-8"), flags=re.M)
        toml = toml.replace('mod = "../../../Mods/RimLib"', f'mod = "{REPO}/Mods/RimLib"\nimages_at = "x/"\nmark = "Beta"\nmark_as = "{how}"')
        (page / "page.toml").write_text(toml, encoding="utf-8")
        subprocess.run([sys.executable, REPO / "tools/present/present.py", page], check=True)
        return Image.open(page / "out/Preview.png").convert("RGB")


with ThreadPoolExecutor() as pool:
    takes = list(pool.map(take, WAYS))
sheet = Image.new("RGB", (1280 + 40 + 400, len(takes) * 540 - 22), "#1b2838")
for i, im in enumerate(takes):
    sheet.paste(im, (0, i * 540))
    sheet.paste(im.resize((200, 81), Image.LANCZOS).resize((400, 162), Image.NEAREST), (1320, i * 540 + 178))
sheet.save(sys.argv[1])
