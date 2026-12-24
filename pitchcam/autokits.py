"""Finds out by itself who is in which team, so nobody has to label shirt colours: writes the kits file pitchmap.py needs.

    python3 pitchcam/autokits.py POINTS.json h1.mp4 [h2.mp4] -o kits        writes kits_h1.json, kits_h2.json

No colour is built in. Shirts are grouped by colour make-up over the whole match, then football itself says what a group is:
  teams     the two sets of groups that each give about ten players in nearly every picture, and look alike inside the set
  keepers   the colour that is nearly always near one goal; it belongs to the team that stands deeper on that side
  referee   the colour that is left over, about one person, moving in the middle of the pitch
Compared with shirts labelled by hand, one picture per second (24 Dec 2026): 11 Dec match, players of a team found 94-99%, in the wrong
team 0.4-1.2%; pano5 clip 99-100% and 0-0.9%. Keepers and referee are NOT reliable yet: 0-100% and 51-100%, so "sure" was False both times.
Team A is the lighter shirt. "sure" in the file is False when the picture is not clear: then a person should look (Kit Setup page)."""
import argparse
import json
from pathlib import Path

import cv2
import numpy as np

import pitchmap as pm

GROUPS = 13          # more than there are kits: sun, shade and distance split one shirt into a few groups
EACH = 10            # outfield players of a team
END = 30.0           # m from the halfway line: near a goal
UNLIKE = 6.0         # how much a different look counts against a missing player


def sample(video, points, step=30):
    """Everybody on the pitch in one picture per second, with the colour make-up of the shirt."""
    _, background, L, W, rows = pm.load_setup(video, points)
    by = {}
    for r in rows:
        if r["frame"] % step == 0:
            by.setdefault(r["frame"], []).append(r)
    cap, n = cv2.VideoCapture(str(video)), 0
    while by and n <= max(by):
        if not cap.grab():
            break
        if n in by:
            picture = cap.retrieve()[1]
            for r in by[n]:
                r["desc"], r["colour"] = pm.shirt_descriptor(picture, r["box"], background)
        n += 1
    return L, W, [r for v in by.values() for r in v if r.get("desc") is not None]


def link(D, w, q):
    """How unlike the groups of a set are: every group against the most similar bigger one, weighted by how often it is seen."""
    q = q[np.argsort(-w[q])]
    return sum(w[k] * D[k, q[:i]].min() for i, k in enumerate(q) if i) / max(1, w[q].sum())


def label(halves, W):
    """halves: a list of rows per half. Returns the group centres, one label dict per half, and whether it is clear."""
    X = np.float32([r["desc"] for rows in halves for r in rows])
    half = np.concatenate([np.full(len(rows), h) for h, rows in enumerate(halves)])
    x, y = (np.array([r[k] for rows in halves for r in rows]) for k in "xy")
    shade = np.array([r["colour"].mean() for rows in halves for r in rows])
    cv2.setRNGSeed(1)
    _, g, C = cv2.kmeans(X, GROUPS, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 100, 1e-4), 8, cv2.KMEANS_PP_CENTERS)
    g = g.ravel()
    inside = np.abs(y) < W / 2 - pm.KEEPER_EDGE                        # people along the line are often staff
    frame = np.unique(np.concatenate([[(h, r["frame"]) for r in rows] for h, rows in enumerate(halves)]), axis=0, return_inverse=True)[1].ravel()
    N = np.zeros((frame.max() + 1, GROUPS))
    np.add.at(N, (frame, g), inside)
    size = N.sum(0)

    # Not a player's colour: one that stays near one goal in each half (a keeper) or along the line (staff, assistants)
    in_half = [(half == h) & inside for h in range(len(halves))]
    home = np.array([max((max((x[m] < -END).mean(), (x[m] > END).mean()) for h in in_half if (m := h & (g == k)).sum() > 20), default=1) for k in range(GROUPS)])
    line = np.array([1 - inside[g == k].mean() for k in range(GROUPS)])
    field = [k for k in range(GROUPS) if home[k] < .75 and line[k] < .35]

    # every way to pick two separate sets of groups: about ten players each in every picture, and each group looks like another one in its set
    n = len(field); sets = ((np.arange(1 << n)[:, None] >> np.arange(n)) & 1).astype(bool)
    F = N[::max(1, len(N) // 400)][:, field]
    D = np.sqrt(((C[field][:, None] - C[field][None]) ** 2).sum(-1))
    w = size[field]
    off = np.abs(sets @ F.T - EACH).mean(1)
    chain = np.array([link(D, w, np.nonzero(q)[0]) for q in sets])
    cost = off + UNLIKE * chain
    order = np.argsort(cost)[:300]
    best = min(((cost[a] + cost[b], a, b) for i, a in enumerate(order) for b in order[i + 1:] if a and b and not a & b), default=None)
    if best is None:
        raise SystemExit("Could not find two teams: label the shirts by hand (Kit Setup page)")
    A, B = ([k for k, q in zip(field, sets[s]) if q] for s in best[1:])
    if np.median(shade[np.isin(g, A)]) < np.median(shade[np.isin(g, B)]):
        A, B = B, A
    seen = [float(np.median(N[:, t].sum(1))) for t in (A, B)]
    rest = [k for k in range(GROUPS) if k not in A + B]
    out, sure = [], min(seen) >= 6 and max(seen) <= 11.5
    middle = {k: ((np.abs(x) < END) & (g == k) & inside).sum() / len(N) for k in rest}
    for h in range(len(halves)):
        lab = {str(k): "team_a" for k in A} | {str(k): "team_b" for k in B} | {str(k): "none" for k in rest}
        here = (half == h) & inside
        frames = len(np.unique(frame[here]))
        left = "a" if x[here & np.isin(g, A)].mean() < x[here & np.isin(g, B)].mean() else "b"        # the team that stands deeper on the left
        goal = {}
        for end, s in (("left", -1), ("right", 1)):
            near = here & (x * s > 38) & (np.abs(y) < 21)
            goal[end] = max(rest, key=lambda k: (near & (g == k)).sum(), default=None)
            sure = bool(sure and goal[end] is not None and (near & (g == goal[end])).sum() > .1 * frames)
        for end, k in goal.items():
            if k is not None:
                lab[str(k)] = f"keeper_{left if end == 'left' else 'ba'[left == 'b']}@{end}"
        if goal["left"] == goal["right"] and goal["left"] is not None:          # both keepers in the same colour
            lab[str(goal["left"])] = "keeper"
            lab["keeper_left"] = f"keeper_{left}"
        for k in rest:
            if lab[str(k)] == "none" and .15 < middle[k] < 2.5 and home[k] < .75:
                lab[str(k)] = "referee"
        out.append(lab)
    return C, out, sure, seen


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("points"); ap.add_argument("videos", nargs="+"); ap.add_argument("-o", "--out", default="kits")
    a = ap.parse_args()
    data = [sample(v, a.points) for v in a.videos]
    C, labels, sure, seen = label([d[2] for d in data], data[0][1])
    for v, lab in zip(a.videos, labels):
        keeper_left = lab.pop("keeper_left", None)
        d = {"note": "made by autokits.py", "sure": sure, "groups": lab, "centres": C.tolist()} | ({"keeper_left": keeper_left} if keeper_left else {})
        Path(f"{a.out}_{Path(v).stem}.json").write_text(json.dumps(d))
    print("players seen per picture, team A and B:", seen, "" if sure else "NOT SURE: please look at the shirts by hand")


if __name__ == "__main__":
    main()
