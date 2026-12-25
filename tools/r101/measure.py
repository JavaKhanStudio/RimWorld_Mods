#!/usr/bin/env python3
"""r101: what the game runs of every RimWorld board cost, read from the sessions' transcripts (no game started).
Usage: measure.py [days]   (default 5)
Counts lines run-game.sh and game-lock.sh print into a tool result. Background runs are left out of the waits: their real
time is not in the transcript, so the waits here are a floor. Tool time = result time - call time."""
import collections, concurrent.futures as cf, glob, json, os, re, sys, time
from datetime import datetime
DAYS = float(sys.argv[1]) if len(sys.argv) > 1 else 5
EXIT = re.compile(r'RimWorld exited (\d+) after (\d+)s')
TEST = re.compile(r'tests/([\w-]+)/run\.sh')
def ts(s): return datetime.fromisoformat(s.replace('Z', '+00:00')).timestamp()
def text(c):
    if isinstance(c, str): return c
    return '\n'.join(x.get('text', '') for x in c or [] if isinstance(x, dict))
def one(path):
    calls, out = {}, []
    for line in open(path, errors='replace'):
        if '"tool_use"' not in line and '"tool_result"' not in line: continue
        try: d = json.loads(line)
        except ValueError: continue
        c = (d.get('message') or {}).get('content')
        if not isinstance(c, list) or 'timestamp' not in d: continue
        for b in c:
            if b.get('type') == 'tool_use':
                i = b.get('input') or {}
                calls[b['id']] = (ts(d['timestamp']), str(i.get('command', '')), bool(i.get('run_in_background')))
            elif b.get('type') == 'tool_result' and b.get('tool_use_id') in calls:
                t0, cmd, bg = calls[b['tool_use_id']]
                t = text(b.get('content'))
                ex = EXIT.findall(t)
                held = 'another run holds' in t
                if ex or held:
                    out.append(dict(board=os.path.basename(os.path.dirname(path)).split('GitHub-')[-1], t0=t0, el=ts(d['timestamp']) - t0,
                        bg=bg, ex=[(int(a), int(s)) for a, s in ex], held=held, gaveup='still held after' in t,
                        tests=sorted(set(TEST.findall(cmd))), red=bool(re.search(r'^\s*FAIL', t, re.M)), direct=bool(re.search(r'run\.sh|run-game|with-game-lock', cmd))))
    return out
def pct(v, p): v = sorted(v); return v[min(len(v) - 1, int(len(v) * p))] if v else None
if __name__ == '__main__':
    files = [f for f in glob.glob(os.path.expanduser('~/.claude/projects/*RimWorld*/**/*.jsonl'), recursive=True) if os.path.getmtime(f) > time.time() - DAYS * 86400]
    with cf.ProcessPoolExecutor(6) as p: rows = [r for x in p.map(one, files) for r in x]
    print(len(files), 'transcripts;', len(rows), 'tool results with a run or a wait')
    runs = [(r, a, s) for r in rows for a, s in r['ex'] if r['direct']]
    print('runs seen', len(runs), 'exit codes', collections.Counter(a for _, a, _ in runs).most_common())
    s = [x for _, _, x in runs]; print('game seconds: median', pct(s, .5), 'p90', pct(s, .9), 'total h', round(sum(s) / 3600, 1))
    fg = [r for r in rows if r['direct'] and not r['bg'] and len(r['ex']) == 1]
    for name, g in (('waited', [r for r in fg if r['held']]), ('no wait', [r for r in fg if not r['held']])):
        over = [r['el'] - r['ex'][0][1] for r in g]
        print(f'foreground, one run, {name}: {len(g)}; seconds outside the game: median {pct(over, .5)}, p90 {pct(over, .9)}, total h {sum(over) / 3600:.1f}')
    h = [r for r in rows if r['held']]; print('results that queued', len(h), 'gave up', sum(r['gaveup'] for r in h))
    print('red (FAIL line) among direct results with a run', sum(r['red'] for r in rows if r['direct'] and r['ex']), 'of', sum(1 for r in rows if r['direct'] and r['ex']))
    by = collections.defaultdict(list)
    for r in rows:
        if len(r['tests']) == 1 and len(r['ex']) == 1: by[r['tests'][0]].append(r)
    print('test: runs, red, median game s')
    for k, g in sorted(by.items(), key=lambda x: -len(x[1]))[:30]: print(f"  {k}: {len(g)}, {sum(r['red'] for r in g)}, {pct([r['ex'][0][1] for r in g], .5)}")
