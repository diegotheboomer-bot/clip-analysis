"""Ball tracking: turn the ball detector's per-frame candidates into one ball path.

Why: on its own the detector picks the wrong box about half the time (socks, spots, heads) and misses the ball
in some frames. A real ball moves smoothly and only changes direction when it is kicked or touched, so the best
chain of candidates through time is much more reliable than any single frame.

Method: Viterbi search for the highest-scoring chain of candidates. A chain scores:
  + reward for each candidate (log of confidence over CONF0: candidates the detector is unsure about cost points)
  - a small cost for skipped frames (ball hidden for a moment), and a ban on jumps faster than JUMP px per step
  - a cost for changing velocity (acceleration), capped at A_CAP so a real kick is cheap but a random hop is not
  - a big flat cost for a "break" (the ball left the picture and comes back somewhere else)
Short gaps in the chosen chain are filled in along a straight line and flagged as estimated.

Positions are panorama pixels, in steps of whatever frame spacing the detections were made at.

Usage:  python3 balltrack.py detections.json ball_key.json      (scores against a hand-made answer key)
"""
import json
import math
import sys

CONF0 = 0.15        # candidates below this confidence lose points (the detector is guessing)
MIN_CONF = 0.05     # candidates below this are not considered at all
PER_FRAME = 8       # strongest candidates kept per frame
JUMP = 170.0        # px per step: the fastest the ball can plausibly move (a hard kick is ~80 px per 0.1 s here)
GAP_MAX = 8         # steps the ball may stay hidden before the chain must "break"
GAP_COST = 0.3      # per hidden step
DIST_COST = 0.004   # per px of travel, so near candidates beat far ones when all else is equal
A_SCALE = 60.0      # px/step of velocity change that costs one point
A_CAP = 150.0       # velocity changes above this (kicks, deflections) stop costing more
BREAK_COST = 3.0    # ball gone and found again elsewhere
FILL_MAX = 4        # longest hidden stretch (steps) filled by interpolation
STATIC_R = 10       # px: candidates this close, in different frames, count as "the same spot"
STATIC_FRAC = 0.12  # a spot that has a candidate in more than this share of frames is a fixed object, not the ball


def _dedupe(ds, radius=12):
    out = []
    for d in sorted(ds, key=lambda d: -d[4]):
        if d[4] >= MIN_CONF and all(math.hypot(d[0] - o[0], d[1] - o[1]) > radius for o in out):
            out.append(d)
        if len(out) >= PER_FRAME:
            break
    return out


def remove_static(dets, radius=STATIC_R, frac=STATIC_FRAC):
    """Drop candidates sitting in a spot that keeps getting detections: a penalty spot, a post base, a cone.
    The detector fires on these in nearly every frame, and a motionless 'ball' would otherwise outscore the real
    one. A real ball rarely stays within a few pixels for more than a few seconds. (On a full match, apply this
    per window of about a minute, so a ball resting at a kick-off isn't mistaken for a fixed spot for long.)"""
    frames = sorted(dets, key=int)
    cells = {}
    for f in frames:
        seen = set()
        for d in dets[f]:
            if d[4] >= MIN_CONF:
                c = (int(d[0] // radius), int(d[1] // radius))
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        seen.add((c[0] + dx, c[1] + dy))
        for c in seen:
            cells[c] = cells.get(c, 0) + 1
    limit = frac * len(frames)
    return {f: [d for d in dets[f] if cells.get((int(d[0] // radius), int(d[1] // radius)), 0) <= limit] for f in frames}


def track(dets, step=3):
    """dets: {frame: [[x, y, w, h, conf], ...]} on frames `step` apart. Returns {frame: (x, y, conf, estimated)}."""
    dets = remove_static({str(f): v for f, v in dets.items()})
    frames = sorted(int(f) for f in dets)
    nodes = []   # (frame index, frame number, x, y, conf)
    for ti, f in enumerate(frames):
        for d in _dedupe(dets[str(f)]):
            nodes.append((ti, f, d[0], d[1], d[4]))
    if not nodes:
        return {}
    by_t = {}
    for n, nd in enumerate(nodes):
        by_t.setdefault(nd[0], []).append(n)
    reward = [math.log(nd[4] / CONF0) for nd in nodes]

    # candidate links i -> j: close in time (and not faster than JUMP), or a break to a strong candidate later
    out_edges = [[] for _ in nodes]
    for i, a in enumerate(nodes):
        for g in range(1, GAP_MAX + 1):
            for j in by_t.get(a[0] + g, []):
                b = nodes[j]
                d = math.hypot(b[2] - a[2], b[3] - a[3])
                if d <= JUMP * g:
                    out_edges[i].append((j, g, -GAP_COST * (g - 1) - DIST_COST * d, False))
        for g in range(GAP_MAX + 1, GAP_MAX + 25):
            for j in sorted(by_t.get(a[0] + g, []), key=lambda j: -nodes[j][4])[:3]:
                out_edges[i].append((j, g, -BREAK_COST, True))

    # best[(i, j)] = best score of a chain ending with the link i -> j
    best, back = {}, {}
    order = sorted(range(len(nodes)), key=lambda n: nodes[n][0])
    incoming = {}   # j -> list of (i, j) already scored, for the next step
    for i in order:
        for j, g, cost, brk in out_edges[i]:
            base = reward[j] + cost
            s, prev = reward[i] + base, None            # chain starts at i
            for h, g0, brk0 in incoming.get(i, []):
                if brk0 or brk:
                    acc = 0.0
                else:
                    a, b, c = nodes[h], nodes[i], nodes[j]
                    v1 = ((b[2] - a[2]) / g0, (b[3] - a[3]) / g0); v2 = ((c[2] - b[2]) / g, (c[3] - b[3]) / g)
                    acc = min(math.hypot(v2[0] - v1[0], v2[1] - v1[1]), A_CAP) / A_SCALE
                cand = best[(h, i)] + base - acc
                if cand > s:
                    s, prev = cand, (h, i)
            best[(i, j)] = s; back[(i, j)] = prev
            incoming.setdefault(j, []).append((i, g, brk))
    if not best:
        top = max(range(len(nodes)), key=lambda n: reward[n])
        chain = [top]
    else:
        edge = max(best, key=best.get)
        chain = [edge[1], edge[0]]
        while back[edge] is not None:
            edge = back[edge]; chain.append(edge[0])
        chain.reverse()

    result = {}
    for n in chain:
        t, f, x, y, c = nodes[n]
        result[f] = (x, y, c, False)
    chosen = sorted(result)
    for a, b in zip(chosen, chosen[1:]):   # fill short gaps in a straight line, flagged as estimated
        steps = round((b - a) / step)
        if 1 < steps <= FILL_MAX + 1:
            (x0, y0, c0, _), (x1, y1, c1, _) = result[a], result[b]
            for k in range(1, steps):
                u = k / steps
                result[a + k * step] = (x0 + (x1 - x0) * u, y0 + (y1 - y0) * u, min(c0, c1), True)
    return result


def score(path, dets, key, radius=15):
    """Compare a tracked path with a hand-made key {frame: [x, y] or None}. Also scores the plain per-frame baseline."""
    vis = [f for f in key if key[f]]
    nul = [f for f in key if not key[f]]
    obs = [f for f in vis if f in path and not path[f][3] and math.hypot(path[f][0] - key[f][0], path[f][1] - key[f][1]) <= radius]
    est = [f for f in vis if f in path and path[f][3] and math.hypot(path[f][0] - key[f][0], path[f][1] - key[f][1]) <= radius]
    wrong = [f for f in vis if f in path and math.hypot(path[f][0] - key[f][0], path[f][1] - key[f][1]) > radius]
    errs = [math.hypot(path[f][0] - key[f][0], path[f][1] - key[f][1]) for f in obs + est]
    top1 = sum(1 for f in vis if (d := _dedupe(dets[str(f)])) and d[0][4] >= 0.3 and math.hypot(d[0][0] - key[f][0], d[0][1] - key[f][1]) <= radius)
    return {"ball frames": len(vis), "found (detected)": len(obs), "found (filled in)": len(est), "wrong place": len(wrong),
            "no output": len(vis) - len(obs) - len(est) - len(wrong), "not-visible frames given a ball": sum(1 for f in nul if f in path),
            "not-visible frames": len(nul), "median error px": round(sorted(errs)[len(errs) // 2], 1) if errs else None,
            "baseline: confident top box correct": top1}


if __name__ == "__main__":
    dets = json.load(open(sys.argv[1]))
    key = {f["frame"]: f["ball"] for f in json.load(open(sys.argv[2]))["frames"]}
    path = track(dets)
    for k, v in score(path, dets, key).items():
        print(f"  {k:40s} {v}")
