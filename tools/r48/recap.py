#!/usr/bin/env python3
"""rimworld-runs r7: a run's recap page, from its data alone: recap.html, its timeline and everyone as last seen.

    python3 -I tools/r48/recap.py <run folder>

Reads <run folder>/timeline.json (timeline.py), lastseen.json (lastseen.py), mods.json (labels; optional) and
last-seen/<style>/ (draw_rimworld.py writes « rimworld »; a Ficelle one goes beside it as « ficelle »).
Every style found there gets a button. Change the look here: the data files stay as they are.
"""
import html, json, os, re, sys
from collections import defaultdict

LANES = (("death", "Deaths"), ("arrival", "Arrivals"), ("threat", "Threats"), ("love", "Love"), ("arrest", "Arrests, captures"), ("birth", "Births"), ("back", "Back from death"))
ICON = {"death": "✝", "arrival": "+", "threat": "⚔", "love": "♥", "birth": "★", "back": "↺", "win": "⚑", "lost": "−", "arrest": "⊘", "craft": "✦", "quest": "?"}
STYLES = {"rimworld": "RimWorld", "ficelle": "Ficelle"}
esc = lambda s: html.escape(str(s if s is not None else ""))
CSS = """
:root{--page:#f6f5f2;--card:#fff;--ink:#191919;--soft:#666;--line:#e7e7e7;--mark:#257de0;--ground:#8a8f72;--gap:#efece4}
@media(prefers-color-scheme:dark){:root{--page:#111;--card:#191919;--ink:#efefef;--soft:#9c9c9c;--line:#303030;--mark:#338ced;--ground:#6d7159;--gap:#242320}}
*{box-sizing:border-box}body{margin:0;background:var(--page);color:var(--ink);font:16px/1.5 system-ui,sans-serif}
main{max-width:1120px;margin:auto;padding:32px 24px}h1{font-size:34px;margin:0}h2{font-size:21px;margin:36px 0 10px}p{margin:4px 0}
.soft,small{color:var(--soft)}.box{background:var(--card);border-radius:12px;padding:16px;position:relative}
svg{display:block;width:100%;height:auto}svg text{font:12px system-ui,sans-serif;fill:var(--soft)}
#tip{position:absolute;display:none;background:var(--ink);color:var(--card);padding:6px 10px;border-radius:6px;font-size:13px;pointer-events:none;max-width:280px;z-index:2}
ol{list-style:none;margin:0;padding:0;columns:2;column-gap:32px}li{break-inside:avoid;display:grid;grid-template-columns:76px 22px 1fr;padding:3px 0}
li.m3{font-weight:650}li small{font-weight:400}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:14px}
.card{background:var(--card);border-radius:12px;overflow:hidden}.pic{background:var(--ground);height:210px;position:relative;text-align:center}
.pic img.p{height:210px;width:210px}.pic img.w{position:absolute;right:10px;bottom:10px;width:56px}
.body{padding:10px 14px 14px}.body b{font-size:18px}.wear{font-size:14px;margin-top:6px}.wear span{display:block}
i.dye{display:inline-block;width:11px;height:11px;border-radius:3px;margin-right:6px;border:1px solid var(--soft)}
button{font:inherit;padding:5px 14px;border:1px solid var(--soft);background:none;color:inherit;border-radius:99px;margin-right:6px}button.on{background:var(--ink);color:var(--card)}
@media(max-width:760px){ol{columns:1}}
"""
JS = """
const box=document.getElementById('chart'),tip=document.getElementById('tip');
box.addEventListener('mousemove',e=>{const t=e.target.closest('[data-t]');if(!t){tip.style.display='none';return}
tip.textContent=t.dataset.t;tip.style.display='block';const r=box.getBoundingClientRect();
tip.style.left=Math.min(e.clientX-r.left+12,r.width-290)+'px';tip.style.top=e.clientY-r.top+14+'px'});
box.addEventListener('mouseleave',()=>tip.style.display='none');
document.querySelectorAll('button').forEach(b=>b.onclick=()=>{document.querySelectorAll('button').forEach(x=>x.classList.toggle('on',x==b));
document.querySelectorAll('img[data-id]').forEach(i=>i.src='last-seen/'+b.dataset.s+'/'+i.dataset.id+'.png')});
"""


def merged(events):
    """One line for one fight (the big kills of the same tenth of a day), and for all who joined between two saves."""
    out, fights, groups = [], {}, {}
    for e in events:
        if e["kind"] == "arrival" and e["source"] == "saves":
            if e["until"] in groups:
                groups[e["until"]]["names"] += e["who"]
            else:
                groups[e["until"]] = {**e, "names": list(e["who"])}
                out.append(groups[e["until"]])
            continue
        m = re.match(r"(.+) killed (.+), a major threat", e["text"])
        if not m:
            out.append(e)
        elif e["day"] in fights:
            fights[e["day"]].append(m.groups())
        else:
            fights[e["day"]] = [m.groups()]
            out.append({**e, "fight": e["day"]})
    for e in groups.values():
        n = e["names"]
        e["text"] = f"{', '.join(n[:-1])}{' and ' * (len(n) > 1)}{n[-1]} joined (after day {e['from']:g})."
    for e in out:
        if "fight" in e:
            f = fights[e["fight"]]
            who, what = list(dict.fromkeys(a for a, _ in f)), [b for _, b in f]
            e["text"] = f"{' and '.join([', '.join(who[:-1])] * bool(who[:-1]) + who[-1:])} killed " + ", ".join(f"{what.count(w)} {w}{'s' * (what.count(w) > 1)}" for w in dict.fromkeys(what))
    return out


def chart(t, shown):
    W, L, R, top, H = 1088, 118, 16, 14, 150
    days = max(t["days"], 1)
    X = lambda d: L + d / days * (W - L - R)
    lanes = [(k, n) for k, n in LANES if any(e["kind"] == k for e in shown)]
    y0 = top + H
    full = y0 + 34 + 26 * len(lanes) + 26
    S = [f'<svg viewBox="0 0 {W} {full}" role="img" aria-label="Colonists over time, and the events that matter">']
    at = 0
    for a, b in t["covered"] + [[days, days]]:
        if a - at > .5:
            S.append(f'<rect x="{X(at):.1f}" y="{top}" width="{X(a) - X(at):.1f}" height="{full - top - 24}" fill="var(--gap)" data-t="Day {at:g} to {a:g}: no letter of the game is left. Bodies, tales and the colonist count still speak."/>')
        at = max(at, b)
    count = t["graphs"].get("FreeColonists") if t["stepDays"] else None
    if count:
        high = max(count)
        tick = max(1, round(high / 4))
        Y = lambda v: y0 - v / high * (H - 10)
        for v in range(0, int(high) + 1, tick):
            S.append(f'<line x1="{L}" x2="{W - R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="var(--line)"/><text x="{L - 8}" y="{Y(v) + 4:.1f}" text-anchor="end">{v}</text>')
        S.append(f'<text x="0" y="{top + 10}">Colonists</text>')
        d = f"M{X(0):.1f} {Y(count[0]):.1f}" + "".join(f"H{X(i * t['stepDays']):.1f}V{Y(v):.1f}" for i, v in enumerate(count) if i) + f"H{X(days):.1f}"
        S.append(f'<path d="{d}V{y0}H{X(0):.1f}Z" fill="var(--mark)" opacity=".1"/><path d="{d}" fill="none" stroke="var(--mark)" stroke-width="2" stroke-linejoin="round"/>')
        w = X(t["stepDays"]) - X(0)
        S += [f'<rect x="{X(i * t["stepDays"]):.1f}" y="{top}" width="{w:.2f}" height="{H}" fill="transparent" data-t="Day {i * t["stepDays"]:g}: {int(v)} colonists"/>' for i, v in enumerate(count)]
    for n, (k, name) in enumerate(lanes):
        y = y0 + 34 + 26 * n
        S.append(f'<text x="0" y="{y + 4}">{ICON[k]} {name}</text><line x1="{L}" x2="{W - R}" y1="{y}" y2="{y}" stroke="var(--line)"/>')
        S += [f'<circle cx="{X(e["day"]):.1f}" cy="{y}" r="6" fill="var(--mark)" stroke="var(--card)" stroke-width="2" data-t="Day {e["day"]:g}: {esc(e["text"])}"/>' for e in shown if e["kind"] == k]
    step = next(s for s in (1, 2, 5, 10, 20, 50, 100) if days / s <= 14)
    S += [f'<text x="{X(d):.1f}" y="{full - 4}" text-anchor="middle">{"day " if not d else ""}{d}</text>' for d in range(0, int(days) + 1, step)]
    return "".join(S) + "</svg>"


def words(run_defs, name, kind="ThingDef"):
    label = (run_defs.get(f"{kind}/{name}") or {}).get("label")
    return label or re.sub(r"(?<=[a-z])(?=[A-Z])", " ", re.sub(r"^(Apparel|Gun|MeleeWeapon|Leather)_", "", name)).replace("_", " ").lower()


def dye(s):
    v = [float(x) for x in re.findall(r"-?\d*\.?\d+", s or "")][:3]
    return "#" + "".join(f"{min(255, round(x if max(v) > 1 else x * 255)):02x}" for x in v) if len(v) == 3 else None


def card(pid, c, defs, drawn, deaths, style):
    seen, d = c["lastSeen"], drawn.get(pid, {})
    if deaths:
        fate = f"Died on day {deaths[-1]['day']:g}" + (f": {deaths[-1]['text']}" if deaths[-1]["source"] in ("letter", "tale") else "") if deaths[-1]["source"] != "saves" else f"Died between day {deaths[-1]['from']:g} and {deaths[-1]['until']:g}"
    fate = fate if deaths and c["fate"] == "dead" else {"dead": "Dead", "alive in the last save": "Alive in the last save"}.get(c["fate"], "Gone, no body in the save")
    wear = []
    for a in c["look"].get("apparel", []) + c["look"].get("weapon", []):
        rgb = dye(a.get("color")) or d.get("colours", {}).get(a["def"])
        of = f", {words(defs, a['stuff'])}" if a["stuff"] else ""
        wear.append(f'<span>{f"<i class=dye style=background:{rgb}></i>" if rgb else "<i class=dye></i>"}{esc(words(defs, a["def"]))}<small>{esc(of)}{", " + a["quality"].lower() if a["quality"] else ""}</small></span>')
    gone = [f"{m['what']} « {m['def']} »" + (" (hidden by the hat)" if m.get("hidden") else "") for m in d.get("missing", [])]
    pic = (f'<img class="p" data-id="{pid}" src="last-seen/{style}/{pid}.png" alt="{esc(c["name"])}">' if d.get("drawn") else "") + \
        (f'<img class="w" src="last-seen/rimworld/{pid}-weapon.png" alt="">' if d.get("weapon") else "")
    when = f"Last seen on day {seen['day']:g}" if seen["alive"] else f"Already dead in the first save left (day {seen['day']:g}): the body as it was"
    return f"""<div class="card"><div class="pic">{pic}</div><div class="body"><b>{esc(c['name'])}{' ✝' if c['fate'] == 'dead' else ''}</b>
<p class="soft">{when}</p><p>{esc(fate)}</p><div class="wear">{''.join(wear) or '<small>Nothing worn</small>'}</div>
{f'<p><small>Not in the picture: {esc(", ".join(gone))}</small></p>' if gone else ''}</div></div>"""


def main(folder):
    t, seen = (json.load(open(os.path.join(folder, f))) for f in ("timeline.json", "lastseen.json"))
    at = os.path.join(folder, "last-seen")
    styles = [s for s in STYLES if os.path.isdir(os.path.join(at, s))]
    drawn = json.load(open(os.path.join(at, "rimworld", "drawn.json")))
    shown = merged([e for e in t["events"] if e["mark"] > 1])
    deaths = defaultdict(list)
    for e in t["events"]:
        if e["kind"] == "death" and e["ids"]:
            deaths[e["ids"][0]].append(e)
    people = sorted(seen["colonists"].items(), key=lambda p: (p[1]["fate"] == "dead", not p[1]["lastSeen"]["alive"], p[1]["name"].lower()))
    gifts = defaultdict(int)
    for e in t["events"]:
        if e.get("by"):
            gifts[e["by"].lower()] += 1
    alive = sum(c["fate"] == "alive in the last save" for _, c in people)
    items = "".join(f'<li class="m{e["mark"]}"><small>{"day " + format(e["day"], "g") if e["source"] != "saves" else "by " + format(e["day"], "g")}</small><span>{ICON.get(e["kind"], "·")}</span>'
                    f'<span>{esc(e["text"])}{f"<small> sent by {esc(e["by"])}</small>" if e.get("by") else ""}</span></li>' for e in shown)
    covered = ", ".join(f"{a:g} to {b:g}" for a, b in t["covered"])
    page = f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>{esc(t['colony'])}</title><style>{CSS}</style><main>
<h1>{esc(t['colony'] or t['run'])}</h1><p class="soft">{t['run'][:10]}, RimWorld {', '.join(sorted({v[:3] for v in seen['versions']}))}. {t['days']:g} days, {len(people)} colonists, {sum(c['fate'] == 'dead' for _, c in people)} dead, {alive} alive in the last save.</p>
<h2>Timeline</h2><div class="box" id="chart">{chart(t, shown)}<div id="tip"></div></div>
<p><small>Shaded: days whose letters the game no longer kept (it keeps the last 200). Letters left: days {covered}. Read from {len(t['saves'])} save(s).</small></p>
<h2>What mattered</h2><div class="box"><ol>{items}</ol></div>
{f'<p><small>Most purchases in the letters left: {esc(", ".join(f"{n} {k}" for n, k in sorted(gifts.items(), key=lambda g: -g[1])[:5]))}.</small></p>' if gifts else ''}
<h2>Last seen</h2><p>{''.join(f'<button data-s="{s}" class="{"on" if s == styles[0] else ""}">{STYLES[s]}</button>' for s in styles) if len(styles) > 1 else ''}</p>
<div class="cards">{''.join(card(p, c, seen['defs'], drawn, deaths[p], styles[0]) for p, c in people)}</div></main><script>{JS}</script></html>"""
    open(os.path.join(folder, "recap.html"), "w").write(page)
    print(f"{t['run']}: {len(shown)} events shown of {len(t['events'])}, {len(people)} colonists")


if __name__ == "__main__":
    for f in sys.argv[1:]:
        main(f)
