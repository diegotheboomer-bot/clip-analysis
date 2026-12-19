"""Steadier player boxes for the match page, from the per-piece overlay files that build_chunks.py writes.

Two problems seen on the 11 Dec match (checked on the frames, 19 Dec):
1. Seen boxes shake: they are raw detector boxes, which jitter a few % of the player's height every sample.
   -> each slot's seen boxes are averaged with their neighbours (+-4 frames, centred, so no lag).
2. Guessed boxes (player not detected) drift: the guess is momentum only. On the frames, the player is often still
   plainly visible (the detector just missed them, e.g. a keeper standing in goal), or hidden behind someone while
   the guess slides off onto empty grass.
   -> the player is followed in the picture itself: the look of their last seen box is searched for frame by frame
   forwards, and the look of their next seen box backwards. Where both agree the box is real (drawn solid). Where
   the player can't be found, they must be hidden, and a hidden player is behind whoever is in front of them: a
   guess that sits on open grass is moved behind the nearest player in front.

Usage: python3 pitchcam/gapfill.py h1.mp4 chunks_h1 -o chunks_h1_fixed [--test]
--test hides stretches of real sightings and compares the fill with the detector boxes (no answer key needed).
"""
import argparse
import glob
import json
import shutil
from pathlib import Path

import cv2
import numpy as np

import pitchmap

SMOOTH_W = (1, 2, 3, 2, 1)   # weights over neighbouring seen samples (samples are 2 frames apart: +-4 frames)
MAX_SPAN = 150         # frames: longer gaps keep the old guess (5 s; the frame buffer holds this many frames)
ANCHOR_GAP = 6         # frames: a seen box this close to a gap is its start/end
MIN_H = 18             # px: players smaller than this are too few pixels to follow in the picture
MATCH_OK = 0.6         # template match score (normalised correlation) that counts as "found"
MATCH_SOLID = 0.72     # a one-sided find this good is drawn solid; otherwise both directions must agree
LOST_AFTER = 3         # frames in a row not found -> stop following in that direction
FPS = 30.0             # the match video's frame rate (only sets the smoother's time step)
VMAX = 0.2             # box heights per frame: a person 1.8 m tall at 30 fps -> ~11 m/s, faster than a sprint
STICK_MIN = 20         # frames: shorter gaps keep the straight guess (in the hide-and-compare test, 16-frame gaps
                       # got worse with the behind-someone rule: there the player is usually still in view)
COVER_MIN = 0.25       # share of a hidden box that someone in front must cover


def load(folder):
    chunks = [json.loads(Path(f).read_text()) for f in sorted(glob.glob(f"{folder}/chunk_*.json"))]
    slots = {}
    for d in chunks:
        for f, b in zip(d["bf"], d["b"]):
            for i in range(0, len(b), 6):
                s, x1, y1, x2, y2, e = b[i:i + 6]
                slots.setdefault(s, {})[d["f0"] + f] = [float(x1), float(y1), float(x2), float(y2), int(e)]
    return chunks, slots


def save(chunks, slots, src, out):
    out.mkdir(parents=True, exist_ok=True)
    for p in Path(src).iterdir():
        if not p.name.startswith("chunk_"):
            shutil.copy(p, out / p.name)
    for d in chunks:
        f0, f1 = d["f0"], d["f0"] + d["n"]
        per = {}
        for s, m in slots.items():
            for f, v in m.items():
                if f0 <= f < f1:
                    per.setdefault(f, []).extend([s] + [int(round(c)) for c in v[:4]] + [v[4]])
        fr = sorted(per)
        d["bf"] = [f - f0 for f in fr]
        d["b"] = [per[f] for f in fr]
        (out / f"chunk_{d['k']:03d}.json").write_text(json.dumps(d, separators=(",", ":")))


def drop_flicker(m):
    """A slot that grabs a neighbour for one sample and comes straight back: that sample was someone else."""
    fr = sorted(f for f, v in m.items() if not v[4])
    c = {f: ((m[f][0] + m[f][2]) / 2, (m[f][1] + m[f][3]) / 2, m[f][3] - m[f][1]) for f in fr}
    d = lambda a, b: np.hypot(c[a][0] - c[b][0], c[a][1] - c[b][1])
    gone = 0
    for p, f, n in zip(fr, fr[1:], fr[2:]):
        if n - p <= 6 and d(p, n) < 0.4 * c[f][2] and min(d(p, f), d(f, n)) > 0.6 * c[f][2]:
            del m[f]
            gone += 1
    return gone


def smooth_seen(m):
    """Centred weighted average of each seen box with its seen neighbours (same run, samples <= 2 frames apart)."""
    fr = sorted(f for f, v in m.items() if not v[4])
    if len(fr) < 3:
        return
    a = np.array([m[f][:4] for f in fr])
    cx, cy, w, h = (a[:, 0] + a[:, 2]) / 2, (a[:, 1] + a[:, 3]) / 2, a[:, 2] - a[:, 0], a[:, 3] - a[:, 1]
    run = np.concatenate([[0], np.cumsum(np.diff(fr) > 2)])
    k = len(SMOOTH_W) // 2
    out = []
    for i in range(len(fr)):
        idx = [j for j in range(i - k, i + k + 1) if 0 <= j < len(fr) and run[j] == run[i]]
        wt = np.array([SMOOTH_W[j - i + k] for j in idx], float)
        if len(idx) < 3:
            out.append(None)
            continue
        out.append([np.dot(wt, v[idx]) / wt.sum() for v in (cx, cy, w, h)])
    for f, o in zip(fr, out):
        if o:
            m[f][:4] = [o[0] - o[2] / 2, o[1] - o[3] / 2, o[0] + o[2] / 2, o[1] + o[3] / 2]


def spans(m):
    """Runs of guessed frames with their seen anchors: (frames, anchor_before or None, anchor_after or None)."""
    fr = sorted(m)
    seen = [f for f in fr if not m[f][4]]
    out, run = [], []
    for f in fr + [None]:
        if f is not None and m[f][4] and (not run or f - run[-1] <= 3):
            run.append(f)
            continue
        if run:
            i = np.searchsorted(seen, run[0])
            a = seen[i - 1] if i > 0 and run[0] - seen[i - 1] <= ANCHOR_GAP else None
            b = seen[i] if i < len(seen) and seen[i] - run[-1] <= ANCHOR_GAP else None
            out.append((run, a, b))
        run = [f] if f is not None and m[f][4] else []
    return out


def follow(frames, start_box, guesses):
    """Follow one player's look from start_box through `frames` (list of images, first = the anchor frame).
    guesses[i] = old guessed box for frames[i + 1] (its motion is the prior). Returns [(centre, score) or None]."""
    x1, y1, x2, y2 = [int(round(v)) for v in start_box]
    H, W = frames[0].shape[:2]
    x1, y1, x2, y2 = max(0, x1), max(0, y1), min(W, x2), min(H, y2)
    if y2 - y1 < MIN_H or x2 - x1 < 6:
        return [None] * len(guesses)
    # torso and legs only: the top of the box is often background between heads
    ty1 = y1 + (y2 - y1) // 8
    tpl = frames[0][ty1:y2, x1:x2]
    th, tw = tpl.shape[:2]
    cx, cy = (x1 + x2) / 2, (ty1 + y2) / 2
    prev_g = np.array(start_box, float)
    res, miss = [], 0
    for img, g in zip(frames[1:], guesses):
        g = np.array(g, float)
        mv = ((g[0] + g[2]) - (prev_g[0] + prev_g[2])) / 2, ((g[1] + g[3]) - (prev_g[1] + prev_g[3])) / 2
        prev_g = g
        px, py = cx + mv[0], cy + mv[1]
        r = max(6, int(0.35 * th))
        sx1, sy1 = int(px - tw / 2 - r), int(py - th / 2 - r)
        sx2, sy2 = sx1 + tw + 2 * r, sy1 + th + 2 * r
        if sx1 < 0 or sy1 < 0 or sx2 > W or sy2 > H or miss >= LOST_AFTER:
            res.append(None)
            miss = LOST_AFTER
            continue
        sc = cv2.matchTemplate(img[sy1:sy2, sx1:sx2], tpl, cv2.TM_CCOEFF_NORMED)
        _, best, _, (bx, by) = cv2.minMaxLoc(sc)
        if best >= MATCH_OK:
            cx, cy = sx1 + bx + tw / 2, sy1 + by + th / 2
            res.append(((cx, cy - (ty1 - y1) / 2), best))   # template centre -> full box centre
            miss = 0
        else:
            cx, cy = px, py
            res.append(None)
            miss += 1
    return res


def covered(box, others):
    """Largest share of `box` covered by a box in front of it (lower in the picture = closer to the camera)."""
    best = 0.0
    h = box[3] - box[1]
    for o in others:
        if o[3] < box[3] - 0.15 * h:
            continue
        ix = max(0, min(o[2], box[2]) - max(o[0], box[0])); iy = max(0, min(o[3], box[3]) - max(o[1], box[1]))
        best = max(best, ix * iy / max(1e-6, (box[2] - box[0]) * h))
    return best


def put_behind(box, others):
    """Move a guessed box that nobody covers behind the nearest player in front of it, if one is close."""
    w, h = box[2] - box[0], box[3] - box[1]
    cx, by = (box[0] + box[2]) / 2, box[3]
    near = [o for o in others if o[3] >= by - 0.15 * h and abs((o[0] + o[2]) / 2 - cx) <= 1.5 * max(w, o[2] - o[0])
            and abs(o[3] - by) <= 0.6 * h]
    if not near:
        return box
    o = min(near, key=lambda o: abs((o[0] + o[2]) / 2 - cx) + abs(o[3] - by))
    ocx, ow = (o[0] + o[2]) / 2, o[2] - o[0]
    cx = ocx + np.clip(cx - ocx, -0.3 * ow, 0.3 * ow)
    by = np.clip(by, o[3] - 0.35 * h, o[3])
    return [cx - w / 2, by - h, cx + w / 2, by]


def seen_box(slots, s, f, reach=2):
    """Slot s's seen box at frame f (or the nearest seen one within `reach` frames)."""
    m = slots[s]
    for g in (f, f - 1, f + 1, f - 2, f + 2)[:2 * reach + 1]:
        v = m.get(g)
        if v and not v[4]:
            return v[:4]
    return None


def front_of(slots, s, f, box):
    """The seen player standing in front of `box` at frame f (covers it most, else the nearest one just in front)."""
    w, h = box[2] - box[0], box[3] - box[1]
    best, pick = 0.1, None
    for s2 in slots:
        if s2 == s:
            continue
        o = seen_box(slots, s2, f)
        if o is None:
            continue
        c = covered(box, [o])
        if c > best:
            best, pick = c, s2
    if pick is None:
        cx = (box[0] + box[2]) / 2
        near = [(abs((o[0] + o[2]) / 2 - cx) + abs(o[3] - box[3]), s2) for s2 in slots if s2 != s
                for o in [seen_box(slots, s2, f)] if o is not None and o[3] >= box[3] - 0.15 * h
                and abs((o[0] + o[2]) / 2 - cx) <= 1.5 * max(w, o[2] - o[0]) and abs(o[3] - box[3]) <= 0.6 * h]
        pick = min(near)[1] if near else None
    return pick


def stick(slots, occ, f_ref, box_ref, f):
    """Where a player hidden behind `occ` is at frame f: same spot relative to them as at f_ref, kept inside their box."""
    o0, o1 = seen_box(slots, occ, f_ref), seen_box(slots, occ, f)
    if o0 is None or o1 is None:
        return None
    w, h = box_ref[2] - box_ref[0], box_ref[3] - box_ref[1]
    ow = o1[2] - o1[0]
    dx = np.clip((box_ref[0] + box_ref[2]) / 2 - (o0[0] + o0[2]) / 2, -0.3 * ow, 0.3 * ow)
    dy = np.clip(box_ref[3] - o0[3], -0.35 * h, 0)
    cx, by = (o1[0] + o1[2]) / 2 + dx, o1[3] + dy
    return [cx - w / 2, by - h, cx + w / 2, by]


def fill(video, slots, test=False):
    """Re-place every guessed box. Returns counts for the log."""
    jobs = []   # (slot, frames, a, b)
    for s, m in slots.items():
        for run, a, b in spans(m):
            if len(run) <= MAX_SPAN and (a is not None or b is not None):
                jobs.append((s, run, a, b))
    by_end = {}
    for j in jobs:
        end = j[3] if j[3] is not None else j[1][-1]
        by_end.setdefault(end, []).append(j)
    last = max(by_end) if by_end else -1
    cap = cv2.VideoCapture(str(video))
    buf, f = {}, 0
    stats = {"solid": 0, "found": 0, "behind": 0, "kept": 0}
    while f <= last:
        ok, img = cap.read()
        if not ok:
            break
        buf[f] = img
        buf.pop(f - MAX_SPAN - 2 * ANCHOR_GAP - 2, None)
        for s, run, a, b in by_end.get(f, []):
            m = slots[s]
            frames = list(range(run[0], run[-1] + 1))
            old = {g: m[g][:4] for g in run}
            for g in frames:   # gaps inside a run (<= 3 frames) get the neighbour's guess
                if g not in old:
                    old[g] = old[max(k for k in old if k < g)]
            fw = bw = [None] * len(frames)
            if a is not None and a in buf:
                seq = [buf[g] for g in range(a, run[-1] + 1)]
                gs = [m[a][:4]] * (run[0] - a - 1) + [old[g] for g in frames]
                fw = follow(seq, m[a][:4], gs)[run[0] - a - 1:]
            if b is not None and run[0] in buf:
                seq = [buf[g] for g in range(b, run[0] - 1, -1)]
                gs = [m[b][:4]] * (b - run[-1] - 1) + [old[g] for g in reversed(frames)]
                bw = follow(seq, m[b][:4], gs)[b - run[-1] - 1:][::-1]
            wa = np.array(m[a][:4]) if a is not None else None
            wb = np.array(m[b][:4]) if b is not None else None
            # who the player went behind (start) and came out from behind (end)
            occ_a = front_of(slots, s, a, m[a][:4]) if a is not None else None
            occ_b = front_of(slots, s, b, m[b][:4]) if b is not None else None
            obs = {}
            for i, g in enumerate(frames):
                t = (g - (a if a is not None else g)) / max(1, ((b if b is not None else g) - (a if a is not None else g)))
                if wa is not None and wb is not None:
                    size = (1 - t) * (wa[2:] - wa[:2]) + t * (wb[2:] - wb[:2])
                else:
                    o = np.array(old[g]); size = o[2:] - o[:2]
                F, B = fw[i], bw[i]
                ow = size[0]
                oc = np.array([(old[g][0] + old[g][2]) / 2, (old[g][1] + old[g][3]) / 2])
                c, solid = None, False
                if F and B and np.hypot(F[0][0] - B[0][0], F[0][1] - B[0][1]) <= 0.5 * ow:
                    c = (1 - t) * np.array(F[0]) + t * np.array(B[0]); solid = True
                elif F or B:
                    cand = [x for x in (F, B) if x]
                    x = max(cand, key=lambda x: x[1]) if len(cand) == 1 else min(cand, key=lambda x: np.hypot(*(np.array(x[0]) - oc)))
                    if np.hypot(*(np.array(x[0]) - oc)) <= 1.5 * size[1]:
                        c, solid = np.array(x[0]), x[1] >= MATCH_SOLID
                if c is not None:
                    sig = (0.08 if solid else 0.3) * size[1]   # a one-sided find nudges, a two-sided one decides
                    stats["solid" if solid else "found"] += 1
                else:
                    box = [oc[0] - size[0] / 2, oc[1] - size[1] / 2, oc[0] + size[0] / 2, oc[1] + size[1] / 2]
                    others = [o for s2 in slots if s2 != s for o in [seen_box(slots, s2, g, 1)] if o is not None]   # detections are every 2nd frame
                    c, sig = oc, 0.5 * size[1]
                    if len(frames) >= STICK_MIN and covered(box, others) < COVER_MIN:
                        # not in the picture and nobody in front: the guess is on open grass, which can't be right.
                        # Stay behind whoever they went behind (or, nearer the end, whoever they come out from).
                        sa = stick(slots, occ_a, a, m[a][:4], g) if occ_a is not None else None
                        sb = stick(slots, occ_b, b, m[b][:4], g) if occ_b is not None else None
                        if sa and sb:   # close: glide from one to the other; far apart: the slot changed person at
                            ca, cb = np.array(sa), np.array(sb)   # the end, so stay put until then (no slide over grass)
                            nb = list((1 - t) * ca + t * cb) if abs((ca[0] + ca[2] - cb[0] - cb[2]) / 2) <= size[0] else sa
                        else:
                            nb = sa or sb or put_behind(box, others)
                        if nb is not box:
                            c, sig = np.array([(nb[0] + nb[2]) / 2, (nb[1] + nb[3]) / 2]), 0.3 * size[1]
                            stats["behind"] += 1
                        else:
                            sig = size[1]   # a weak hint only
                            stats["kept"] += 1
                    else:
                        stats["kept"] += 1
                # nobody runs faster than ~11 m/s (0.2 box heights a frame): a source that puts them further from
                # where they were last seen (and will be seen next) than that is wrong, whatever it is
                ok = all(np.hypot(*(np.array(c) - np.array([(w[0] + w[2]) / 2, (w[1] + w[3]) / 2]))) <= VMAX * size[1] * abs(g - fa) + 0.5 * size[1]
                         for w, fa in ((wa, a), (wb, b)) if w is not None)
                if not ok and not solid:
                    continue
                obs[g] = (c, sig, size, solid)
            # One smooth path through the gap (forwards-backwards Kalman, anchors trusted): per-frame choices
            # between the sources above must not make the box hop.
            lo = a if a is not None else run[0]
            hi = b if b is not None else run[-1]
            fr_all = np.arange(lo, hi + 1)
            xy = np.full((len(fr_all), 2), np.nan); sg = np.full(len(fr_all), 1.0)
            for k, g in enumerate(fr_all):
                if g in obs and obs[g][0] is not None:
                    xy[k], sg[k] = obs[g][0], obs[g][1]
                elif g in (a, b):
                    v = m[g]; xy[k] = ((v[0] + v[2]) / 2, (v[1] + v[3]) / 2); sg[k] = 0.03 * (v[3] - v[1])
            hpx = float(np.median([m[g][3] - m[g][1] for g in run]))
            if np.isnan(xy[0]).any():
                xy[0] = xy[~np.isnan(xy[:, 0])][0]
            path = pitchmap.kalman_smooth(fr_all / FPS, xy, sg, accel=6.0 * hpx / 1.8)
            for k, g in enumerate(fr_all):
                if g in m and m[g][4] and g not in obs:   # rejected: keep its size, take the path's centre
                    o = m[g]; obs[g] = (None, None, (o[2] - o[0], o[3] - o[1]), False)
                if g in obs and g in m:
                    c, _, size, solid = obs[g]
                    cx, cy = path[k][:2]
                    m[g] = [cx - size[0] / 2, cy - size[1] / 2, cx + size[0] / 2, cy + size[1] / 2, 0 if solid and not test else 1]
        f += 1
    return stats


def self_test(video, slots, lengths=(16, 30, 60), per_len=150, seed=0):
    """Hide stretches of real sightings, fill them, compare with the hidden detector boxes.
    Baseline = straight line between the two ends (what the momentum guess does when both ends are known)."""
    rng = np.random.default_rng(seed)
    truth, picks = {}, []
    for L in lengths:
        cands = []
        for s, m in slots.items():
            fr = sorted(f for f, v in m.items() if not v[4])
            for i in range(0, len(fr) - L // 2 - 8, 40):
                seg = fr[i:i + L // 2 + 8]
                if len(seg) == L // 2 + 8 and seg[-1] - seg[0] == 2 * (len(seg) - 1) and (m[seg[0]][3] - m[seg[0]][1]) >= MIN_H:
                    cands.append((s, seg))
        for j in rng.choice(len(cands), min(per_len, len(cands)), replace=False):
            s, seg = cands[j]
            if any(s == p[0] and abs(seg[0] - p[1][0]) < 200 for p in picks):
                continue
            picks.append((s, seg, L))
    for s, seg, L in picks:
        m = slots[s]
        a, b = seg[3], seg[-4]
        hid = [f for f in seg if a < f < b]
        truth[(s, seg[0])] = {f: list(m[f][:4]) for f in hid}
        A, B = np.array(m[a][:4]), np.array(m[b][:4])
        for f in range(a + 1, b):
            t = (f - a) / (b - a)
            m[f] = list((1 - t) * A + t * B) + [1]
    base = {}
    for (s, f0), tr in truth.items():
        base[(s, f0)] = {f: list(slots[s][f][:4]) for f in tr}
    fill(video, slots, test=True)
    for L in lengths:
        eb, ef = [], []
        for (s, seg, LL) in picks:
            if LL != L:
                continue
            tr = truth[(s, seg[0])]
            for f, t in tr.items():
                h = t[3] - t[1]
                c = lambda v: np.array([(v[0] + v[2]) / 2, (v[1] + v[3]) / 2])
                eb.append(np.hypot(*(c(base[(s, seg[0])][f]) - c(t))) / h)
                ef.append(np.hypot(*(c(slots[s][f]) - c(t))) / h)
        eb, ef = np.array(eb), np.array(ef)
        print(f"gap ~{L} frames ({len(eb)} boxes): straight line median {np.median(eb):.2f} p90 {np.percentile(eb, 90):.2f}"
              f" | followed median {np.median(ef):.2f} p90 {np.percentile(ef, 90):.2f}  (centre error in box heights;"
              f" > 0.5 = off the player) off-player: {np.mean(eb > .5):.0%} -> {np.mean(ef > .5):.0%}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("chunks")
    ap.add_argument("-o", "--out")
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    chunks, slots = load(a.chunks)
    print("flicker samples dropped:", sum(drop_flicker(m) for m in slots.values()))
    for m in slots.values():
        smooth_seen(m)
    if a.test:
        self_test(a.video, slots)
        return
    print(fill(a.video, slots), flush=True)
    save(chunks, slots, a.chunks, Path(a.out))


if __name__ == "__main__":
    main()
