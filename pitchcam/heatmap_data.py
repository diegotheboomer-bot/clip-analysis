"""Turn pano.positions.csv (from pitchmap.py render) into data.json for the heatmap page (web/heatmap/).

    python3 heatmap_data.py pano.positions.csv --length 99 --width 59.2 -o web/heatmap/data.json

Team A is assumed to defend the goal at x = -length/2 (where Keeper A stands).
"""

import argparse
import collections
import csv
import json

import numpy as np

ROLE = {"Team A": "team_a", "Team B": "team_b", "Keeper A": "keeper_a", "Keeper B": "keeper_b", "Referee": "referee"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("positions"); ap.add_argument("--length", type=float, required=True); ap.add_argument("--width", type=float, required=True)
    ap.add_argument("--fps", type=float, default=30); ap.add_argument("-o", "--out", default="data.json")
    a = ap.parse_args()
    L, W, FPS = a.length, a.width, a.fps
    rows = list(csv.DictReader(open(a.positions)))
    tracks = collections.defaultdict(list)
    for r in rows:
        tracks[r["track_id"]].append((int(r["frame"]), float(r["x_m"]), float(r["y_m"]), int(r["estimated"]), ROLE[r["role"]]))
    players = []
    for tid, v in tracks.items():
        v.sort()
        p = np.array([(f, x, y) for f, x, y, _, _ in v])
        role = collections.Counter(q[4] for q in v).most_common(1)[0][0]
        secs = len(v) / FPS
        if secs < 3 or role == "referee":
            continue
        s = p[::6]  # 5 Hz for distance, so position jitter isn't counted as running
        step, gap = np.hypot(np.diff(s[:, 1]), np.diff(s[:, 2])), np.diff(s[:, 0])
        q = p[::15]  # 0.5 s windows for speed
        speed = np.hypot(np.diff(q[:, 1]), np.diff(q[:, 2])) / (np.diff(q[:, 0]) / FPS) if len(q) > 1 else np.zeros(1)
        players.append({"id": tid, "role": role, "seconds": round(secs, 1), "distance": round(float(step[gap <= 6].sum())),
                        "top_speed": round(float(speed.max()), 1), "avg": [round(float(p[:, 1].mean()), 1), round(float(p[:, 2].mean()), 1)],
                        "estimated_pct": round(100 * float(np.mean([q[3] for q in v]))),
                        "pts": [[round(x, 1), round(y, 1)] for _, x, y, _, _ in v[::3]]})
    for team in ("team_a", "team_b", "keeper_a", "keeper_b"):
        ps = sorted([p for p in players if p["role"] == team], key=lambda p: -p["seconds"])
        for i, p in enumerate(ps, 1):
            gk = "keeper" in team
            num = p["id"].rsplit("_", 1)[-1] if "_" in p["id"] else str(i)   # slot number: same label as the boxes video
            p["label"] = "GK" if gk else f"{'A' if team.endswith('a') else 'B'}{num}"
    by_frame = collections.defaultdict(list)
    for r in rows:
        k = ROLE[r["role"]]
        if k in ("team_a", "team_b"):
            by_frame[(int(r["frame"]), k)].append((float(r["x_m"]), float(r["y_m"])))
    shape = {}
    # Which end each team defends: the side its keeper stands on (falls back to A defending the left goal).
    kx = {t: [float(r["x_m"]) for r in rows if ROLE[r["role"]] == f"keeper_{t[-1]}"] for t in ("team_a", "team_b")}
    a_end = -1 if not kx["team_a"] else (1 if np.median(kx["team_a"]) > 0 else -1)
    for team, defend in (("team_a", a_end), ("team_b", -a_end)):
        ws, ds, lines = [], [], []
        for (f, k), ps in by_frame.items():
            if k != team or len(ps) < 8:
                continue
            p = np.array(ps)
            ws.append(np.ptp(p[:, 1])); ds.append(np.ptp(p[:, 0]))
            back = np.sort(p[:, 0])[:4] if defend < 0 else np.sort(p[:, 0])[-4:]  # the 4 deepest players
            lines.append(back.mean() + L / 2 if defend < 0 else L / 2 - back.mean())
        shape[team] = {"width": round(float(np.mean(ws)), 1) if ws else None, "depth": round(float(np.mean(ds)), 1) if ds else None,
                       "line_height": round(float(np.mean(lines)), 1) if lines else None, "frames": len(ws)}
    out = {"pitch": {"length": L, "width": W}, "duration": round(max((int(r["frame"]) for r in rows), default=0) / FPS, 1),
           "teams": {"team_a": {"name": "Team A", "kit": "#f2f2f2"}, "team_b": {"name": "Team B", "kit": "#1b1b1f"}},
           "shape": shape, "players": players}
    json.dump(out, open(a.out, "w"), separators=(",", ":"), allow_nan=False)
    print(f"Saved {a.out}: {len(players)} player tracks")


if __name__ == "__main__":
    main()
