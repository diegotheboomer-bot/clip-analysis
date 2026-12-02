"""Turn hand-checked ball labels on our own footage into YOLO training tiles for the ball model.

For each labelled frame:
  - ball visible: 2 tiles (640 px, at native panorama resolution, the ball somewhere inside) labelled with a ball box;
  - "hard negative" tiles centred on the detector's wrong candidates (fixed spots, socks, heads): no label, so the model
    learns they are NOT the ball. This is what fixes the false alarms.
  - ball not visible: tiles on the detector's strongest candidates, no label.

Usage:
  python3 make_ball_tiles.py video.mp4 answers.json detections.json out_dir [--max-frame N]
    answers.json     {"frames": [{"frame": 31, "ball": [x, y] | null}, ...]}  (from the Ball Label Helper page)
    detections.json  {frame: [[x, y, w, h, conf], ...]}  from the current ball model (balltrack's input)
  Writes out_dir/images/train, out_dir/labels/train and out_dir.zip (upload the zip to Kaggle as an input).
Frames after --max-frame are skipped: keep the end of the clip untouched as a test set.
"""
import argparse
import json
import math
import os
import random
import shutil

import cv2
import numpy as np

T = 640           # tile size, panorama pixels (the model is trained and run on 640 px tiles upscaled to 1280)
BALL = 11         # ball box side in panorama pixels (the ball is ~9-12 px wide here)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video"); ap.add_argument("answers"); ap.add_argument("detections"); ap.add_argument("out")
    ap.add_argument("--max-frame", type=int, default=10 ** 9)
    a = ap.parse_args()
    random.seed(0)
    ans = {f["frame"]: f["ball"] for f in json.load(open(a.answers))["frames"] if f["frame"] <= a.max_frame}
    dets = {int(k): v for k, v in json.load(open(a.detections)).items()}
    shutil.rmtree(a.out, ignore_errors=True)
    os.makedirs(f"{a.out}/images/train"); os.makedirs(f"{a.out}/labels/train")
    cap = cv2.VideoCapture(a.video)
    W, H = int(cap.get(3)), int(cap.get(4))
    stats = {"positive": 0, "hard negative": 0}

    def save(img, x0, y0, name, ball):
        cv2.imwrite(f"{a.out}/images/train/{name}.jpg", img[y0:y0 + T, x0:x0 + T], [cv2.IMWRITE_JPEG_QUALITY, 95])
        label = ""
        if ball:
            label = f"0 {(ball[0] - x0) / T:.6f} {(ball[1] - y0) / T:.6f} {BALL / T:.6f} {BALL / T:.6f}\n"
        open(f"{a.out}/labels/train/{name}.txt", "w").write(label)

    def corner(cx, cy, margin=40):   # tile origin so (cx, cy) sits at a random spot inside, away from the edge
        x0 = int(np.clip(cx - random.uniform(margin, T - margin), 0, max(0, W - T)))
        y0 = int(np.clip(cy - random.uniform(margin, T - margin), 0, max(0, H - T)))
        return x0, y0

    for f in sorted(ans):
        cap.set(cv2.CAP_PROP_POS_FRAMES, f)
        ok, img = cap.read()
        if not ok:
            continue
        truth = ans[f]
        if truth:
            for k in range(2):
                x0, y0 = corner(*truth)
                save(img, x0, y0, f"hauk_{f}_p{k}", truth); stats["positive"] += 1
        wrong = [d for d in sorted(dets.get(f, []), key=lambda d: -d[4]) if d[4] >= 0.1 and (not truth or math.hypot(d[0] - truth[0], d[1] - truth[1]) > 25)]
        for k, d in enumerate(wrong[:3]):
            x0, y0 = corner(d[0], d[1])
            if truth and x0 <= truth[0] < x0 + T and y0 <= truth[1] < y0 + T:
                continue   # the tile would contain the real ball without a label
            save(img, x0, y0, f"hauk_{f}_n{k}", None); stats["hard negative"] += 1
    shutil.make_archive(a.out, "zip", a.out)
    print(stats, "->", a.out + ".zip")


if __name__ == "__main__":
    main()
