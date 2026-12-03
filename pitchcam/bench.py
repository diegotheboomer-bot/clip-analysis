"""One command to score the whole pipeline against the answer keys, so every change gets a before/after number.

  python3 pitchcam/bench.py LABEL --video pano5.mp4 [--ball-dets dets.json]

Players: needs pano5.positions.csv from `pitchmap.py render`; scored on the held-out part of the clip (frames >= 450,
the first 15 s were used for training), and on the whole clip for reference.
Ball: the ball detector's per-frame candidates (run_dets output), tracked with balltrack.py, scored on frames >= 451.
Each run is appended to testdata/bench_history.jsonl and compared with the previous run that has the same fields.
Small keys: 15 player frames and 18 ball frames, so a difference of one or two is noise: look at the video too."""
import argparse
import io
import json
import math
import sys
import tempfile
import time
from contextlib import redirect_stdout
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
DATA = HERE / "testdata"
HISTORY = DATA / "bench_history.jsonl"
HELD_OUT_PLAYERS = 450
HELD_OUT_BALL = 451


def players(video):
    import pitchmap
    key = json.loads((DATA / "pano5_answer_key.json").read_text())
    out = {}
    for name, lo in (("players_held_out", HELD_OUT_PLAYERS), ("players_all", 0)):
        sub = dict(key, frames=[f for f in key["frames"] if f["frame"] >= lo])
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
            json.dump(sub, fh)
        with redirect_stdout(io.StringIO()):
            r = pitchmap.score(video, str(DATA / "pano5_points.json"), fh.name)
        out[name] = {**r, "found_pct": round(100 * r["found"] / max(1, r["truth"]), 1), "role_pct": round(100 * r["role_ok"] / max(1, r["found"]), 1)}
    return out


def ball(dets_file, lo=HELD_OUT_BALL, radius=15, video=None):
    import balltrack as bt
    dets = {k: v for k, v in json.load(open(dets_file)).items() if int(k) >= lo}
    tracks = Path(video).with_suffix(".tracks.jsonl") if video else None
    players = bt.load_players(tracks) if tracks and tracks.exists() else None   # lets the ball turn at players' feet
    key = {f["frame"]: f["ball"] for f in json.load(open(DATA / "pano5_ball_key.json"))["frames"] if f["frame"] >= lo}
    s = bt.score(bt.track(dets, players=players), dets, key, radius)
    vis = [f for f in key if key[f]]
    any_box = sum(1 for f in vis if any(d[4] >= 0.05 and math.hypot(d[0] - key[f][0], d[1] - key[f][1]) <= radius for d in dets.get(str(f), [])))
    return {"ball_held_out": {"ball_frames": s["ball frames"], "tracker_found": s["found (detected)"] + s["found (filled in)"], "tracker_wrong": s["wrong place"],
                              "false_ball_on_empty": s["not-visible frames given a ball"], "empty_frames": s["not-visible frames"],
                              "top_box_correct": s["baseline: confident top box correct"], "any_box_correct": any_box}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("label"); ap.add_argument("--video"); ap.add_argument("--ball-dets")
    a = ap.parse_args()
    res = {"label": a.label, "time": time.strftime("%Y-%m-%d %H:%M")}
    if a.video: res.update(players(a.video))
    if a.ball_dets: res.update(ball(a.ball_dets, video=a.video))
    prev = None
    if HISTORY.exists():
        rows = [json.loads(l) for l in HISTORY.read_text().splitlines() if l.strip()]
        prev = rows[-1] if rows else None
    for sect in [k for k in res if k not in ("label", "time")]:
        print(sect)
        for k, v in res[sect].items():
            old = prev.get(sect, {}).get(k) if prev else None
            print(f"  {k:24s} {v}" + (f"   (was {old})" if old is not None and old != v else ""))
    with open(HISTORY, "a") as fh:
        fh.write(json.dumps(res) + "\n")
    print("saved ->", HISTORY, "(run again after each change; compare rows)")


if __name__ == "__main__":
    main()
