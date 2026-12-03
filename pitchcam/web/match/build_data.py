"""Data for the match dashboard (pitchcam/web/match/index.html): positions, ball, possession, events and per-player
stats in one JSON file.

    python3 pitchcam/web/match/build_data.py pano5.mp4 pitchcam/testdata/pano5_points.json dets.json -o match.json
"""
import argparse, csv, json, math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import events as E

STEP = 3   # video frames between samples (the ball is tracked every 3rd frame), 10 per second at 30 fps


def label(pid):
    """team_a_4 -> A4, keeper_a_1 -> GK A, referee_1 -> REF"""
    p = pid.split("_")
    if p[0] == "team": return p[1].upper() + p[2]
    if p[0] == "keeper": return "GK " + p[1].upper()
    return "REF"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("video"); ap.add_argument("points"); ap.add_argument("dets"); ap.add_argument("-o", required=True)
    a = ap.parse_args(); base = Path(a.video).with_suffix("")
    ball, L, W = E.ball_on_pitch(a.video, a.points, a.dets)
    players = E.load_players(f"{base}.positions.csv")
    ev, share = E.events(ball, players, L, W)
    state = E.possession(ball, players)
    rows = list(csv.DictReader(open(f"{base}.positions.csv")))
    frames = sorted({int(r["frame"]) for r in rows})
    pos = {}
    for r in rows:
        f = int(r["frame"])
        if f % STEP == 1 or f == frames[-1]:
            pos.setdefault(f, []).append([label(r["track_id"]), round(float(r["x_m"]), 2), round(float(r["y_m"]), 2), int(r["estimated"])])
    # per-player stats
    st = {}
    def s(pid): return st.setdefault(label(pid), dict(passes=0, completed=0, received=0, lost=0, won=0, touches=0, poss_s=0.0, km=0.0))
    for run in E.touches(state):
        if run[2] in ("A", "B"):
            s(run[3])["touches"] += 1
            s(run[3])["poss_s"] += (run[1] - run[0] + STEP) / E.FPS
    for e in ev:
        if e["type"] == "pass":
            s(e["from_player"])["passes"] += 1; s(e["from_player"])["completed"] += 1; s(e["to_player"])["received"] += 1
        elif e["type"] == "intercepted":
            s(e["from_player"])["passes"] += 1; s(e["from_player"])["lost"] += 1; s(e["to_player"])["won"] += 1
    last = {}
    for r in rows:   # distance covered from the smoothed positions
        k = r["track_id"]; xy = (float(r["x_m"]), float(r["y_m"]))
        if k in last: s(k)["km"] += math.dist(xy, last[k]) / 1000
        last[k] = xy
    for v in st.values(): v["poss_s"] = round(v["poss_s"], 1); v["km"] = round(v["km"], 3)
    for e in ev:   # player labels in events
        for k in ("player", "from_player", "to_player"):
            if k in e: e[k] = label(e[k])
        if "frame" in e and e["type"] in ("pass", "intercepted"):
            e["from_xy"] = [round(v, 1) for v in ball[e["frame"]][:2]]; e["to_xy"] = [round(v, 1) for v in ball[e["arrive"]][:2]]
    out = dict(fps=E.FPS, step=STEP, length=round(L, 1), width=round(W, 1), frames=frames[-1] + 1,
               note="Test clip, 29 s. Positions from the Hauk Cam player pipeline; events from events.py (test version, not checked against an answer key).",
               positions={str(f): v for f, v in pos.items()},
               ball={str(f): [round(x, 2), round(y, 2), int(est)] for f, (x, y, est) in ball.items()},
               possession={str(f): v[0] for f, v in state.items()}, share=share, events=ev, stats=st)
    Path(a.o).write_text(json.dumps(out, separators=(",", ":")))
    print(f"{a.o}: {len(pos)} samples, {len(ev)} events, {Path(a.o).stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
