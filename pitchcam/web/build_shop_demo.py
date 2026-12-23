"""Makes app/shop/demo.json (boxes, pitch positions, speeds, passes for the shop page) from the match page's data. Run in pitchcam/web."""
import json
M = json.load(open('match/match.json')); B = json.load(open('match/boxes.json')); P = json.load(open('match/follow.path.json'))
fps, step = M['fps'], M['step']; keys = sorted(map(int, M['positions'])); pos = {k: {r[0]: r for r in M['positions'][str(k)]} for k in keys}
half = round(.5 * fps / step) * step
def speed(p, k):          # km/h over one second, only where the player was really seen at both ends
    a, b = pos.get(k - half, {}).get(p), pos.get(k + half, {}).get(p)
    return 0 if not a or not b or a[3] or b[3] else ((a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2) ** .5 / (2 * half / fps) * 3.6
poss, dist, share, top, out = M['possession'], 0, {'A': 0, 'B': 0}, 0, []
total = sum(s['km'] for p, s in M['stats'].items() if p != 'REF') * 1000
raw = [sum(speed(p, k) for p in pos[k] if p != 'REF') for k in keys]; cum = 0
for k, r in zip(keys, raw):
    cum += r; own = poss.get(str(k)); share[own] = share.get(own, 0) + 1
    x, y, w, h = P[min(k, len(P) - 1)]; near = str(k if str(k) in B['frames'] and k % 2 == 0 else k + 1); boxes = []
    for q in B['frames'].get(near, []):
        b = [(q[1] - x) / w, (q[2] - y) / h, (q[3] - x) / w, (q[4] - y) / h]
        if q[0] == 'REF' or q[5] or b[2] < 0 or b[0] > 1 or b[3] < 0 or b[1] > 1: continue
        boxes.append([q[0]] + [round(v * 9999) for v in b])
    sp = {p: speed(p, k) for p in pos[k] if p != 'REF'}; top = max([top] + list(sp.values()))
    ball = M['ball'].get(str(k))
    out.append(dict(b=boxes, p=[[p, round(r_[1], 1), round(r_[2], 1), round(sp[p])] for p, r_ in pos[k].items() if p != 'REF'], ball=ball and [round(ball[0], 1), round(ball[1], 1)],
                    a=round(100 * share['A'] / max(1, share['A'] + share['B'])), d=round(total * cum / sum(raw)), t=round(top, 1)))
# who has the ball: the last player to touch it, until it leaves his feet
own = [[a[0], a[1], p] for p, fs in M['touches'].items() for a in fs]; own.sort()
ps = [dict(f=e['arrive'], s=e['frame'], a=e['from_xy'], b=e['to_xy'], p=e['from_player'], q=e['to_player'], m=round(e['metres'])) for e in M['events'] if e['type'] == 'pass']
ev = [[e['frame'], 'Pass', e['from_player'], e['to_player'], round(e['metres'])] for e in M['events'] if e['type'] == 'pass'] \
   + [[e['arrive'], 'Interception', e['to_player'], e['from_player'], 0] for e in M['events'] if e['type'] == 'intercepted'] \
   + [[e['start'], 'Tackle won', e['player'], '', 0] for e in M['events'] if e['type'] == 'contested' and e['kind'] == 'tackle' and e['won']]
best = {}
for k in keys:
    for p in pos[k]: best[p] = max(best.get(p, 0), speed(p, k))
players = {p: dict(m=round(s['km'] * 1000), t=round(best.get(p, 0), 1), done=s['completed'], got=s['received'], won=s['won'], ball=s['poss_s']) for p, s in M['stats'].items() if p != 'REF'}
cuts = [e['arrive'] for e in M['events'] if e['type'] == 'intercepted']
json.dump(dict(fps=fps, step=step, first=keys[0], size=[M['length'], M['width']], touch=own, passes=ps, cuts=cuts, events=sorted(ev), players=players, frames=out), open('app/shop/demo.json', 'w'), separators=(',', ':'))
print(len(out), 'steps, passes', len(ps), 'final', out[-1]['a'], out[-1]['d'], out[-1]['t'], own)
