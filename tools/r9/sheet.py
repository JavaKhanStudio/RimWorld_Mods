#!/usr/bin/env python3
"""rimworld-runs r9: a sheet of drawn colonists, each beside what the save says and what drawn.json owns up to.

    ~/.cache/rimworld-assetgen/tools-venv/bin/python tools/r9/sheet.py <lastseen.json> <pictures dir> <out.png> [regex on race, genes, tattoos, body]
"""
import json, os, re, sys, textwrap
from PIL import Image, ImageDraw, ImageFont


def main(run_json, pics, out, want="."):
    run, drawn = json.load(open(run_json)), json.load(open(os.path.join(pics, "drawn.json")))
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 12)
    cells = []
    for pid, c in run["colonists"].items():
        lk = c["look"]
        off = set(lk.get("genesOff", []))
        genes = [g for g in lk.get("genes", []) if g not in off and any(y.get("parts") for y in GENES.get(f"GeneDef/{g}", []))]
        tattoos = [lk[k] for k in ("faceTattoo", "bodyTattoo") if lk.get(k) and not lk[k].startswith("NoTattoo")]
        said = f"{c['race']} {c['gender']} {lk.get('bodyType')} {c['lastSeen']['version'][:3]} | head {lk.get('headType') or lk.get('headGraphicPath')} | hair {lk.get('hairDef')} | " \
               f"skin {((lk.get('alien') or {}).get('colours', {}).get('skin') or [None])[0]} | tattoos {tattoos} | genes {genes} | fur {lk.get('more', {}).get('furDef')} | worn {[a['def'] for a in lk.get('apparel', [])]}"
        if re.search(want, said):
            cells.append((pid, said, drawn[pid]))
    W, H, cols = 460, 230, 4
    sheet = Image.new("RGB", (W * cols, H * -(-len(cells) // cols)), (88, 96, 84))
    pen = ImageDraw.Draw(sheet)
    for n, (pid, said, d) in enumerate(cells):
        x, y = n % cols * W, n // cols * H
        if d["drawn"]:
            img = Image.open(os.path.join(pics, pid + ".png")).resize((225, 225), Image.LANCZOS)
            sheet.paste(img, (x, y), img)
        text = "\n".join(textwrap.wrap(said, 36)[:12])
        pen.text((x + 228, y + 4), text, (255, 255, 255), font)
        bad = d["notes"] + [f"{m['what']} {m['def']} {m['why']}" for m in d["missing"]]
        pen.text((x + 4, y + 200), "\n".join(textwrap.wrap("; ".join(bad), 70)[:2]), (255, 210, 120), font)
    sheet.save(out)
    print(out, len(cells))


GENES = json.load(open(os.path.expanduser("~/r48-out/mods.json")))["defs"]
if __name__ == "__main__":
    main(*sys.argv[1:5])
