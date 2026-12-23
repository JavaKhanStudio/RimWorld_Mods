"""r75: The Doc's three logo takes at 512, 48 and 24 px (takes.png), and the twitchmod and
chickenification marks at the same sizes (kin.png). Also writes a.png, b.png, c.png (512).
Usage: uv run --no-project --with cairosvg --with pillow python tools/r75/sheet.py <outdir>"""
import io, pathlib, sys
import cairosvg
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/logo"))
import draw

out = pathlib.Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)

def png(svg):
    return Image.open(io.BytesIO(cairosvg.svg2png(
        bytestring=svg.encode(), output_width=512, output_height=512))).convert("RGBA")

takes = [png(draw.mark_thedoc(t)) for t in "abc"]
kin = [png(draw.mark_twitchmod()), png(draw.mark_chickenification())]
for t, m in zip("abc", takes):
    m.save(out / f"{t}.png")

def board(marks, name):
    """One column a mark: 512, then 48 and 24 at true size, then those two enlarged."""
    sheet = Image.new("RGBA", (560 * len(marks), 960), "#8f8f8f")
    for i, m in enumerate(marks):
        x = 560 * i + 24
        sheet.alpha_composite(m, (x, 60))
        s48, s24 = (m.resize((n, n), Image.LANCZOS) for n in (48, 24))
        sheet.alpha_composite(s48, (x, 600))
        sheet.alpha_composite(s24, (x + 12, 680))
        sheet.alpha_composite(s48.resize((288, 288), Image.NEAREST), (x + 72, 600))
        sheet.alpha_composite(s24.resize((144, 144), Image.NEAREST), (x + 368, 600))
    sheet.convert("RGB").save(out / name)

board(takes, "takes.png")
board(kin, "kin.png")
