"""Follow-cam: a virtual broadcast camera cut out of the panorama (digital pan and zoom, like Veo's follow view).

    python3 pitchcam/followcam.py pano5.boxes.mp4 --ball-dets dets.json --tracks pano5.tracks.jsonl -o follow.mp4

Where to look: the ball when it is tracked; otherwise the players nearest the last ball position; otherwise the
middle of all players. How wide: enough to show the players around the ball (more zoomed in when play is tight).
The whole path is smoothed over time (the clip is processed after recording, so the camera can "see ahead"),
and the pan speed is capped, so it moves like a camera operator, not a jittery tracker.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import balltrack

OUT_W, OUT_H = 1280, 720          # output video size (16:9)
MIN_W_FRAC, MAX_W_FRAC = 0.30, 0.55   # crop width as a share of the panorama width: closest zoom / widest zoom
CONTEXT_R = 0.12                  # players within this share of the panorama width from the ball decide the zoom
SMOOTH_S = 0.8                    # s: smoothing of the camera path (Gaussian sigma); bigger = calmer camera
MAX_PAN = 0.35                    # max pan per second, as a share of the panorama width
LOOK_UP = 0.08                    # put the ball a bit below centre: more pitch ahead of play is visible


def load_tracks(path):
    """{frame: [(foot x, foot y)]} from pano.tracks.jsonl"""
    out = {}
    for line in open(path):
        d = json.loads(line)
        out[d["frame"]] = [((p["box"][0] + p["box"][2]) / 2, p["box"][3]) for p in d["people"]]
    return out


def gauss_smooth(v, sigma):
    if sigma <= 0:
        return v
    k = np.arange(-int(3 * sigma), int(3 * sigma) + 1)
    w = np.exp(-k ** 2 / (2 * sigma ** 2)); w /= w.sum()
    p = np.pad(v, (len(k) // 2, len(k) // 2), mode="edge")
    return np.convolve(p, w, mode="valid")


def camera_path(n, fps, pw, ph, ball, people):
    cx, cy, cw = np.zeros(n), np.zeros(n), np.zeros(n)
    bf = sorted(ball)
    last = None
    for f in range(n):
        # ball now, or held from the last sighting for up to 1 s (the ball is scanned every 3rd frame)
        near = [g for g in bf if f - int(fps) <= g <= f]
        if near:
            last = ball[near[-1]][:2]
        ps = people.get(f) or people.get(f - 1) or []
        if last is not None:
            tx, ty = last
        elif ps:
            tx, ty = np.median([p[0] for p in ps]), np.median([p[1] for p in ps])
        else:
            tx, ty = pw / 2, ph / 2
        # zoom: fit the players near the target (plus margin)
        close = [p for p in ps if abs(p[0] - tx) < CONTEXT_R * pw]
        span = (max(p[0] for p in close) - min(p[0] for p in close)) * 1.5 if len(close) >= 2 else 0
        cw[f] = np.clip(span, MIN_W_FRAC * pw, MAX_W_FRAC * pw)
        cx[f], cy[f] = tx, ty
    sig = SMOOTH_S * fps
    cx, cy, cw = gauss_smooth(cx, sig), gauss_smooth(cy, sig), gauss_smooth(cw, 1.5 * sig)
    # cap pan speed
    step = MAX_PAN * pw / fps
    for f in range(1, n):
        cx[f] = cx[f - 1] + np.clip(cx[f] - cx[f - 1], -step, step)
    return cx, cy, cw


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video"); ap.add_argument("--ball-dets", required=True); ap.add_argument("--tracks", required=True)
    ap.add_argument("-o", required=True)
    ap.add_argument("--zoom", type=float, default=1.0, help="1 = normal; 2 = twice as close (crop half as wide), e.g. for marking events")
    a = ap.parse_args()
    cap = cv2.VideoCapture(a.video)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    pw, ph = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    dets = json.loads(Path(a.ball_dets).read_text())
    # ball track in panorama pixels (tracker works on the original panorama; rescale if this video is smaller)
    ball = balltrack.track(dets, players=balltrack.load_players(a.tracks))
    people = load_tracks(a.tracks)
    cx, cy, cw = camera_path(n, fps, pw, ph, ball, people)
    cw = cw / a.zoom
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{OUT_W}x{OUT_H}",
                            "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "23", "-pix_fmt", "yuv420p",
                            "-movflags", "+faststart", a.o], stdin=subprocess.PIPE)
    path = []
    for f in range(n):
        ok, frame = cap.read()
        if not ok:
            break
        w = cw[f]; h = w * OUT_H / OUT_W
        if h > ph:                       # the panorama is short: never crop taller than it
            h = ph; w = h * OUT_W / OUT_H
        x0 = float(np.clip(cx[f] - w / 2, 0, pw - w))
        y0 = float(np.clip(cy[f] - h / 2 - LOOK_UP * h, 0, ph - h))
        M = np.float32([[OUT_W / w, 0, -x0 * OUT_W / w], [0, OUT_H / h, -y0 * OUT_H / h]])
        enc.stdin.write(cv2.warpAffine(frame, M, (OUT_W, OUT_H), flags=cv2.INTER_LINEAR).tobytes())
        path.append([round(x0, 1), round(y0, 1), round(w, 1), round(h, 1)])
    enc.stdin.close(); enc.wait()
    Path(a.o).with_suffix(".path.json").write_text(json.dumps(path))
    print(f"{a.o}: {len(path)} frames, crop width {min(p[2] for p in path):.0f}-{max(p[2] for p in path):.0f} px of {pw}")


if __name__ == "__main__":
    main()
