"""One small file with a whole analysed match for the club app: build_app_match.py match.json WATCH_DIR WHO.json OUT.json

match.json = merged halves from build_data.py, WATCH_DIR = the published watch folder (summary.json, media.json, c/hN_KKK.json).
WHO.json = who each tracking slot is at each moment, from pitchcam/whoiswho.py: {slot: [[first frame, last frame, shirt number], ...]}.
Everything is turned so that team A attacks to the right in both halves. A tracking slot is not a fixed person, so everything about
one player is added up over the moments the shirt number is known, wherever the slots went; the rest stays with the team only.
The team shape is measured on roles (who stands where in each picture)."""
import json, sys
from pathlib import Path
import numpy as np
from scipy.optimize import linear_sum_assignment

D = json.load(open(sys.argv[1])); W = Path(sys.argv[2]); M = json.load(open(W / "media.json")); S = json.load(open(W / "summary.json")); WHO = json.load(open(sys.argv[3]))
FPS, STEP, L, Wd = D["fps"], D["step"], D["length"], D["width"]
HALF = D["halves"]; TURN = [h["a_attacks"] for h in S["per_half"]]
GX, GY = 36, 24           # heat map cells
MAX_V = 9.5               # m/s; anything faster is a label jumping to another player, not a run
half = lambda f: int(f >= HALF[1][0])
pid = lambda p: p.replace("GK ", "GK")
frames = sorted(map(int, D["positions"])); pos = {f: {pid(r[0]): (r[1] * TURN[half(f)], r[2] * TURN[half(f)], r[3]) for r in D["positions"][str(f)] if r[0] != "REF"} for f in frames}
own = {int(f): v for f, v in D["possession"].items()}
ids = [pid(p) for p in S["slots"] if p != "REF"]
team = lambda p: p[-1] if p.startswith("GK") else p[0]

def who(p, f):            # the shirt number behind a slot at a frame: "A40", or "A?3" when it is not known
    if p.startswith("GK"): return p
    for a, b, n in WHO.get(p, []):
        if a <= f <= b: return team(p) + str(n)
    return f"{team(p)}?{p[1:]}"

# ---- one player at a time: heat map, distance, speeds, fast runs, five-minute parts
BIN = 5 * 60 * FPS; RUN, FAST = 4., 5.5            # m/s
for p in WHO: WHO[p] = [s for s in WHO[p] if sum(b - a for q in WHO if q[0] == p[0] for a, b, n in WHO[q] if n == s[2]) > 60 * FPS]      # under a minute in total: more likely a misreading
people = [p for p in ids if p.startswith("GK")] + sorted({who(p, a) for p in WHO for a, _, _ in WHO[p]}, key=lambda q: (q[0], int(q[1:])))
heat = {p: np.zeros((GY, GX)) for p in people + ["A?", "B?"]}; P0 = {p: dict(sec=0., m=0., zone=np.zeros(4), runs=[], part=np.zeros((2, int(np.ceil(D["frames"] / BIN))))) for p in heat}
for p in ids:
    Q = np.array([[f, *pos[f][p]] for f in frames if p in pos[f]]); f = Q[:, 0]
    cuts = [[a, b, team(p) + str(n)] for a, b, n in WHO.get(p, [])] if not p.startswith("GK") else [[0, HALF[0][1] - 1, p], [HALF[1][0], D["frames"], p]]
    free, last = [], 0
    for a, b, q in cuts: free += [[last, a - 1, team(p) + "?"]] if a > last else []; last = b + 1
    if last < D["frames"]: free.append([last, D["frames"], team(p) + "?"])
    for a, b, q in cuts + free:
        r = Q[(f >= a) & (f <= b)]
        if len(r) < 12: continue
        o = P0[q]; o["sec"] += len(r) * STEP / FPS; s = r if p.startswith("GK") else r[r[:, 3] == 0]
        np.add.at(heat[q], (np.clip(((s[:, 2] / Wd + .5) * GY).astype(int), 0, GY - 1), np.clip(((s[:, 1] / L + .5) * GX).astype(int), 0, GX - 1)), 1)
        k = np.ones(7) / 7; pad = lambda v: np.convolve(np.pad(v, 3, mode="edge"), k, "valid"); x, y = pad(r[:, 1]), pad(r[:, 2]); n = 10      # evened out over 0.7 s, measured over 1 s
        ok = (r[n:, 0] - r[:-n, 0] == n * STEP) & ((r[n:, 0] >= HALF[1][0]) == (r[:-n, 0] >= HALF[1][0])); v = np.hypot(x[n:] - x[:-n], y[n:] - y[:-n]); fine = ok & (v < MAX_V)
        o["m"] += v[fine].sum() / n; i = np.minimum(r[:-n, 0] // BIN, o["part"].shape[1] - 1).astype(int); np.add.at(o["part"][0], i[fine], v[fine] / n); np.add.at(o["part"][1], i[fine], 1 / n)
        o["zone"] += np.histogram(v[fine], [0, 2, RUN, FAST, 99])[0] / n
        seen = np.convolve(r[:, 3], np.ones(n + 1), "valid") == 0; quick = np.r_[0, (fine & seen & (v > FAST)).astype(int), 0]; up, down = np.flatnonzero(np.diff(quick) == 1), np.flatnonzero(np.diff(quick) == -1)
        for u, d in zip(up, down):              # at least a second long; an impossible speed right next to it means the slot jumped to somebody else
            if d - u >= 10 and v[max(0, u - n):d + n].max() < 8.6: e = min(d + n - 1, len(r) - 1); o["runs"].append([int(r[u, 0]), *(round(float(z), 1) for z in (x[u], y[u], x[e], y[e])), round(float(np.median(np.sort(v[u:d])[-10:])) * 3.6, 1)])
peak = max(h.max() for p, h in heat.items() if "?" not in p)
code = "0123456789abcdefghijklmnopqrstuvwxyz"; pack = lambda h: "".join(code[int(v) // 36] + code[int(v) % 36] for v in np.round(np.minimum(1, h.ravel() / peak) * 1295))
touch = {p: 0. for p in P0}
for p, l in D["touches"].items():
    for a, b in l: q = who(pid(p), (a + b) // 2) if p != "REF" else ""; q = q[:2] if "?" in q else q; touch[q] = touch.get(q, 0) + (b - a + STEP) / FPS

# ---- team shape by role, with and without the ball
def lines(x):             # split the ten outfield roles into 3 lines, or 4 when that halves the error; at least 2 in each
    x = np.sort(x); best = {}
    def cost(a, b): return ((x[a:b] - x[a:b].mean()) ** 2).sum()
    for i in range(2, 7):
        for j in range(i + 2, 9):
            best[3] = min(best.get(3, (1e9,)), (cost(0, i) + cost(i, j) + cost(j, 10), i, j))
            for k in range(j + 2, 9): best[4] = min(best.get(4, (1e9,)), (cost(0, i) + cost(i, j) + cost(j, k) + cost(k, 10), i, j, k))
    b = best[4] if best[4][0] < best[3][0] / 2 else best[3]; return [int(v) for v in np.diff([0, *b[1:], 10])]
shape = {}
for t in "AB":
    for w, has in ((1, t), (0, "B" if t == "A" else "A")):
        F = [[pos[f][p][:2] for p in pos[f] if team(p) == t and p[:2] != "GK"] for f in frames[::5] if own.get(f) == has]
        F = np.array([q for q in F if len(q) == 10], float); c = F.mean(1, keepdims=True); R = F - c
        order = np.argsort(R[:, :, 0], axis=1); role = np.take_along_axis(R, order[:, :, None], 1).mean(0)
        for _ in range(12):
            A = np.array([linear_sum_assignment(((role[:, None] - q[None]) ** 2).sum(-1))[1] for q in R]); role = np.take_along_axis(R, A[:, :, None], 1).mean(0)
        role = role + np.median(c, axis=0); s = 1 if t == "A" else -1; q = role[np.argsort(role[:, 0] * s)]
        l = lines(q[:, 0] * s); ln, wd = np.ptp(F[:, :, 0], 1), np.ptp(F[:, :, 1], 1); back = np.sort(F[:, :, 0] * s, 1)[:, 1] + L / 2
        shape[t + str(w)] = {"pos": q.round(1).tolist(), "lines": l, "len": round(float(np.median(ln))), "wid": round(float(np.median(wd))), "back": round(float(np.median(back))), "n": len(F)}
        print(t, "with" if w else "without", "ball", l, {k: v for k, v in shape[t + str(w)].items() if k != "pos"})

# ---- events, possession over time, ball by thirds
ev = []
for e in D["events"]:
    if e["type"] == "shot": s = TURN[half(e["frame"])]; ev.append([e["frame"], "shot", who(pid(e["player"]), e["frame"]), "", round(e["dist"]), *(round(v * s, 1) for v in e["kick_xy"]), *([None] * 2)])
    if e["type"] in ("pass", "intercepted"):
        s = TURN[half(e["frame"])]; a, b = ([round(v * s, 1) for v in e[k]] for k in ("from_xy", "to_xy")); g, r = who(pid(e["from_player"]), e["frame"]), who(pid(e["to_player"]), e["arrive"])
        ev.append([e["frame"], "pass", g, r, round(e["metres"]), *a, *b] if e["type"] == "pass" else [e["arrive"], "won", r, g, round(e["metres"]), *b, *a])
ev.sort(key=lambda e: e[0])
N = D["frames"]; SEG = 60 * 30; strip = []
for a in range(0, N, SEG // 15):                  # one mark per 4 seconds
    q = [own.get(f) for f in frames[a // STEP:(a + SEG // 15) // STEP]]; na, nb = q.count("A"), q.count("B"); strip.append("A" if na > nb else "B" if nb > na else "-")
third = np.zeros(3)
for f, b in D["ball"].items():
    if not b[2]: third[min(2, max(0, int((b[0] * TURN[half(int(f))] / L + .5) * 3)))] += 1

# ---- spells: one team keeps the ball. It ends when the other team has it, or after 3 s of nobody (touches under 0.3 s do not count)
def join(l):
    out = []
    for a, b, t in l:
        if out and out[-1][2] == t and a - out[-1][1] <= 3 * FPS and half(out[-1][1]) == half(a): out[-1][1] = b
        else: out.append([a, b, t])
    return out
spells = join([s for s in join([f, f, own[f]] for f in sorted(own) if own[f] in "AB") if s[1] - s[0] >= .3 * FPS])
zones = {t: [0, 0, 0] for t in "AB"}             # who has the ball in each third, team A attacking to the right
for f, t in own.items():
    if t in "AB" and str(f) in D["ball"]: zones[t][min(2, max(0, int((D["ball"][str(f)][0] * TURN[half(f)] / L + .5) * 3)))] += 1

# ---- the clearest moments of every player: a big box, inside the follow picture, nobody else on top of it
look = {p: [] for p in people}
for h in (0, 1):
    for k, start in enumerate(M["starts"][f"h{h + 1}"]):
        c = json.load(open(W / "c" / f"h{h + 1}_{k:03d}.json")); path = np.array(c["path"]).reshape(-1, 3)
        for off, row in list(zip(c["bf"], c["b"]))[::15]:
            r = np.array(row).reshape(-1, 6); x0, y0, w = path[min(off, len(path) - 1)]
            for i, q in enumerate(r):
                if q[5] or q[0] >= len(S["slots"]) or S["slots"][q[0]] == "REF": continue
                if not (x0 + w * .06 < q[1] and q[3] < x0 + w * .94 and y0 + 4 < q[2] and q[4] < y0 + w * 9 / 16 - 6): continue
                o = np.delete(r, i, 0); hit = (np.minimum(o[:, 3], q[3] + 6) > np.maximum(o[:, 1], q[1] - 6)) & (np.minimum(o[:, 4], q[4]) > np.maximum(o[:, 2], q[2]))
                name = who(pid(S["slots"][q[0]]), HALF[h][0] + c["f0"] + off)
                if name in look and not hit.any(): look[name].append((float((q[4] - q[2]) / w), HALF[h][0] + c["f0"] + off))
views = {}
for p, l in look.items():
    out = []
    for s, f in sorted(l, reverse=True):
        if all(abs(f - g) > 60 * FPS for g in out): out.append(int(f))
        if len(out) == 5: break
    views[p] = out
slot = [pid(p) for p in S["slots"]]
one = lambda p: {"sec": round(P0[p]["sec"]), "m": round(P0[p]["m"]), "ball": round(touch.get(p, 0), 1), "zone": P0[p]["zone"].round().astype(int).tolist(), "runs": sorted(P0[p]["runs"]), "part": P0[p]["part"].round().astype(int).tolist()}
json.dump({"fps": FPS, "size": [L, Wd], "slots": slot, "who": [[v for a, b, n in WHO.get(p, []) for v in (a, b, team(p) + str(n))] for p in slot], "halves": HALF, "turn": TURN, "starts": M["starts"], "grid": [GX, GY], "strip": "".join(strip), "strip_s": SEG / 15 / FPS, "third": (third / third.sum()).round(3).tolist(),
           "share": D["share"], "spells": [v for s in spells for v in s], "zones": zones, "shape": shape, "events": ev, "views": views, "heat": {p: pack(h) for p, h in heat.items()}, "part_s": BIN / FPS, "players": {p: one(p) for p in people}, "rest": {t: one(t + "?") for t in "AB"}, "kit": json.load(open(sys.argv[4])).get("kit") if Path(sys.argv[4]).exists() else None}, open(sys.argv[4], "w"), separators=(",", ":"))
print("events", len(ev), "thirds", third / third.sum(), "bytes", Path(sys.argv[4]).stat().st_size)
for p in people: o = one(p); print(p, o["sec"] // 60, "min", o["m"], "m", round(o["m"] / max(1, o["sec"]) * 60), "m/min", "ball", o["ball"], "zones", o["zone"], "fast runs", len(o["runs"]), "top", max([r[5] for r in o["runs"]], default=0), "views", len(views[p]))
