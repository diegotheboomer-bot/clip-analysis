"""Player boxes for the dashboard's marking mode: for every detected frame, each counted player's box in
panorama pixels, labelled with the same IDs the dashboard uses (A1, B3, GK A, REF).

    python3 pitchcam/web/match/build_boxes.py pano5.mp4 pitchcam/testdata/pano5_points.json pitchcam/testdata/pano5_kits_v2.json

Writes boxes.json next to this file. Uses pitchmap.track(), so the boxes and labels are exactly the ones drawn in
pano.boxes.mp4 (hidden players get their estimated box, flagged)."""
import json
import sys
from pathlib import Path

import cv2

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import pitchmap  # noqa: E402

TEAM = {"team_a": "A", "team_b": "B"}


def label(slot):
    team, num = slot.rsplit("_", 1)
    if team in TEAM:
        return TEAM[team] + num
    return {"keeper_a": "GK A", "keeper_b": "GK B", "referee": "REF"}[team]


def main(video, points, kits):
    base, L, W, rows, pos, hidden, fps = pitchmap.track(video, points, kits)
    cap = cv2.VideoCapture(video)
    pw, ph = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    frames = {}
    for r in rows:
        if r.get("slot") and r["role"] != "none":
            frames.setdefault(r["frame"], []).append([label(r["slot"])] + [round(v, 1) for v in r["box"]] + [0])
    for f, hs in hidden.items():
        for r in hs:
            if r.get("slot"):
                frames.setdefault(f, []).append([label(r["slot"])] + [round(v, 1) for v in r["box"]] + [1])
    out = Path(__file__).with_name("boxes.json")
    out.write_text(json.dumps({"pano": [pw, ph], "fps": fps, "frames": {str(k): v for k, v in sorted(frames.items())}}, separators=(",", ":")))
    print(f"{out}: {len(frames)} frames")


if __name__ == "__main__":
    main(*sys.argv[1:4])
