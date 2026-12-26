#!/usr/bin/env python3
"""pictures.py DIR: what the picture tool (r166) brought back, judged and made whole. Each <name>.clip/ of frames becomes <name>.mp4 and is
removed. Red (exit 1) on nothing at all, a picture of one flat colour, a clip in which no frame differs from the first, or an ffmpeg failure."""
import hashlib, shutil, subprocess, sys
from pathlib import Path
from PIL import Image, ImageStat

d, bad = Path(sys.argv[1]), 0
def say(ok, line):
    global bad
    bad |= not ok
    print('ok  ' if ok else 'FAIL', line)
def spread(f):
    with Image.open(f) as im: return im.size, max(ImageStat.Stat(im.convert('RGB').resize((400, 225))).stddev)

stills, clips = sorted(d.glob('*.png')), sorted(d.glob('*.clip'))
if not stills and not clips: say(False, f'no picture in {d}')
for f in stills:
    (w, h), s = spread(f)
    say(s > 1, f'{f}: {w}x{h}' + ('' if s > 1 else ', one flat colour'))
for c in clips:
    frames = sorted(c.glob('*.png')); out = c.with_suffix('.mp4')
    if not frames: say(False, f'{c}: no frame'); continue
    moving = len({hashlib.md5(f.read_bytes()).digest() for f in frames})
    p = subprocess.run(['ffmpeg', '-y', '-v', 'error', '-framerate', '30', '-i', str(c / '%04d.png'), '-c:v', 'libx264', '-threads', '4',
                        '-pix_fmt', 'yuv420p', '-crf', '20', '-movflags', '+faststart', str(out)], capture_output=True, text=True)
    ok = moving > 1 and spread(frames[len(frames) // 2])[1] > 1 and p.returncode == 0
    say(ok, f'{out}: {len(frames)} frames, {moving} different, {len(frames) / 30:.1f} s {p.stderr.strip()}')
    if ok: shutil.rmtree(c)  # red: its frames stay, to be looked at
sys.exit(bad)
