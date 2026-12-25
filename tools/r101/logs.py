#!/usr/bin/env python3
"""r101: where a test game's seconds go, from the Player.log each Mining world test keeps in _scratch/<test>/.
start = first line to 'Initializing new game'; map = to 'game ready'; checks = to 'done:' (or the last test line).
Usage: logs.py [repo with _scratch]"""
import glob, os, re, statistics as st, sys
from datetime import datetime
repo = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), '../../../RimWorld_MiningWorld')
T = re.compile(r'^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d\.\d+)')
rows = []
for f in glob.glob(repo + '/_scratch/*/Player.log'):
    at = {}
    for l in open(f, errors='replace'):
        m = T.match(l)
        if not m: continue
        t = datetime.fromisoformat(m[1]).timestamp()
        at.setdefault('first', t); at['last'] = t
        if 'Initializing new game' in l: at.setdefault('new', t)
        if 'game ready:' in l: at.setdefault('ready', t)
        if re.search(r'Test\] ', l): at['done'] = t
    if {'new', 'ready', 'done'} <= at.keys():
        rows.append((os.path.basename(os.path.dirname(f)), at['new'] - at['first'], at['ready'] - at['new'], at['done'] - at['ready'], at['last'] - at['first']))
print(f"{'test':14} start   map checks total")
for r in sorted(rows, key=lambda r: r[3]): print(f'{r[0]:14} ' + ' '.join(f'{x:5.0f}' for x in r[1:]))
if rows: print('median         ' + ' '.join(f'{st.median(r[i] for r in rows):5.0f}' for i in range(1, 5)), ' n', len(rows))
