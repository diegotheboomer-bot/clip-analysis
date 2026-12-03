"""Player skeletons (26 points incl. heels and toes) from the official RTMPose-m Halpe26 ONNX model (Apache-2.0).

    python3 pitchcam/pose.py rtmpose.onnx pano5.mp4 dets.json      # writes pano5.pose.jsonl

Only players near the ball are posed (that is what touch detection needs, and it keeps it fast).
Model download (not in git): see posecheck.py.

Legs and feet are what matter here, so each player is posed four ways (two crop sizes, normal and mirrored) and
every point keeps its most confident answer. A point still below POINT_OK is not trusted. If a player's feet are
still missing (typically small far-side players or legs hidden behind someone), the feet are placed at the bottom
of the player's box and marked estimated: players always stand on the pitch, but an estimated foot is never used
as evidence of a touch.
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

POINT_OK = 0.3          # keypoint score below this is not trusted (scores are ~0.6 on clear players, ~0.2 on blurs)
CROPS = (1.25, 1.5)     # crop sizes around the box: the bigger one rescues feet cut off by a tight box
NEAR_BALL_PX = 200      # only pose players whose box is this close to the ball (panorama pixels)
MEAN, STD = np.array([123.675, 116.28, 103.53]), np.array([58.395, 57.12, 57.375])
FLIP = [0, 2, 1, 4, 3, 6, 5, 8, 7, 10, 9, 12, 11, 14, 13, 16, 15, 17, 18, 19, 21, 20, 23, 22, 25, 24]  # Halpe26 left/right swap
ANKLES, TOES, HEELS = (15, 16), (20, 21), (24, 25)
FEET = (15, 16, 20, 21, 24, 25)
EDGES = [(5, 7), (7, 9), (6, 8), (8, 10), (5, 6), (5, 11), (6, 12), (11, 12), (11, 13), (13, 15), (12, 14), (14, 16),
         (15, 24), (15, 20), (20, 22), (16, 25), (16, 21), (21, 23), (17, 18), (18, 19)]


def load(model):
    import onnxruntime as ort
    return ort.InferenceSession(model, providers=["CPUExecutionProvider"])


def _run(sess, img, box, pad, flip):
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    w, h = (x1 - x0) * pad, (y1 - y0) * pad
    if w / h > 0.75:
        h = w / 0.75
    else:
        w = h * 0.75
    src = np.float32([[cx - w / 2, cy - h / 2], [cx + w / 2, cy - h / 2], [cx - w / 2, cy + h / 2]])
    dst = np.float32([[192, 0], [0, 0], [192, 256]]) if flip else np.float32([[0, 0], [192, 0], [0, 256]])
    M = cv2.getAffineTransform(src, dst)
    crop = cv2.warpAffine(img, M, (192, 256), flags=cv2.INTER_LINEAR)
    x = ((crop[:, :, ::-1] - MEAN) / STD).transpose(2, 0, 1)[None].astype(np.float32)
    sx, sy = sess.run(None, {"input": x})
    k = np.c_[sx[0].argmax(1) / 2.0, sy[0].argmax(1) / 2.0, np.ones(26)]
    sc = np.minimum(sx[0].max(1), sy[0].max(1))
    pts = k @ cv2.invertAffineTransform(M).T
    if flip:                       # mirrored crop: the model's "left" is the player's right
        pts, sc = pts[FLIP], sc[FLIP]
    return pts, sc


def pose_box(sess, img, box):
    """26 points [x, y, score, estimated] in panorama pixels for one player box."""
    best_p, best_s = None, None
    for pad in CROPS:
        for flip in (False, True):
            p, s = _run(sess, img, box, pad, flip)
            if best_p is None:
                best_p, best_s = p.copy(), s.copy()
            else:
                m = s > best_s
                best_p[m], best_s[m] = p[m], s[m]
    est = np.zeros(26, bool)
    x0, y0, x1, y1 = box
    for side, (a, t, hl) in enumerate(zip(ANKLES, TOES, HEELS)):
        if max(best_s[a], best_s[t], best_s[hl]) < POINT_OK:
            fx = x0 + (x1 - x0) * (0.35 if side == 0 else 0.65)
            for i in (a, t, hl):
                best_p[i] = (fx, y1)
                est[i] = True
    return [[round(float(p[0]), 1), round(float(p[1]), 1), round(float(s), 3), int(e)] for p, s, e in zip(best_p, best_s, est)]


def main():
    model, video, dets_file = sys.argv[1:4]
    base = Path(video).with_suffix("")
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import balltrack
    ball = balltrack.track(json.loads(Path(dets_file).read_text()), players=balltrack.load_players(f"{base}.tracks.jsonl"))
    tracks = {}
    for line in open(f"{base}.tracks.jsonl"):
        d = json.loads(line)
        tracks[d["frame"]] = d["people"]
    sess = load(model)
    cap = cv2.VideoCapture(video)
    out, f, n = open(f"{base}.pose.jsonl", "w"), -1, 0
    while True:
        ok, img = cap.read()
        f += 1
        if not ok:
            break
        if f not in ball:
            continue
        people = tracks.get(f) or tracks.get(f - 1) or tracks.get(f + 1) or []
        bx, by = ball[f][:2]
        rows = []
        for p in people:
            x0, y0, x1, y1 = p["box"]
            if max(x0 - bx, bx - x1, 0) ** 2 + max(y0 - by, by - y1, 0) ** 2 > NEAR_BALL_PX ** 2:
                continue
            rows.append(dict(box=p["box"], kps=pose_box(sess, img, p["box"])))
            n += 1
        out.write(json.dumps(dict(frame=f, ball=[round(bx, 1), round(by, 1)], people=rows)) + "\n")
    print(f"{base}.pose.jsonl: {n} players posed near the ball")


if __name__ == "__main__":
    main()
