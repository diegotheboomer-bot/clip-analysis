"""One small file with a whole analysed match for the club app: build_app_match.py match.json WATCH_DIR OUT.json

match.json = merged halves from build_data.py, WATCH_DIR = the published watch folder (summary.json, media.json, c/hN_KKK.json).
Everything is turned so that team A attacks to the right in both halves. The player labels are tracking slots, not fixed people,
so the team shape is measured on roles (who stands where in each picture), not on labels."""
import json, sys
from pathlib import Path
import numpy as np
from scipy.optimize import linear_sum_assignment

D = json.load(open(sys.argv[1])); W = Path(sys.argv[2]); M = json.load(open(W / "media.json")); S = json.load(open(W / "summary.json"))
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

# ---- heat map, distance and top speed per label
heat = {p: np.zeros((GY, GX)) for p in ids}; run = {p: 0. for p in ids}; top = {}
for p in ids:
    P = np.array([[f, *pos[f][p]] for f in frames if p in pos[f]]); seen = P[P[:, 3] == 0] if not p.startswith("GK") else P
    np.add.at(heat[p], (np.clip(((seen[:, 2] / Wd + .5) * GY).astype(int), 0, GY - 1), np.clip(((seen[:, 1] / L + .5) * GX).astype(int), 0, GX - 1)), 1)
    n = 10                # speed over 1 second
    f, x, y = P[:, 0], P[:, 1], P[:, 2]; ok = (f[n:] - f[:-n] == n * STEP) & (P[n:, 3] == 0) & (P[:-n, 3] == 0) & ((f[n:] >= HALF[1][0]) == (f[:-n] >= HALF[1][0]))
    v = np.hypot(x[n:] - x[:-n], y[n:] - y[:-n])[ok]; v = v[v < MAX_V]; run[p] = D["stats"].get(p.replace("GK", "GK "), {}).get("km", 0); top[p] = round(float(np.percentile(v, 99.9)) * 3.6, 1) if len(v) else 0
peak = max(h.max() for h in heat.values())
code = "0123456789abcdefghijklmnopqrstuvwxyz"; pack = lambda h: "".join(code[int(v) // 36] + code[int(v) % 36] for v in np.round(h.ravel() / peak * 1295))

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
    for w, who in ((1, t), (0, "B" if t == "A" else "A")):
        F = [[pos[f][p][:2] for p in pos[f] if team(p) == t and p[:2] != "GK"] for f in frames[::5] if own.get(f) == who]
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
    if e["type"] == "shot": s = TURN[half(e["frame"])]; ev.append([e["frame"], "shot", pid(e["player"]), "", round(e["dist"]), *(round(v * s, 1) for v in e["kick_xy"]), *([None] * 2)])
    if e["type"] in ("pass", "intercepted"):
        s = TURN[half(e["frame"])]; a, b = ([round(v * s, 1) for v in e[k]] for k in ("from_xy", "to_xy")); f, t = pid(e["from_player"]), pid(e["to_player"])
        ev.append([e["frame"], "pass", f, t, round(e["metres"]), *a, *b] if e["type"] == "pass" else [e["arrive"], "won", t, f, round(e["metres"]), *b, *a])
ev.sort(key=lambda e: e[0])
N = D["frames"]; SEG = 60 * 30; strip = []
for a in range(0, N, SEG // 15):                  # one mark per 4 seconds
    q = [own.get(f) for f in frames[a // STEP:(a + SEG // 15) // STEP]]; na, nb = q.count("A"), q.count("B"); strip.append("A" if na > nb else "B" if nb > na else "-")
third = np.zeros(3)
for f, b in D["ball"].items():
    if not b[2]: third[min(2, max(0, int((b[0] * TURN[half(int(f))] / L + .5) * 3)))] += 1

# ---- the clearest moments of every player: a big box, inside the follow picture, nobody else on top of it
look = {p: [] for p in ids}
for h in (0, 1):
    for k, start in enumerate(M["starts"][f"h{h + 1}"]):
        c = json.load(open(W / "c" / f"h{h + 1}_{k:03d}.json")); path = np.array(c["path"]).reshape(-1, 3)
        for off, row in list(zip(c["bf"], c["b"]))[::15]:
            r = np.array(row).reshape(-1, 6); x0, y0, w = path[min(off, len(path) - 1)]
            for i, q in enumerate(r):
                if q[5] or q[0] >= len(S["slots"]) or S["slots"][q[0]] == "REF": continue
                if not (x0 + w * .06 < q[1] and q[3] < x0 + w * .94 and y0 + 4 < q[2] and q[4] < y0 + w * 9 / 16 - 6): continue
                o = np.delete(r, i, 0); hit = (np.minimum(o[:, 3], q[3] + 6) > np.maximum(o[:, 1], q[1] - 6)) & (np.minimum(o[:, 4], q[4]) > np.maximum(o[:, 2], q[2]))
                if not hit.any(): look[pid(S["slots"][q[0]])].append((float((q[4] - q[2]) / w), HALF[h][0] + c["f0"] + off))
views = {}
for p, l in look.items():
    out = []
    for s, f in sorted(l, reverse=True):
        if all(abs(f - g) > 60 * FPS for g in out): out.append(int(f))
        if len(out) == 5: break
    views[p] = out
st = lambda p: D["stats"].get(p.replace("GK", "GK "), {})
json.dump({"fps": FPS, "size": [L, Wd], "slots": [pid(p) for p in S["slots"]], "halves": HALF, "turn": TURN, "starts": M["starts"], "grid": [GX, GY], "strip": "".join(strip), "strip_s": SEG / 15 / FPS, "third": (third / third.sum()).round(3).tolist(),
           "share": D["share"], "shape": shape, "events": ev, "views": views, "heat": {p: pack(h) for p, h in heat.items()},
           "players": {p: {"m": round(run[p] * 1000), "t": top[p], "ball": st(p).get("poss_s", 0)} for p in ids}}, open(sys.argv[3], "w"), separators=(",", ":"))
print("events", len(ev), "thirds", third / third.sum(), "bytes", Path(sys.argv[3]).stat().st_size); print({p: (run[p], top[p], views[p][:2]) for p in ids})
