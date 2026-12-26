"""Works out which shirt number every tracked player is, at every moment of a match:

    python3 pitchcam/whoiswho.py look VIDEO.mp4 CHUNKS_DIR number_reader.onnx -o half1.npz      (once per half)
    python3 pitchcam/whoiswho.py join half1.npz half2.npz -o who.json [--squad squad.json] [--confirmed confirmed.json]

A tracking slot is not a person: when two players of a team cross, a slot can go on with the other one. Three clues together say who it is:
  1. numbers read off the shirt (shirtnumbers.py), also the unsure ones, as votes;
  2. what the player looks like: hair, sleeves, socks. A small network learns this from the match itself, without any answers:
     two pictures of one unbroken run are the same person, two players of one team at the same moment are not;
  3. where the player usually is, compared with the rest of the team.
Every half second there is a belief "slot x number" per team. Where players of one team touch, the beliefs of those two slots mix.
It is worked out forwards and backwards in time, so a number that is read later also counts for the minutes before it.
Where the belief is not high enough the player stays unknown (a question mark on the site): better no number than a wrong one.

squad.json (best, a club knows it): [{"A": [numbers], "B": [numbers]}, ... one per half]. Without it the numbers that were read often enough count.
confirmed.json (optional): readings a person confirmed, [half 1 or 2, slot name, first frame, last frame, number], frames of that half.
who.json: {slot: [[first frame, last frame, number], ...]}, frames of the whole match. How good it is: docs/SCORING.md."""
import argparse
import json
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np

import shirtnumbers as sn

STEP = 15                       # frames per belief step
SURE, KEEP = .85, .6            # a number appears above SURE and stays while it is the best guess and above KEEP
GAIN, DRIFT, SWAP, REACH, PLACE, LOOK = 2.5, .0005, .35, 2.5, .01, 3.      # measured, see docs/SCORING.md
SLOTS = [t + str(i) for t in "AB" for i in range(1, 11)]                    # the outfield slots of tracking, in chunk order


# ---------------------------------------------------------------- one pass through the video of a half
def look(a):
    B = sn.load_boxes(a.chunks)
    B = B[B[:, 1] < 20]
    lab, tall, groups = sn.runs(np.c_[B]), B[:, 5] - B[:, 3], defaultdict(list)
    for i in np.flatnonzero(lab >= 0):
        groups[int(B[i, 1]), int(lab[i])].append(i)
    keys, want = [], defaultdict(list)
    for k, ix in groups.items():
        big = sorted(sorted([i for i in ix if tall[i] > 62], key=lambda i: -tall[i])[:max(24, sum(tall[i] > 62 for i in ix) * 2 // 3)])
        far = [i for i in ix if tall[i] > 22]
        nums = [big[int(j)] for j in np.unique(np.linspace(0, len(big) - 1, 24).astype(int))] if len(big) >= 4 else []
        pics = [far[int(j)] for j in np.unique(np.linspace(0, len(far) - 1, min(12, max(3, len(far) // 15))).astype(int))] if len(far) >= 15 else []
        if nums or pics:
            for i in nums:
                want[int(B[i, 0])].append((len(keys), i, 0))
            for i in pics:
                want[int(B[i, 0])].append((len(keys), i, 1))
            keys.append((*k, B[ix[0], 0], B[ix[-1], 0]))
    votes, read, wait, pk, px, pf = np.zeros((len(keys), 100), np.float32), sn.Reader(a.model), [], [], [], []

    def flush():
        for (k, _), p in zip(wait, read([m for _, m in wait])):
            votes[k] += p
        wait.clear()
    cap, n = cv2.VideoCapture(a.video), 0
    while n <= max(want):
        if not cap.grab():
            break
        if n in want:
            im = cap.retrieve()[1]
            for k, i, pic in want[n]:
                x1, y1, x2, y2 = B[i, 2:6]
                h = y2 - y1
                if pic:
                    p = cv2.getRectSubPix(im, (int(h * .5), int(h)), (float((x1 + x2) / 2), float((y1 + y2) / 2)))
                    pk.append(k); pf.append(n); px.append(cv2.resize(p, (32, 64), interpolation=cv2.INTER_AREA))
                else:
                    m = im[max(0, int(y1 + h * .08)):int(y1 + h * .62), max(0, int(x1 - 3)):int(x2 + 3)]
                    if m.size:
                        wait.append((k, m.copy()))
            if len(wait) >= 32:
                flush()
        n += 1
    if wait:
        flush()
    brk = []                    # slot, last safe frame, first safe frame after it
    for s in range(20):
        i = np.flatnonzero((B[:, 1] == s) & (lab >= 0))
        brk += [(s, B[i[j], 0], B[i[j + 1], 0]) for j in np.flatnonzero(np.diff(lab[i]))]
    chunks = [json.loads(f.read_text()) for f in sorted(Path(a.chunks).glob("chunk_*.json"))]
    frames = max(c["f0"] + c["n"] for c in chunks)
    P = np.full((frames // 3 + 2, 20, 2), np.nan, np.float32)
    for c in chunks:
        for o, row in zip(c["pf"], c["p"]):
            r = np.array(row, float).reshape(-1, 4)
            r = r[r[:, 0] < 20]
            P[(c["f0"] + o) // 3, r[:, 0].astype(int)] = r[:, 1:3] / 10
    np.savez_compressed(a.out, frames=frames, key=np.array(keys, int), votes=votes, brk=np.array(brk, int), place=P, pk=np.array(pk), pf=np.array(pf), px=np.array(px, np.uint8))
    print(f"{len(keys)} runs, {len(px)} pictures, {frames} frames")


# ---------------------------------------------------------------- what players look like
def learn_looks(H, t, minutes):
    """Per half: (runs, vectors, how many pictures) for team t, every run of players as one vector of its looks."""
    import time
    import torch
    import torch.nn as nn
    import torch.nn.functional as F
    torch.manual_seed(0)
    rnd, run, X, first, last, n0 = np.random.default_rng(0), [], [], [], [], 0
    for q, h in enumerate(H):
        m = h["key"][h["pk"], 0] // 10 == t
        run.append(h["pk"][m] + n0); X.append(h["px"][m]); first.append(h["key"][:, 2] + q * 10 ** 7); last.append(h["key"][:, 3] + q * 10 ** 7); n0 += len(h["key"])
    run, first, last = np.concatenate(run), np.concatenate(first), np.concatenate(last)
    X = torch.from_numpy(np.concatenate(X)).permute(0, 3, 1, 2)
    U, inv = np.unique(run, return_inverse=True)
    O = np.argsort(inv, kind="stable"); st = np.searchsorted(inv[O], np.arange(len(U) + 1)); n = np.diff(st); a0, b0 = first[U], last[U]

    class Net(nn.Module):
        def __init__(s):
            super().__init__(); c, L = [3, 24, 48, 96, 128], []
            for a, b in zip(c, c[1:]):
                L += [nn.Conv2d(a, b, 3, 2 if a > 3 else 1, 1), nn.BatchNorm2d(b), nn.ReLU(), nn.Conv2d(b, b, 3, 1, 1, groups=b), nn.Conv2d(b, b, 1), nn.BatchNorm2d(b), nn.ReLU()]
            s.f, s.o, s.d = nn.Sequential(*L), nn.Linear(512, 48), nn.Dropout(.2)

        def forward(s, x):
            return F.normalize(s.o(s.d(F.adaptive_avg_pool2d(s.f(x), (4, 1)).flatten(1))), dim=1)

    def vary(x):                # other light, other side, a little moved, a part hidden
        x = x.float() / 255; B = len(x)
        x = (x * (torch.rand(B, 1, 1, 1) * .7 + .65) + (torch.rand(B, 1, 1, 1) - .5) * .1) * (1 + (torch.rand(B, 3, 1, 1) - .5) * .12)
        f = torch.rand(B) < .5; x[f] = x[f].flip(3)
        x = torch.roll(x, (int(rnd.integers(-4, 5)), int(rnd.integers(-3, 4))), (2, 3))
        for i in np.flatnonzero(rnd.random(B) < .35):
            u, v = rnd.integers(0, 50), rnd.integers(0, 20); x[i, :, u:u + 14, v:v + 12] = x[i].mean()
        return x - .4
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    net, t0, good = Net().to(dev), time.time(), np.flatnonzero(n >= 3)
    opt = torch.optim.AdamW(net.parameters(), 2e-3, weight_decay=.03)
    for it in range(540):
        for g in opt.param_groups:
            g["lr"] = 2e-3 * min(1, (1 - it / 540) * 1.5 + .02)
        ia, ib, who = [], [], []
        for j in range(12):     # 12 moments, everybody on the pitch at each
            s = rnd.choice(good); m = (a0[s] + b0[s]) / 2
            for q in {s, *good[(a0[good] <= m) & (b0[good] >= m)]}:
                v = O[st[q]:st[q + 1]]; ia.append(rnd.choice(v[:max(1, len(v) // 2)])); ib.append(rnd.choice(v[len(v) // 2:])); who.append(j)
        e = net(vary(torch.cat([X[ia], X[ib]])).to(dev)); A, B = e[:len(ia)], e[len(ia):]; w = torch.tensor(who).to(dev)
        S = (A @ B.T / .12).masked_fill(w[:, None] != w[None], -1e4); y = torch.arange(len(ia)).to(dev)
        loss = (F.cross_entropy(S, y) + F.cross_entropy(S.T, y)) / 2; opt.zero_grad(); loss.backward(); opt.step()
        if minutes and time.time() - t0 > minutes * 60:
            break
    net.eval()
    with torch.no_grad():
        E = torch.cat([net((X[i:i + 512].float() / 255 - .4).to(dev)).cpu() for i in range(0, len(X), 512)]).numpy()
    E = np.array([E[O[a:b]].mean(0) for a, b in zip(st, st[1:])]); out, n0 = [], 0
    for h in H:
        m = (U >= n0) & (U < n0 + len(h["key"])); out.append((U[m] - n0, E[m], n[m])); n0 += len(h["key"])
    return out


# ---------------------------------------------------------------- the belief
def says(N):
    """How much a reading of m says about squad number n: 6 can be a half hidden 65, 36 a blurred 35."""
    C = np.zeros((100, len(N)))
    for m in range(100):
        a = str(m)
        if m in N:
            C[m, N.index(m)] = 1
        else:
            v = np.array([.5 * ((len(a) == 1 and a in str(n)) or (len(a) == 2 == len(str(n)) and (a[0] == str(n)[0] or a[1] == str(n)[1]))) for n in N])
            C[m] = v / max(1, (v > 0).sum()) ** .5
    return C


def even(M, rounds=12):
    """Every slot is somebody, and nobody is in two slots."""
    for _ in range(rounds):
        M = M / M.sum(1, keepdims=True); c = M[:, :-1].sum(0); M = M.copy(); M[:, :-1] /= np.maximum(1, c)
    return M / M.sum(1, keepdims=True)


def smooth(K, mix):
    """K: evidence [step, slot, number, last = somebody else]; mix: {step: [(slot, slot, chance they swapped)]}."""
    T = len(K); ex = np.exp(K - K.max(2, keepdims=True)); any_ = K.any((1, 2))

    def step(M, k):
        for a, b, p in mix.get(k, ()):
            x, y = M[a].copy(), M[b].copy(); M[a] = (1 - p) * x + p * y; M[b] = (1 - p) * y + p * x
        return M * (1 - DRIFT) + DRIFT * M.mean(0)

    def go(order):
        out, M = np.zeros_like(K), np.ones(K.shape[1:]) / K.shape[2]
        for k in order:
            if order.step > 0:
                M = step(M, k)
            out[k] = M; M = M * ex[k]
            if any_[k]:
                M = even(M, 4)
            if order.step < 0:
                M = step(M, k)
        return out
    return np.array([even(m, 6) for m in go(range(T)) * go(range(T - 1, -1, -1)) * ex + 1e-9])


def belief(h, t, N, looks, sure=(), hide=()):
    key, W, P = h["key"], h["votes"], h["place"][:, t * 10:t * 10 + 10]
    T = len(P) * 3 // STEP + 1; at = lambda f: int(min(T - 1, f // STEP)); K0 = np.zeros((T, 10, len(N) + 1)); C = says(N)
    for i in np.flatnonzero(key[:, 0] // 10 == t):
        u = W[i] @ C
        if i not in hide and u.max() >= .25:
            K0[at((key[i, 2] + key[i, 3]) / 2), key[i, 0] % 10, :-1] += GAIN * np.minimum(u, 2.5)
    for s, a, b, n in sure:
        if s // 10 == t and n in N:
            K0[at((a + b) / 2), s % 10, N.index(n)] += 4
    mix = defaultdict(list)
    for s, a, b in h["brk"][h["brk"][:, 0] // 10 == t]:
        x = P[max(0, a // 3 - 1):b // 3 + 2]
        for o in range(10):
            d = np.hypot(*(x[:, o] - x[:, s % 10]).T)
            d = d[~np.isnan(d)]
            p = SWAP * np.exp(-(d.min() / REACH) ** 2) if o != s % 10 and len(d) else 0
            if p > .01:
                mix[at((a + b) / 2)].append((s % 10, o, p))
    n5 = STEP // 3; Q = np.zeros((T, 10, 2)); rel = P - np.nanmean(np.where(np.isnan(P).all(1, keepdims=True), 0, P), 1, keepdims=True)
    for k in range(T):
        r = rel[k * n5:k * n5 + n5]
        Q[k] = np.nan_to_num(np.array([[r[~np.isnan(r[:, s, c]), s, c].mean() if (~np.isnan(r[:, s, c])).any() else 0 for c in (0, 1)] for s in range(10)])) if len(r) else Q[k - 1]
    runs, E, cnt = looks; sl = key[runs, 0] % 10; mid = np.array([at((a + b) / 2) for a, b in key[runs, 2:4]]); unit = E / np.linalg.norm(E, axis=1, keepdims=True)
    R = smooth(K0, mix)
    for _ in range(3):
        w = np.where(R > .5, R, 0); n = w.sum((0, 1)); n[-1] = 0                     # where every number usually is
        mu = np.einsum("ksn,ksd->nd", w, Q) / (n[:, None] + 60); d2 = (Q[:, :, None] - mu) ** 2
        sd = np.sqrt((np.einsum("ksn,ksnd->nd", w, d2) + 60 * 128) / (n[:, None] + 60)); G = -.5 * (d2 / sd ** 2).sum(-1) - np.log(sd).sum(-1)
        G[:, :, -1] = np.median(G[:, :, :-1], 2) - .5; K = K0 + PLACE * (G - G.max(2, keepdims=True))
        r = R[mid, sl]; r = np.where(r > .6, r, 0) * np.minimum(cnt, 8)[:, None]     # how every number usually looks, the run itself left out
        M = (r.T @ E)[None] - r[:, :, None] * E[:, None]; sim = (unit[:, None] * M).sum(-1) / (np.linalg.norm(M, axis=2) + 1e-6)
        ok = r.sum(0) - r > 12; ok[:, -1] = False; mean = np.where(ok, sim, 0).sum(1) / np.maximum(1, ok.sum(1))
        np.add.at(K, (mid, sl), LOOK * np.where(ok, sim - mean[:, None], 0) * np.sqrt(np.minimum(cnt, 9) / 9)[:, None])
        R = smooth(K, mix)
    return R


def stretches(R, N):
    """[slot, first step, step after the last, number] where the belief is high enough."""
    Q = R[:, :, :-1]; Q = np.where(Q >= Q.max(1, keepdims=True), Q, 0); out = []
    for s in range(10):
        k, c, a = Q[:, s].argmax(1), Q[:, s].max(1), 0
        while a < len(Q):
            b = a
            while b < len(Q) and k[b] == k[a] and c[b] > KEEP:
                b += 1
            if b - a >= 4 and c[a:b].max() > SURE:
                out.append((s, a, b, N[k[a]]))
            a = max(b, a + 1)
    return out


def read_often(h, t):
    c, W = defaultdict(float), h["votes"][h["key"][:, 0] // 10 == t]
    for w in W:
        if w.max() > .8 and w.max() / w.sum() > .6:
            c[int(w.argmax())] += min(1.5, w.max())
    return sorted(n for n, v in c.items() if v > 3 and n)


def join(a):
    H = [dict(np.load(f)) for f in a.halves]
    squad = json.loads(Path(a.squad).read_text()) if a.squad else [{"AB"[t]: read_often(h, t) for t in (0, 1)} for h in H]
    known = json.loads(Path(a.confirmed).read_text()) if a.confirmed else []
    who, off = defaultdict(list), np.r_[0, np.cumsum([int(h["frames"]) for h in H])]
    for t in (0, 1):
        looks = learn_looks(H, t, a.minutes)
        for q, h in enumerate(H):
            N = squad[q]["AB"[t]]; sure = [(SLOTS.index(s), x, y, n) for g, s, x, y, n in known if g == q + 1]
            g = stretches(belief(h, t, N, looks[q], sure), N)
            for s, x, y, n in g:
                who[SLOTS[t * 10 + s]].append([int(off[q] + x * STEP), int(min(off[q + 1], off[q] + y * STEP) - 1), n])
            print(f"half {q + 1} team {'AB'[t]}: numbers {N}, known {sum(y - x for _, x, y, _ in g) * STEP / (10 * int(h['frames'])):.0%} of the time", flush=True)
    Path(a.out).write_text(json.dumps(who))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); sub = ap.add_subparsers(required=True)
    p = sub.add_parser("look"); p.add_argument("video"); p.add_argument("chunks"); p.add_argument("model"); p.add_argument("-o", "--out", required=True); p.set_defaults(go=look)
    p = sub.add_parser("join"); p.add_argument("halves", nargs="+"); p.add_argument("-o", "--out", required=True); p.add_argument("--squad"); p.add_argument("--confirmed"); p.add_argument("--minutes", type=float, default=0, help="stop learning looks after this long"); p.set_defaults(go=join)
    a = ap.parse_args(); a.go(a)
