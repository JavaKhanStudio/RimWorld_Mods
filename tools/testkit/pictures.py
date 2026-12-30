#!/usr/bin/env python3
"""pictures.py DIR: what the picture tool (r166) brought back, judged and made whole. Each <name>.clip/ of frames becomes <name>.mp4 and is
removed. Red (exit 1) on nothing at all, a picture of one flat colour, a clip in which no frame differs from the first, or an ffmpeg failure:
an exit code, a word on stderr, or fewer frames in the .mp4 than were filmed (short of memory, ffmpeg cut a clip and still exited 0, r267). A red
clip keeps its frames. Its test, no game needed: tests/picture/cut-clip.sh."""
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
    # Two threads to read and two to write: each holds whole frames in memory.
    p = subprocess.run(['ffmpeg', '-y', '-v', 'error', '-threads', '2', '-framerate', '30', '-i', str(c / '%04d.png'), '-c:v', 'libx264',
                        '-threads', '2', '-pix_fmt', 'yuv420p', '-crf', '20', '-movflags', '+faststart', str(out)], capture_output=True, text=True)
    q = subprocess.run(['ffprobe', '-v', 'error', '-threads', '2', '-count_frames', '-select_streams', 'v:0', '-show_entries', 'stream=nb_read_frames',
                        '-of', 'csv=p=0', str(out)], capture_output=True, text=True)
    held, said = q.stdout.strip() or 'none', ' '.join((p.stderr + q.stderr).split())
    whole = p.returncode == 0 and q.returncode == 0 and not said and held == str(len(frames))
    ok = whole and moving > 1 and spread(frames[len(frames) // 2])[1] > 1
    say(ok, f'{out}: {len(frames)} frames, {moving} different, {len(frames) / 30:.1f} s'
        + ('' if whole else f'; the .mp4 holds {held}, ffmpeg exited {p.returncode}: {said or "no word"}') + ('' if ok else f'; frames kept in {c}'))
    if ok: shutil.rmtree(c)  # red: its frames stay, to be looked at
sys.exit(bad)
