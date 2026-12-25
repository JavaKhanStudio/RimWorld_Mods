#!/usr/bin/env python3
"""r101: phases of a run traced by trace-run.sh, and its slowest single steps. Usage: phases.py <out dir>"""
import re, sys
d = sys.argv[1]
L = [(float(m[1]), m[2], int(m[3]), m[4]) for m in (re.match(r'\++(\d+\.\d+) ([^ :]*):(\d+) (.*)', l) for l in open(d + '/trace.txt', errors='replace')) if m]
for l in open(d + '/times.txt'): print(l.strip())
t0 = L[0][0]
span = {}
for t, f, n, c in L: a = span.setdefault(f, [t, t]); a[1] = t
for f, (a, b) in span.items(): print(f'{f:22} {a - t0:6.1f} -> {b - t0:6.1f}')
L.sort()
print('slowest gaps between two steps:')
for g, x in sorted(((L[i + 1][0] - L[i][0], L[i]) for i in range(len(L) - 1)), reverse=True)[:14]: print(f'{g:6.1f}s at {x[0] - t0:6.1f} {x[1]}:{x[2]} {x[3][:110]}')
