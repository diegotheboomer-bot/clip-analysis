"""Players on a 2D pitch, from a stitched panorama video.

    python3 pitchmap.py detect pano.mp4                 -> pano.tracks.jsonl  (players + track IDs per frame)
    python3 pitchmap.py render pano.mp4 points.json     -> pano.map.mp4 + pano.positions.csv

`points.json` comes from the Pitch Marker page (tap known pitch points on pano.background.jpg).
Needs: pip install ultralytics opencv-python-headless numpy scipy, and ffmpeg.
"""

import argparse
import csv
import json
from collections import Counter
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

BOX_DEPTH, BOX_HALF, SPOT = 16.5, 20.16, 11.0  # fixed penalty-area sizes (metres), same on every 11v11 pitch


# ---------- detect ----------

KIT_CLASSES = ("white", "black", "orange", "yellow", "red")


def shirt_colour(frame, box, background=None):
    """Share of each kit colour on the upper body.

    With the empty-pitch background (fixed camera) only pixels that differ from the empty pitch count,
    so grass is ignored without guessing its colour (a neon-green keeper shirt survives)."""
    x1, y1, x2, y2 = [int(v) for v in box]
    h, w = y2 - y1, x2 - x1
    ys = slice(max(0, y1 + int(h * 0.12)), max(0, y1 + int(h * 0.5)))
    xs = slice(max(0, x1 + int(w * 0.15)), max(0, x2 - int(w * 0.15)))
    crop = frame[ys, xs]
    if crop.size == 0:
        return None
    hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV).reshape(-1, 3).astype(np.int16)
    if background is not None:
        diff = cv2.absdiff(cv2.cvtColor(crop, cv2.COLOR_BGR2LAB), cv2.cvtColor(background[ys, xs], cv2.COLOR_BGR2LAB))
        shirt = (diff.astype(np.int16).sum(axis=2) > 40).ravel()
    else:
        shirt = ~((hsv[:, 0] >= 28) & (hsv[:, 0] <= 95) & (hsv[:, 1] > 35))
    if shirt.sum() < 6:
        return None
    H, S, V = hsv[shirt, 0], hsv[shirt, 1], hsv[shirt, 2]
    warm = (H <= 18) | (H >= 165)
    share = {
        "white": ((S < 70) & (V > 140)).mean(),
        "black": (V < 85).mean(),
        "red": (warm & (S >= 140) & (V > 60)).mean(),               # referee: strong red-orange
        "orange": (warm & (S >= 80) & (S < 140) & (V > 80)).mean(),  # keeper: lighter orange
        "yellow": ((H >= 22) & (H <= 48) & (S > 95) & (V > 115)).mean(),  # keeper: neon yellow-green
    }
    return {k: round(float(v), 3) for k, v in share.items()}


def detect(video, every=2, model_name="yolo11s.pt"):
    from ultralytics import YOLO

    model = YOLO(model_name)
    cap = cv2.VideoCapture(video)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    out_path = Path(video).with_suffix(".tracks.jsonl")
    bg_path = Path(video).with_suffix(".background.jpg")
    background = cv2.imread(str(bg_path)) if bg_path.exists() else None
    n = 0
    with open(out_path, "w") as out:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            if n % every == 0:
                r = model.track(frame, imgsz=frame.shape[1] // 32 * 32, classes=[0], conf=0.1, persist=True,
                                tracker="bytetrack.yaml", verbose=False)[0]
                people = []
                if r.boxes is not None and len(r.boxes):
                    ids = r.boxes.id.int().tolist() if r.boxes.id is not None else [None] * len(r.boxes)
                    for box, conf, tid in zip(r.boxes.xyxy.tolist(), r.boxes.conf.tolist(), ids):
                        people.append({"id": tid, "box": [round(v, 1) for v in box], "conf": round(conf, 3),
                                       "kit": shirt_colour(frame, box, background)})
                out.write(json.dumps({"frame": n, "t": round(n / fps, 3), "people": people}) + "\n")
                if n % (every * 50) == 0:
                    print(f"  frame {n}: {len(people)} people", flush=True)
            n += 1
    print("Saved", out_path)


# ---------- calibration: panorama pixel -> pitch metres ----------

class Geometry:
    """Undo the stitch: panorama pixel -> (camera, lens-corrected pixel)."""

    def __init__(self, path):
        g = np.load(path)
        self.step = int(g["step"])
        self.size = tuple(int(v) for v in g["size"])
        self.lens_f = float(g["lens_f"])
        self.maps = g["maps"]  # [camera, x/y, rows, cols] at 1/step resolution

    def to_camera(self, pts):
        """For each panorama point: list of (camera index, corrected pixel) for cameras that see it."""
        w, h = self.size
        out = []
        for x, y in pts:
            seen = []
            for c in range(self.maps.shape[0]):
                X = cv2.getRectSubPix(self.maps[c, 0], (1, 1), (x / self.step, y / self.step))[0, 0]
                Y = cv2.getRectSubPix(self.maps[c, 1], (1, 1), (x / self.step, y / self.step))[0, 0]
                if 0 <= X < w and 0 <= Y < h:
                    seen.append((c, self.undistort(np.array([[X, Y]]))[0]))
            out.append(seen)
        return out

    def to_camera_many(self, P):
        """Vectorised: for each camera, (mask of points it sees, corrected pixels of those points)."""
        w, h = self.size
        out = []
        for c in range(self.maps.shape[0]):
            n = len(P)
            cols = 1024  # remap needs a 2D grid smaller than 32767 per side
            pad = -n % cols
            mx = np.r_[P[:, 0] / self.step, np.zeros(pad)].astype(np.float32).reshape(-1, cols)
            my = np.r_[P[:, 1] / self.step, np.zeros(pad)].astype(np.float32).reshape(-1, cols)
            X = cv2.remap(self.maps[c, 0], mx, my, cv2.INTER_LINEAR, borderValue=-1e4).ravel()[:n]
            Y = cv2.remap(self.maps[c, 1], mx, my, cv2.INTER_LINEAR, borderValue=-1e4).ravel()[:n]
            ok = (X >= 0) & (X < w) & (Y >= 0) & (Y < h)
            out.append((ok, self.undistort(np.c_[X[ok], Y[ok]]) if ok.any() else np.zeros((0, 2))))
        return out

    def undistort(self, P):
        if not self.lens_f:
            return P
        w, h = self.size
        K = np.array([[self.lens_f, 0, w / 2], [0, self.lens_f, h / 2], [0, 0, 1]])
        return cv2.fisheye.undistortPoints(P[:, None].astype(np.float64), K, np.zeros(4), P=K)[:, 0]


def landmark_xy(name, L, W):
    """Pitch position (metres; centre spot = 0,0; x towards the right goal; y towards the far touchline)."""
    hl, hw = L / 2, W / 2
    fixed = {
        "centre_spot": (0, 0), "halfway_far": (0, hw),
        "far_left_corner": (-hl, hw), "far_right_corner": (hl, hw),
        "near_left_corner": (-hl, -hw), "near_right_corner": (hl, -hw),
        "left_penalty_spot": (-hl + SPOT, 0), "right_penalty_spot": (hl - SPOT, 0),
    }
    if name in fixed:
        return fixed[name]
    side = -1 if name.startswith("left") else 1
    gx = side * hl
    fx = gx - side * BOX_DEPTH
    return {"box_far_goal": (gx, BOX_HALF), "box_far_front": (fx, BOX_HALF),
            "box_near_front": (fx, -BOX_HALF), "box_near_goal": (gx, -BOX_HALF)}[name.split("_", 1)[1]]


def line_targets(L, W):
    """Straight pitch lines used for automatic tracing: (name, axis, value, extent along the other axis)."""
    return [("near touchline", 1, -W / 2, L / 2), ("far touchline", 1, W / 2, L / 2), ("halfway line", 0, 0.0, W / 2),
            ("left goal line", 0, -L / 2, W / 2), ("right goal line", 0, L / 2, W / 2)]


def white_line_pixels(background):
    """Pixels that look like painted white lines on the grass."""
    hsv = cv2.cvtColor(background, cv2.COLOR_BGR2HSV)
    top = cv2.morphologyEx(hsv[..., 2], cv2.MORPH_TOPHAT, np.ones((9, 9), np.uint8))
    grass = cv2.inRange(hsv, (30, 40, 30), (90, 255, 255))
    grass = cv2.dilate(grass, np.ones((15, 15), np.uint8))
    ys, xs = np.nonzero((top > 35) & (hsv[..., 1] < 90) & (grass > 0))
    return np.c_[xs, ys].astype(np.float64)


def calibrate(points, geo, background=None):
    """Fit one ground-plane homography per camera plus the unknown pitch length and width.

    Starts from the marked points, then (if a background picture is given) also traces the
    straight white lines near where the first fit puts them, which tightens areas with few points."""
    from scipy.optimize import least_squares

    names = list(points)
    seen = geo.to_camera([points[n] for n in names])
    ncam = geo.maps.shape[0]
    obs = [[(n, px) for n, s in zip(names, seen) for c, px in s if c == cam] for cam in range(ncam)]
    for cam, o in enumerate(obs):
        if len([n for n, _ in o if n != "halfway_near"]) < 4:
            sys.exit(f"Camera {cam + 1} sees only {len(o)} marked points; it needs at least 4. Mark more points on its side.")

    def init_H(o, L=100, W=64):
        src = np.float64([px for n, px in o if n != "halfway_near"])
        dst = np.float64([landmark_xy(n, L, W) for n, _ in o if n != "halfway_near"])
        H, _ = cv2.findHomography(src, dst)
        return (H / H[2, 2]).ravel()[:8]

    p0 = np.r_[np.concatenate([init_H(o) for o in obs]), 100, 64]

    def resid(p):
        L, W = p[-2:]
        r = []
        for cam, o in enumerate(obs):
            H = np.append(p[8 * cam:8 * cam + 8], 1).reshape(3, 3)
            for n, px in o:
                q = H @ np.r_[px, 1]
                q = q[:2] / q[2]
                if n == "halfway_near":
                    r.append(q[0])  # only known to be on the halfway line
                else:
                    r.extend(q - landmark_xy(n, L, W))
        return np.array(r)

    res = least_squares(resid, p0, loss="soft_l1", f_scale=1.0)
    if background is not None:
        white = white_line_pixels(background)
        white = white[np.linspace(0, len(white) - 1, min(len(white), 60000)).astype(int)]
        cams = geo.to_camera_many(white)
        for band in (0.8, 0.4):
            L, W = res.x[-2:]
            traced = []  # (camera, axis, line index, pixels)
            for cam, (ok, U) in enumerate(cams):
                H = np.append(res.x[8 * cam:8 * cam + 8], 1).reshape(3, 3)
                q = np.c_[U, np.ones(len(U))] @ H.T
                q = q[:, :2] / q[:, 2:3]
                for li, (_, axis, val, ext) in enumerate(line_targets(L, W)):
                    near = (np.abs(q[:, axis] - val) < band) & (np.abs(q[:, 1 - axis]) < ext - 1)
                    if near.sum() > 30:
                        traced.append((cam, axis, li, U[near][::max(1, near.sum() // 300)]))

            def resid_all(p, traced=traced):
                L, W = p[-2:]
                r = [resid(p)]
                for cam, axis, li, U in traced:
                    H = np.append(p[8 * cam:8 * cam + 8], 1).reshape(3, 3)
                    q = np.c_[U, np.ones(len(U))] @ H.T
                    r.append(0.3 * (q[:, axis] / q[:, 2] - line_targets(L, W)[li][2]))
                return np.concatenate(r)
            res = least_squares(resid_all, res.x, loss="soft_l1", f_scale=0.3)
        print("Traced lines: " + ", ".join(sorted({f"{line_targets(0, 0)[li][0]} (camera {cam + 1})" for cam, _, li, _ in traced})))
    L, W = res.x[-2:]
    err = np.abs(resid(res.x))
    print(f"Pitch: {L:.1f} m x {W:.1f} m | point fit error: median {np.median(err):.2f} m, worst {err.max():.2f} m")
    if not (90 <= L <= 120 and 45 <= W <= 90):
        print("Warning: those dimensions are outside the normal 11v11 range; check the marked points.")
    return [np.append(res.x[8 * c:8 * c + 8], 1).reshape(3, 3) for c in range(ncam)], L, W


# ---------- render ----------

def draw_pitch(L, W, scale, pad):
    w, h = int(L * scale + 2 * pad), int(W * scale + 2 * pad)
    img = np.full((h, w, 3), (52, 120, 60), np.uint8)
    for i in range(0, int(L), 10):  # mowing stripes
        if (i // 10) % 2:
            x0 = int(pad + i * scale)
            img[pad:h - pad, x0:min(w - pad, int(x0 + 10 * scale))] = (58, 130, 66)
    P = lambda x, y: (int(pad + (x + L / 2) * scale), int(pad + (W / 2 - y) * scale))
    white = (235, 240, 235)
    cv2.rectangle(img, P(-L / 2, W / 2), P(L / 2, -W / 2), white, 2)
    cv2.line(img, P(0, W / 2), P(0, -W / 2), white, 2)
    cv2.circle(img, P(0, 0), int(9.15 * scale), white, 2)
    for s in (-1, 1):
        g = s * L / 2
        cv2.rectangle(img, P(g, BOX_HALF), P(g - s * BOX_DEPTH, -BOX_HALF), white, 2)
        cv2.rectangle(img, P(g, 9.16), P(g - s * 5.5, -9.16), white, 2)
        cv2.circle(img, P(g - s * SPOT, 0), 3, white, -1)
    return img, P


ROLES = {"white": "white team", "black": "black team", "orange": "goalkeeper (orange)",
         "yellow": "goalkeeper (yellow)", "red": "referee"}
MAX_PER_FRAME = {"white": 10, "black": 10, "orange": 1, "yellow": 1, "red": 1}  # 11 a side incl. keeper, 1 referee


def assign_roles(rows, L):
    """Role per track from its kit colours over all its detections, then football's head counts per frame."""
    tracks = {}
    for r in rows:
        tracks.setdefault(r["id"], []).append(r)
    role = {}
    for tid, tr in tracks.items():
        kits = [r["kit"] for r in tr if r["kit"]]
        if not kits:
            continue
        mean = {k: np.mean([kt[k] for kt in kits]) for k in KIT_CLASSES}
        # Bright kits win even when they cover less of the body (the referee also wears black shorts).
        if mean["yellow"] >= 0.2:
            best = "yellow"
        elif mean["red"] + mean["orange"] >= 0.25:
            best = "red" if mean["red"] >= mean["orange"] else "orange"
        else:
            best = "white" if mean["white"] >= mean["black"] else "black"
        if mean[best] < 0.15 and best in ("white", "black"):
            continue  # no kit colour: not a player (walker, coach, spectator)
        # Referee and orange keeper are close in colour; a keeper stays near a goal, the referee rarely does.
        if best in ("red", "orange") and np.mean([abs(r["x"]) > L / 2 - 20 for r in tr]) > 0.6:
            best = "orange"
        role[tid] = best
    kept = []
    by_frame = {}
    for r in rows:
        if r["id"] in role:
            by_frame.setdefault(r["frame"], []).append(r)
    for f, rs in by_frame.items():
        for rl, cap in MAX_PER_FRAME.items():
            same = sorted((r for r in rs if role[r["id"]] == rl), key=lambda r: -r["conf"])
            kept += same[:cap]  # extra detections beyond the head count are duplicates or false finds
    for r in kept:
        r["role"] = role[r["id"]]
    return sorted(kept, key=lambda r: (r["frame"], r["id"] or 0))


def render(video, points_file, scale=8, pad=24):
    base = Path(video).with_suffix("")
    geo = Geometry(f"{base}.geometry.npz")
    points = {k: v for k, v in json.loads(Path(points_file).read_text())["points"].items() if v}
    bg_path = Path(f"{base}.background.jpg")
    Hs, L, W = calibrate(points, geo, cv2.imread(str(bg_path)) if bg_path.exists() else None)
    frames = [json.loads(l) for l in open(f"{base}.tracks.jsonl")]

    # Pitch position of each detection: the point between the feet.
    rows = []
    for f in frames:
        for p in f["people"]:
            x1, y1, x2, y2 = p["box"]
            seen = geo.to_camera([((x1 + x2) / 2, y2)])[0]
            if not seen:
                continue
            q = [Hs[c] @ np.r_[px, 1] for c, px in seen]
            xy = np.mean([v[:2] / v[2] for v in q], axis=0)
            if abs(xy[0]) > L / 2 + 1.5 or abs(xy[1]) > W / 2 + 1.5:
                continue  # off the pitch: spectators, subs, coaches, people walking past
            rows.append({"frame": f["frame"], "t": f["t"], "id": p["id"], "conf": p["conf"],
                         "x": float(xy[0]), "y": float(xy[1]), "kit": p.get("kit")})
    # Smooth each track over a few detections: box edges wobble frame to frame, real players don't.
    tracks = {}
    for r in rows:
        tracks.setdefault(r["id"], []).append(r)
    for tr in tracks.values():
        xs = np.array([r["x"] for r in tr]); ys = np.array([r["y"] for r in tr])
        k = min(5, len(tr))
        kern = np.ones(k) / k
        xs_s = np.convolve(np.pad(xs, (k // 2, k - 1 - k // 2), mode="edge"), kern, "valid")
        ys_s = np.convolve(np.pad(ys, (k // 2, k - 1 - k // 2), mode="edge"), kern, "valid")
        for r, x, y in zip(tr, xs_s, ys_s):
            r["x"], r["y"] = float(x), float(y)
    rows = assign_roles(rows, L)
    with open(f"{base}.positions.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["frame", "time_s", "track_id", "role", "x_m", "y_m"])
        for r in rows:
            w.writerow([r["frame"], r["t"], r["id"], ROLES[r["role"]], round(r["x"], 2), round(r["y"], 2)])

    pitch, P = draw_pitch(L, W, scale, pad)
    colours = {"white": (245, 245, 245), "black": (35, 35, 35), "orange": (0, 140, 255),
               "yellow": (0, 230, 255), "red": (40, 40, 215)}  # BGR
    by_frame = {}
    for r in rows:
        by_frame.setdefault(r["frame"], []).append(r)
    cap = cv2.VideoCapture(video)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    pw = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)); ph = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    out_w = 1920
    top_h = int(ph * out_w / pw) // 2 * 2
    map_h = int(pitch.shape[0] * (out_w * 0.6) / pitch.shape[1]) // 2 * 2
    map_w = int(out_w * 0.6) // 2 * 2
    H_out = top_h + map_h + 20
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{out_w}x{H_out}",
                            "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
                            "-pix_fmt", "yuv420p", "-movflags", "+faststart", f"{base}.map.mp4"], stdin=subprocess.PIPE)
    trail = {}
    last = []
    n = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        if n in by_frame:
            last = by_frame[n]
            for r in last:
                trail.setdefault(r["id"], []).append((r["x"], r["y"]))
                trail[r["id"]] = trail[r["id"]][-20:]
        m = pitch.copy()
        for r in last:
            col = colours[r["role"]]
            pts = np.array([P(x, y) for x, y in trail.get(r["id"], [])], np.int32)
            if len(pts) > 1:
                cv2.polylines(m, [pts], False, tuple(int(c * 0.7 + 60) for c in col), 2, cv2.LINE_AA)
            cv2.circle(m, P(r["x"], r["y"]), 9, col, -1, cv2.LINE_AA)
            cv2.circle(m, P(r["x"], r["y"]), 9, (0, 0, 0), 1, cv2.LINE_AA)
        canvas = np.full((H_out, out_w, 3), 18, np.uint8)
        canvas[:top_h] = cv2.resize(frame, (out_w, top_h), interpolation=cv2.INTER_AREA)
        x0 = (out_w - map_w) // 2
        canvas[top_h + 10:top_h + 10 + map_h, x0:x0 + map_w] = cv2.resize(m, (map_w, map_h), interpolation=cv2.INTER_AREA)
        for i, (k, name) in enumerate(ROLES.items()):  # legend
            ly = top_h + 40 + i * 34
            cv2.circle(canvas, (x0 + map_w + 40, ly), 10, colours[k], -1, cv2.LINE_AA)
            cv2.circle(canvas, (x0 + map_w + 40, ly), 10, (120, 120, 120), 1, cv2.LINE_AA)
            cv2.putText(canvas, name, (x0 + map_w + 60, ly + 6), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (220, 220, 220), 1, cv2.LINE_AA)
        enc.stdin.write(canvas.tobytes())
        n += 1
    enc.stdin.close()
    enc.wait()
    counts = {ROLES[k]: v for k, v in sorted(Counter(r["role"] for r in rows).items())}
    print(f"Saved {base}.map.mp4 and {base}.positions.csv ({len(rows)} positions: {counts})")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("detect"); d.add_argument("video"); d.add_argument("--every", type=int, default=2, help="detect on every Nth frame")
    r = sub.add_parser("render"); r.add_argument("video"); r.add_argument("points")
    a = ap.parse_args()
    if a.cmd == "detect":
        detect(a.video, a.every)
    else:
        render(a.video, a.points)


if __name__ == "__main__":
    main()
