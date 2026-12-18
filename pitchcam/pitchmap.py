"""Players on a 2D pitch, from a stitched panorama video.

    python3 pitchmap.py detect pano.mp4                        -> pano.tracks.jsonl (people + track IDs per frame)
    python3 pitchmap.py kits pano.mp4 points.json              -> pano.kits/ (shirt-colour groups to label)
    python3 pitchmap.py render pano.mp4 points.json kits.json  -> pano.map.mp4 + pano.positions.csv

`points.json` comes from the Pitch Marker page (tap known pitch points on pano.background.jpg), once per
camera setup. `kits.json` comes from the Kit Setup page (say which colour group is which team, keeper,
referee), once per match, so any kit colours work.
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

def detect(video, every=2, model_name="yolo11s.pt", extra_model=None):
    """Find people in every Nth frame, with BoT-SORT track IDs.

    model_name: the player detector (a trained football model in ONNX format, or the general YOLO model).
    extra_model: optional second detector (e.g. the general model) whose boxes are added where the main one found
    nothing - the football model ignores referees, so this keeps the referee. Extra boxes get no track ID and are
    linked on the pitch instead. (Tiled detection was tried and dropped: +0.6% found, twice the false detections.)"""
    from ultralytics import YOLO

    onnx = model_name.endswith(".onnx")
    model = YOLO(model_name, task="detect")
    extra = YOLO(extra_model) if extra_model else None
    tracker = str(Path(__file__).with_name("botsort_pitch.yaml" if not onnx else "botsort_pitch_noreid.yaml"))
    cap = cv2.VideoCapture(video)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    out_path = Path(video).with_suffix(".tracks.jsonl")
    n = 0
    with open(out_path, "w") as out:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            if n % every == 0:
                people = []
                kw = {} if onnx else {"classes": [0]}
                r = model.track(frame, imgsz=frame.shape[1] // 32 * 32, conf=0.1, persist=True, tracker=tracker, verbose=False, **kw)[0]
                boxes = []
                if r.boxes is not None and len(r.boxes):
                    ids = r.boxes.id.int().tolist() if r.boxes.id is not None else [None] * len(r.boxes)
                    for box, conf, tid in zip(r.boxes.xyxy.tolist(), r.boxes.conf.tolist(), ids):
                        people.append({"id": tid, "box": [round(v, 1) for v in box], "conf": round(conf, 3)}); boxes.append(box)
                if extra is not None:
                    e = extra.predict(frame, imgsz=frame.shape[1] // 32 * 32, classes=[0], conf=0.2, verbose=False)[0]
                    for box, conf in zip(e.boxes.xyxy.tolist(), e.boxes.conf.tolist()):
                        if all(iou(box, b) < 0.3 for b in boxes):
                            people.append({"id": None, "box": [round(v, 1) for v in box], "conf": round(conf, 3), "extra": True})
                out.write(json.dumps({"frame": n, "t": round(n / fps, 3), "people": people}) + "\n")
                if n % (every * 50) == 0:
                    print(f"  frame {n}: {len(people)} people", flush=True)
            n += 1
    print("Saved", out_path)


def iou(a, b):
    ix = max(0, min(a[2], b[2]) - max(a[0], b[0])); iy = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    return inter / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter + 1e-9)


# ---------- calibration: panorama pixel -> pitch metres ----------

class Geometry:
    """Undo the stitch: panorama pixel -> (camera, lens-corrected pixel)."""

    def __init__(self, path):
        g = np.load(path)
        self.step = int(g["step"])
        self.size = tuple(int(v) for v in g["size"])
        self.lens_f = float(g["lens_f"])
        # Optional measured lens (focal + fisheye k1..k4) used only for pitch maths; the stitch's own lens_f stays as
        # it is, because the stitch maps already turn panorama pixels into raw camera pixels.
        self.pitch_f = float(g["pitch_lens_f"]) if "pitch_lens_f" in g.files else self.lens_f
        self.pitch_k = np.float64(g["pitch_lens_k"]) if "pitch_lens_k" in g.files else np.zeros(4)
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
        if not self.pitch_f:
            return P
        w, h = self.size
        K = np.array([[self.pitch_f, 0, w / 2], [0, self.pitch_f, h / 2], [0, 0, 1]])
        return cv2.fisheye.undistortPoints(P[:, None].astype(np.float64), K, self.pitch_k, P=K)[:, 0]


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


LINE_POINTS = ("halfway_near", "halfway_line", "near_touchline", "far_touchline", "left_goal_line", "right_goal_line",
               "left_box_front", "right_box_front")


def on_line(name):
    """Points only known to lie somewhere on a pitch line (any number: near_touchline_3, halfway_line_2, ...)."""
    return name.startswith(LINE_POINTS)


def line_resid(name, q, L, W):
    """Distance (m) from pitch position q to the line a traced point belongs to."""
    if name.startswith(("halfway_near", "halfway_line")):
        return q[0]
    if name.startswith("near_touchline"):
        return q[1] + W / 2
    if name.startswith("far_touchline"):
        return q[1] - W / 2
    side = -1 if name.startswith("left") else 1
    x = side * L / 2 - (side * BOX_DEPTH if "_box_" in name else 0)
    return q[0] - x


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
        if len([n for n, _ in o if not on_line(n)]) < 4:
            sys.exit(f"Camera {cam + 1} sees only {len(o)} marked points; it needs at least 4. Mark more points on its side.")

    def init_H(o, L=100, W=64):
        src = np.float64([px for n, px in o if not on_line(n)])
        dst = np.float64([landmark_xy(n, L, W) for n, _ in o if not on_line(n)])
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
                if on_line(n):
                    r.append(line_resid(n, q, L, W))  # only known to lie on that line (corners can be hidden)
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


# ---------- per-match kits ----------

ROLE_NAMES = {"team_a": "Team A", "team_b": "Team B", "keeper_a": "Keeper A", "keeper_b": "Keeper B",
              "referee": "Referee", "none": "Not a player"}
MAX_PER_FRAME = {"team_a": 10, "team_b": 10, "keeper_a": 1, "keeper_b": 1, "referee": 1}  # 11 a side + 1 referee


def shirt_descriptor(frame, box, background):
    """Colour make-up of the upper body (no colours built in): hue histogram for coloured pixels plus
    dark/mid/bright shares for black, grey and white. Only pixels that differ from the empty pitch count."""
    x1, y1, x2, y2 = [int(v) for v in box]
    h, w = y2 - y1, x2 - x1
    ys = slice(max(0, y1 + int(h * 0.12)), max(0, y1 + int(h * 0.5)))
    xs = slice(max(0, x1 + int(w * 0.15)), max(0, x2 - int(w * 0.15)))
    crop = frame[ys, xs]
    if crop.size == 0:
        return None, None
    diff = cv2.absdiff(cv2.cvtColor(crop, cv2.COLOR_BGR2LAB), cv2.cvtColor(background[ys, xs], cv2.COLOR_BGR2LAB))
    fg = (diff.astype(np.int16).sum(axis=2) > 40).ravel()
    if fg.sum() < 6:
        return None, None
    hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV).reshape(-1, 3)[fg].astype(np.int16)
    H, S, V = hsv[:, 0], hsv[:, 1], hsv[:, 2]
    chrom = (S >= 60) & (V >= 50)
    strong = (S[chrom] >= 140).astype(np.int16)  # light vs strong colour (e.g. salmon keeper vs red referee)
    hue = np.bincount((H[chrom] // 10).clip(0, 17) * 2 + strong, minlength=36)
    grey = np.bincount(np.digitize(V[~chrom], [70, 150]), minlength=3)
    vec = np.r_[hue, grey].astype(np.float32)
    vec = np.sqrt(vec / vec.sum())  # square root: compares colour make-ups fairly (Hellinger distance)
    return vec, np.median(crop.reshape(-1, 3)[fg], axis=0)


def pitch_positions(frames, geo, Hs, L, W):
    """Pitch position (metres) of each detection: the point between the feet. Off-pitch people are dropped."""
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
            rows.append({"frame": f["frame"], "t": f["t"], "id": p["id"], "conf": p["conf"], "box": p["box"],
                         "x": float(xy[0]), "y": float(xy[1])})
    return rows


LOOK_PARTS = ((0.0, 0.16), (0.14, 0.5), (0.48, 0.72), (0.7, 1.0))   # head, shirt, shorts, legs/socks


def body_look(frame, box, background):
    """What a player looks like, for telling teammates apart: colour make-up of head (hair, skin), shirt, shorts
    and legs/socks separately. Only pixels that differ from the empty pitch count. None if too little is visible.
    Measured on the test clip: given ~1 s of looks before and after two teammates meet, it picks the right
    pairing 84% of the time, and 98% of the time when the difference is clear (about half the cases)."""
    x1, y1, x2, y2 = [int(v) for v in box]
    h, w = y2 - y1, x2 - x1
    xs = slice(max(0, x1 + int(w * 0.12)), max(0, x2 - int(w * 0.12)))
    out = []
    for a, b in LOOK_PARTS:
        ys = slice(max(0, y1 + int(h * a)), max(0, y1 + int(h * b)))
        img = frame[ys, xs]
        if img.size == 0:
            return None
        fg = (cv2.absdiff(cv2.cvtColor(img, cv2.COLOR_BGR2LAB), cv2.cvtColor(background[ys, xs], cv2.COLOR_BGR2LAB))
              .astype(np.int16).sum(2) > 35).ravel()
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV).reshape(-1, 3)[fg].astype(np.int16)
        if len(hsv) < 3:
            return None
        H, S, V = hsv[:, 0], hsv[:, 1], hsv[:, 2]
        ch = (S >= 50) & (V >= 45)
        v = np.r_[np.bincount((H[ch] // 12).clip(0, 14), minlength=15), np.bincount(np.digitize(V[~ch], [60, 110, 160, 210]), minlength=5),
                  np.bincount(np.digitize(S[ch], [100, 170]), minlength=3)].astype(np.float32)
        out.append(np.sqrt(v / max(v.sum(), 1)))
    return np.concatenate(out)


def add_descriptors(video, rows, background, keep_crops=False):
    by_frame = {}
    for r in rows:
        by_frame.setdefault(r["frame"], []).append(r)
    cap = cv2.VideoCapture(video)
    n = 0
    while by_frame:
        ok, frame = cap.read()
        if not ok:
            break
        for r in by_frame.pop(n, []):
            r["desc"], r["colour"] = shirt_descriptor(frame, r["box"], background)
            r["look"] = body_look(frame, r["box"], background)
            if keep_crops and r["desc"] is not None:
                x1, y1, x2, y2 = [int(v) for v in r["box"]]
                r["crop"] = cv2.resize(frame[max(0, y1 - 3):y2 + 3, max(0, x1 - 3):x2 + 3], (48, 96))
        n += 1
    return [r for r in rows if r.get("desc") is not None]


def load_setup(video, points_file):
    base = Path(video).with_suffix("")
    geo = Geometry(f"{base}.geometry.npz")
    points = {k: v for k, v in json.loads(Path(points_file).read_text())["points"].items() if v}
    background = cv2.imread(f"{base}.background.jpg")
    Hs, L, W = calibrate(points, geo, background)
    frames = [json.loads(l) for l in open(f"{base}.tracks.jsonl")]
    return base, background, L, W, pitch_positions(frames, geo, Hs, L, W)


def kits(video, points_file, groups=7):
    """Group everyone on the pitch by shirt colour and make a page of example crops to label."""
    base, background, L, W, rows = load_setup(video, points_file)
    rows = add_descriptors(video, rows, background, keep_crops=True)
    X = np.float32([r["desc"] for r in rows])
    _, lbl, centres = cv2.kmeans(X, groups, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 100, 1e-4),
                                 8, cv2.KMEANS_PP_CENTERS)
    lbl = lbl.ravel()
    out = Path(f"{base}.kits")
    out.mkdir(exist_ok=True)
    info = []
    for g in np.argsort(-np.bincount(lbl, minlength=groups)):
        idx = np.nonzero(lbl == g)[0]
        d = np.linalg.norm(X[idx] - centres[g], axis=1)
        picks, seen = [], set()
        for i in idx[np.argsort(d)]:  # most typical first, one crop per track
            if rows[i]["id"] not in seen:
                picks.append(i); seen.add(rows[i]["id"])
            if len(picks) == 12:
                break
        cv2.imwrite(str(out / f"group{g}.jpg"), np.hstack([rows[i]["crop"] for i in picks]))
        colour = np.median([rows[i]["colour"] for i in idx], axis=0)
        info.append({"group": int(g), "detections": int(len(idx)), "tracks": len({rows[i]["id"] for i in idx}),
                     "colour": [int(c) for c in colour[::-1]]})  # RGB for the page
    np.savez(out / "groups.npz", centres=centres)
    (out / "groups.json").write_text(json.dumps(info))
    print(f"Saved {len(info)} colour groups to {out}/ - label them with the Kit Setup page")


# ---------- tracking on the pitch ----------

MAX_SPEED = 9.0  # m/s, faster than any amateur sprint: a dot can never jump further than this allows


KEEPER_ZONE = 25.0   # m from the halfway line; a shared keeper colour beyond this counts as that end's keeper
KEEPER_EDGE = 3.0    # m inside the touchline; closer than this a keeper-coloured person is bench staff, not a keeper


def label_detections(rows, centres, labels, keeper_left=None, W=None):
    """Role of each detection from its shirt-colour group (noisy per detection; tracks vote later).

    A label like "keeper_b@right" keeps that colour only in that end (a keeper colour shared with officials or
    bench staff). When both keepers wear the same colour the kit file labels that group "keeper" and names the role of the
    keeper at the left goal ("keeper_left"): such detections are then split by which end they stand in. Staff in
    the same colour along the touchline are dropped (keepers stay near their goal)."""
    X = np.float32([r["desc"] for r in rows])
    grp = np.argmin(((X[:, None, :] - centres[None]) ** 2).sum(-1), axis=1)
    other = {"keeper_a": "keeper_b", "keeper_b": "keeper_a"}
    for r, g in zip(rows, grp):
        r["role"] = labels.get(str(int(g)), "none")
        if "@" in r["role"]:   # e.g. "keeper_b@right": that keeper's colour, accepted only in that end of the pitch
            role, end = r["role"].split("@")
            at_end = abs(r["x"]) >= KEEPER_ZONE and abs(r["y"]) <= W / 2 - KEEPER_EDGE and (r["x"] < 0) == (end == "left")
            r["role"] = role if at_end else "none"
        if r["role"] == "keeper":
            if keeper_left is None or abs(r["x"]) < KEEPER_ZONE or abs(r["y"]) > W / 2 - KEEPER_EDGE:
                r["role"] = "none"
            else:
                r["role"] = keeper_left if r["x"] < 0 else other[keeper_left]
    return [r for r in rows if r["role"] != "none"]


def follow(rows, fps, max_miss=1.0):
    """Frame-to-frame tracking in pitch metres: predict each player's next spot from their velocity, then
    match detections to predictions (Hungarian algorithm). Matches farther than a player could run are refused."""
    from scipy.optimize import linear_sum_assignment

    by_frame = {}
    for r in rows:
        by_frame.setdefault(r["frame"], []).append(r)
    active, finished = [], []
    for f in sorted(by_frame):
        dets = by_frame[f]
        for t in active:
            dt = (f - t["last"]) / fps
            t["pred"] = t["pos"] + t["vel"] * dt
            t["gate"] = 1.2 + MAX_SPEED * dt
        cost = np.full((len(active), len(dets)), 1e6)
        for i, t in enumerate(active):
            for j, d in enumerate(dets):
                dist = np.hypot(d["x"] - t["pred"][0], d["y"] - t["pred"][1])
                if dist <= t["gate"]:
                    cost[i, j] = dist + (0 if d["role"] == t["role_now"] else 2.5)  # kit change is unlikely
        matched_t, matched_d = set(), set()
        if active and dets:
            for i, j in zip(*linear_sum_assignment(cost)):
                if cost[i, j] < 1e6:
                    t, d = active[i], dets[j]
                    dt = (f - t["last"]) / fps
                    new = np.array([d["x"], d["y"]])
                    v = (new - t["pos"]) / dt
                    t["vel"] = 0.6 * t["vel"] + 0.4 * v
                    sp = np.hypot(*t["vel"])
                    if sp > MAX_SPEED:
                        t["vel"] *= MAX_SPEED / sp
                    t["pos"], t["last"], t["role_now"] = new, f, d["role"]
                    t["pts"].append(d)
                    matched_t.add(i); matched_d.add(j)
        still = []
        for i, t in enumerate(active):
            if i in matched_t or (f - t["last"]) / fps <= max_miss:
                still.append(t)
            else:
                finished.append(t)
        active = still
        for j, d in enumerate(dets):
            if j not in matched_d:
                active.append({"pos": np.array([d["x"], d["y"]]), "vel": np.zeros(2), "last": f, "role_now": d["role"], "pts": [d]})
    tracks = finished + active
    for t in tracks:
        t["role"] = Counter(p["role"] for p in t["pts"]).most_common(1)[0][0]
        t["start"], t["end"] = t["pts"][0]["frame"], t["pts"][-1]["frame"]
    return tracks


def pieces_from_ids(rows, fps):
    """Use the tracker's own IDs (BoT-SORT re-identifies players by appearance), split wherever an ID makes a
    physically impossible jump: that is an identity swap, not a run."""
    by_id = {}
    for r in rows:
        by_id.setdefault(r["id"], []).append(r)
    pieces = []
    for pts in by_id.values():
        pts.sort(key=lambda r: r["frame"])
        cur = [pts[0]]
        for a, b in zip(pts, pts[1:]):
            dt = (b["frame"] - a["frame"]) / fps
            if np.hypot(b["x"] - a["x"], b["y"] - a["y"]) > 1.5 + 1.3 * MAX_SPEED * dt:
                pieces.append(cur); cur = []
            cur.append(b)
        pieces.append(cur)
    out = []
    for pts in [q for p in pieces for q in split_on_kit(p)]:
        out.append({"pts": pts, "role": Counter(p["role"] for p in pts).most_common(1)[0][0],
                    "start": pts[0]["frame"], "end": pts[-1]["frame"]})
    return out


def split_on_kit(pts, min_run=5):
    """The tracker sometimes hands an ID from one player to another when they cross (seen: a white player's ID
    carried on by a black one). If the shirt colour changes and stays changed for min_run detections, it's a
    different person from there on: split. Shorter blips are one-off misreadings and stay part of the piece."""
    runs = []
    for p in pts:
        if runs and runs[-1][0] == p["role"]:
            runs[-1][1].append(p)
        else:
            runs.append([p["role"], [p]])
    merged = []
    for role, ps in runs:   # short blips join the stretch before them
        if merged and (len(ps) < min_run or merged[-1][0] == role):
            merged[-1][1].extend(ps)
        else:
            merged.append([role, ps])
    if len(merged) > 1 and len(merged[0][1]) < min_run:   # a short blip at the very start joins the next stretch
        merged[1][1][:0] = merged[0][1]; merged.pop(0)
    return [ps for _, ps in merged]


MIN_PLAYER_CONF = 0.45  # average detector confidence below which a track is not a player (players average ~0.85; a player
                        # half hidden behind another can average ~0.5, so 0.55 threw real players away)
MIN_KEEPER_CONF = 0.3   # keepers stand at the far ends, where the picture is smallest and softest (11 Dec match: the left
                        # keeper averaged 0.45 and vanished). A keeper is already held to one colour near one goal.
SLOTS = {"team_a": 10, "team_b": 10, "keeper_a": 1, "keeper_b": 1, "referee": 1}  # 11 a side + 1 referee


HIDE_DIST = 4.0    # m: someone can only hide a player who is this close to them on the pitch
HIDE_MAX_S = 3.0   # s: after this, a hidden player is treated as lost (can be picked up anywhere they could have run to)
LOST_WAIT_S = 0.0     # s: a leftover detection may take over a lost slot straight away; the reach limit below
                      # (2 m + 7 m/s) already stops it from grabbing someone the player could not have run to
LEFTOVER_TAKES_HIDDEN = True  # a slot waiting "behind" someone can be claimed by a detection within reach: the
                              # player often reappears under a new tracker ID before the hide timer ends
HIDE_SHARE = 0.15 # share of the hidden player's box that the one in front must cover


def hides(front, back):
    """Share of the back box covered by the front box, if the front one is closer to the camera (lower), else 0."""
    if front[3] < back[3] - 0.15 * (back[3] - back[1]):
        return 0.0
    ix = max(0, min(front[2], back[2]) - max(front[0], back[0])); iy = max(0, min(front[3], back[3]) - max(front[1], back[1]))
    share = ix * iy / max(1e-6, (back[2] - back[0]) * (back[3] - back[1]))
    return share if share > HIDE_SHARE else 0.0


def slot_tracking(rows, fps, n_frames, W):
    """Fixed head count tracking: each role gets exactly its number of slots (10 outfield per team, a keeper each,
    one referee). Every detection frame, detections are matched to slots by predicted position (Hungarian
    algorithm); a slot can only take a detection it could physically have run to. A slot nobody matches keeps
    going (estimated) instead of disappearing, so dots never vanish, multiply or teleport."""
    from scipy.optimize import linear_sum_assignment

    by_frame = {}
    for r in rows:
        by_frame.setdefault(r["frame"], []).append(r)
    frames = sorted(by_frame)
    all_slots, review = [], []
    for role, n_slots in SLOTS.items():
        slots = [{"k": k, "pos": None, "vel": np.zeros(2), "last": None, "hist": [], "boxes": [], "dets": []} for k in range(n_slots)]
        for f in frames:
            dets = sorted([r for r in by_frame[f] if r["role"] == role], key=lambda r: -r["conf"])
            uniq = []   # one person boxed twice -> keep the more confident box
            for d in dets:
                if all(iou(d["box"], u["box"]) < 0.6 for u in uniq):   # two players standing close stay two players
                    uniq.append(d)
            everyone = by_frame[f]
            active = [s for s in slots if s["pos"] is not None]
            cost = np.full((len(active), len(uniq)), 1e6)
            for i, sl in enumerate(active):
                dt = (f - sl["last"]) / fps
                pred = sl["pos"] + sl["vel"] * min(dt, 0.4)   # don't let old momentum carry a lost slot away
                gate = min(1.5 + MAX_SPEED * dt, 30.0)
                if sl.get("behind") is not None:   # hidden behind someone: they move together, and reappear next to them
                    occ = next((e for e in everyone if e["id"] is not None and e["id"] == sl["behind"]), None)
                    if occ is None or (f - sl["behind_since"]) / fps > HIDE_MAX_S:
                        sl["behind"] = None   # the one in front is gone, or it's been too long: an ordinary lost player again
                    else:
                        pred = np.array([occ["x"], occ["y"]]) + sl["behind_off"]
                        gate = 3.0
                for j, d in enumerate(uniq):
                    dist = np.hypot(d["x"] - pred[0], d["y"] - pred[1])
                    if dist <= gate:
                        cost[i, j] = dist
            used = set()
            if active and uniq:
                for i, j in zip(*linear_sum_assignment(cost)):
                    if cost[i, j] < 1e6:
                        sl, d = active[i], uniq[j]
                        dt = (f - sl["last"]) / fps
                        new = np.array([d["x"], d["y"]])
                        v = 0.5 * sl["vel"] + 0.5 * (new - sl["pos"]) / dt
                        sp = np.hypot(*v)
                        sl["vel"] = v * (MAX_SPEED / sp) if sp > MAX_SPEED else v
                        sl["pos"], sl["last"] = new, f
                        sl["hist"].append((f, d["x"], d["y"])); sl["boxes"].append((f, d["box"])); sl["dets"].append(d); d["slot"] = f"{role}_{sl['k'] + 1}"
                        sl["behind"] = None
                        used.add(j)
            # Slots that just lost their player: is someone standing in front of them in the picture?
            for sl in active:
                if sl["last"] != f and sl.get("behind") is None and sl["boxes"] and f - sl["boxes"][-1][0] <= 4:
                    mb = sl["boxes"][-1][1]
                    for e in everyone:
                        if e["id"] is not None and hides(e["box"], mb) and np.hypot(e["x"] - sl["pos"][0], e["y"] - sl["pos"][1]) <= HIDE_DIST:
                            sl["behind"], sl["behind_off"], sl["behind_since"] = e["id"], sl["pos"] - np.array([e["x"], e["y"]]), f
                            break
            left = [d for j, d in enumerate(uniq) if j not in used]
            # Leftover people go to a slot nobody has filled yet, else to a slot that lost its player more than a
            # second ago (re-found: its estimated path is redrawn smoothly between the two sightings, no jump).
            for d in left:
                free = [s for s in slots if s["pos"] is None]
                lost = sorted([s for s in slots if s["pos"] is not None and s["last"] != f and (f - s["last"]) / fps > LOST_WAIT_S
                               and (s.get("behind") is None or LEFTOVER_TAKES_HIDDEN)   # someone hidden behind a player waits to reappear next to them
                               and np.hypot(d["x"] - s["pos"][0], d["y"] - s["pos"][1]) <= 2 + 7 * (f - s["last"]) / fps],
                              key=lambda s: np.hypot(d["x"] - s["pos"][0], d["y"] - s["pos"][1]))   # only someone it could have run to
                sl = free[0] if free else (lost[0] if lost else None)
                if sl is None:
                    continue
                if sl["pos"] is not None:
                    sl["vel"] = np.zeros(2)
                sl["pos"], sl["last"] = np.array([d["x"], d["y"]]), f
                sl["hist"].append((f, d["x"], d["y"])); sl["boxes"].append((f, d["box"])); sl["dets"].append(d); d["slot"] = f"{role}_{sl['k'] + 1}"
        fix_swaps(slots, role, fps, review)
        all_slots += [(f"{role}_{sl['k'] + 1}", role, sl) for sl in slots if sl["hist"]]

    # Straight-line paths from the sightings: only used to work out who is hiding whom.
    lin = {}
    for sid, role, sl in all_slots:
        bf = np.array([b[0] for b in sl["boxes"]]); bb = np.array([b[1] for b in sl["boxes"]], float)
        lin[sid] = {"role": role, "fr": np.array([h[0] for h in sl["hist"]]), "xy": np.array([h[1:] for h in sl["hist"]], float),
                    "bf": bf, "bb": bb}
    seen = {sid: set(int(f) for f in q["fr"]) for sid, q in lin.items()}

    def at(sid, f):
        q = lin[sid]
        if f < q["fr"][0]:
            return None
        return np.array([np.interp(f, q["fr"], q["xy"][:, 0]), np.interp(f, q["fr"], q["xy"][:, 1])])

    def box_at(sid, f):
        q = lin[sid]
        if f < q["bf"][0] or f > q["bf"][-1]:
            return None
        return np.array([np.interp(f, q["bf"], q["bb"][:, c]) for c in range(4)])

    # Gaps where someone stands in front of the player (overlapping in the picture, lower = closer to the camera):
    # while hidden, "moving with that person" is a soft hint for where they are.
    hints = {sid: {} for sid in lin}
    for sid, q in lin.items():
        fr = [int(f) for f in q["fr"]]
        for i, a in enumerate(fr):
            b = fr[i + 1] if i + 1 < len(fr) else None
            stop = b if b is not None else n_frames
            if stop - a <= 3:
                continue
            mb, occ, best = box_at(sid, a), None, 0.3
            for o in lin:
                if o == sid or mb is None:
                    continue
                g = next((g for g in range(a, a + 5) if g in seen[o]), None)
                ob = box_at(o, g) if g is not None else None
                if ob is None or at(o, a) is None or not hides(ob, mb) or np.hypot(*(at(o, a) - at(sid, a))) > HIDE_DIST:
                    continue
                overlap = hides(ob, mb)
                if overlap > best:
                    best, occ = overlap, o
            if occ is None:
                continue
            off0, boff0 = at(sid, a) - at(occ, a), (mb - box_at(occ, a)) if box_at(occ, a) is not None else None
            for f in range(a + 1, stop):
                op, ob = at(occ, f), box_at(occ, f)
                if op is None:
                    break
                hints[sid][f] = (op + off0, ob + boff0 if (ob is not None and boff0 is not None) else None)

    # Smooth every frame: real sightings are trusted, the "moving with" hint only loosely (1.5 m), and stretches with
    # neither are bridged by momentum. The smoother runs forwards and backwards, so when a player comes out somewhere
    # other than expected, the whole hidden stretch is re-planned from their speed going in and coming out.
    pos, hidden_boxes = {}, {}
    for sid, q in lin.items():
        role, fr = q["role"], q["fr"]
        last = int(fr[-1])
        end = max([last] + [f for f in hints[sid] if f > last])   # hidden at the end: keep following the hint
        frames = np.arange(int(fr[0]), end + 1)
        obs = np.full((len(frames), 2), np.nan); sig = np.full(len(frames), 1.5)
        for f, h in hints[sid].items():
            if fr[0] <= f <= end:
                obs[f - fr[0]] = h[0]
        for f, (x, y) in zip(fr, q["xy"]):
            obs[int(f) - fr[0]] = (x, y); sig[int(f) - fr[0]] = 0.25 + 0.02 * np.hypot(x, y + W / 2 + 5)
        state = kalman_smooth(frames / fps, obs, sig) if len(frames) > 1 else obs
        span = np.arange(int(fr[0]), n_frames)
        X = np.full(len(span), state[-1, 0]); Y = np.full(len(span), state[-1, 1])   # holds the last spot after the end
        X[:len(frames)], Y[:len(frames)] = state[:, 0], state[:, 1]
        for i in range(1, len(span)):   # safety net: never faster than a sprint between frames
            step = np.hypot(X[i] - X[i - 1], Y[i] - Y[i - 1]); lim = MAX_SPEED / fps
            if step > lim:
                X[i] = X[i - 1] + (X[i] - X[i - 1]) * lim / step; Y[i] = Y[i - 1] + (Y[i] - Y[i - 1]) * lim / step
        gap = nearest_gap(span, fr)
        for f, x, y, g in zip(span, X, Y, gap):
            pos.setdefault(int(f), []).append({"id": sid, "role": role, "x": float(x), "y": float(y), "est": bool(g > 3)})

        # Dashed boxes for hidden moments, smoothed the same way in the picture (centre), size interpolated.
        bf, bb = q["bf"], q["bb"]
        bend = max([int(bf[-1])] + [f for f, h in hints[sid].items() if h[1] is not None and f > bf[-1]])
        bframes = np.arange(int(bf[0]), bend + 1)
        h_px = float(np.median(bb[:, 3] - bb[:, 1]))
        cobs = np.full((len(bframes), 2), np.nan); csig = np.full(len(bframes), 0.5 * h_px)
        for f, h in hints[sid].items():
            if h[1] is not None and bf[0] <= f <= bend:
                cobs[f - bf[0]] = ((h[1][0] + h[1][2]) / 2, (h[1][1] + h[1][3]) / 2)
        for f, bx in zip(bf, bb):
            cobs[int(f) - bf[0]] = ((bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2); csig[int(f) - bf[0]] = 0.05 * h_px
        cen = kalman_smooth(bframes / fps, cobs, csig, accel=3.0 * h_px / 1.8) if len(bframes) > 1 else cobs
        bw = np.interp(bframes, bf, bb[:, 2] - bb[:, 0]); bh = np.interp(bframes, bf, bb[:, 3] - bb[:, 1])
        bgap = nearest_gap(bframes, bf)
        nxt = np.searchsorted(bf, bframes); prv = np.clip(nxt - 1, 0, len(bf) - 1)
        for i, f in enumerate(bframes):
            if bgap[i] <= 2:
                continue
            gap_len = (bf[nxt[i]] - bf[prv[i]]) if nxt[i] < len(bf) else (bend - bf[prv[i]])
            if gap_len > (10 if f in hints[sid] else 4) * fps:   # don't guess boxes for too long
                continue
            cx, cy = cen[i][:2]
            hidden_boxes.setdefault(int(f), []).append({"slot": sid, "role": role,
                                                        "box": [cx - bw[i] / 2, cy - bh[i] / 2, cx + bw[i] / 2, cy + bh[i] / 2]})
    return pos, hidden_boxes, review


MEET_DIST = 2.0     # m: two teammates this close can come out of it with their names swapped
LOOK_N = 15         # sightings (~1 s) compared on each side of a meeting
SWAP_MARGIN = 0.1   # how much better the crossed pairing must look to swap; closer calls go to the review list


def fix_swaps(slots, role, fps, review):
    """Linking after the fact: wherever two same-role slots met (came within MEET_DIST), compare what each looked
    like just before and just after. If the crossed pairing clearly matches better, the names were swapped at the
    meeting: swap them back from there on. Unclear cases are not guessed but listed for review."""
    def path(sl):
        h = np.array(sl["hist"], float)
        return h[:, 0], h[:, 1], h[:, 2]

    def looks(sl, lo, hi, first):
        v = [d["look"] for d in sl["dets"] if lo < d["frame"] < hi and d.get("look") is not None]
        v = v[:LOOK_N] if first else v[-LOOK_N:]
        return np.mean(v, axis=0) if len(v) >= 5 else None

    def meetings():
        out = []
        for i in range(len(slots)):
            for j in range(i + 1, len(slots)):
                a, b = slots[i], slots[j]
                if len(a["hist"]) < 2 or len(b["hist"]) < 2:
                    continue
                fa, xa, ya = path(a); fb, xb, yb = path(b)
                common = np.unique(np.r_[fa, fb]); common = common[(common >= max(fa[0], fb[0])) & (common <= min(fa[-1], fb[-1]))]
                if len(common) == 0:
                    continue
                d = np.hypot(np.interp(common, fa, xa) - np.interp(common, fb, xb), np.interp(common, fa, ya) - np.interp(common, fb, yb))
                close = d < MEET_DIST
                k = 0
                while k < len(close):   # each stretch of being close is one meeting
                    if close[k]:
                        e = k
                        while e + 1 < len(close) and close[e + 1]:
                            e += 1
                        out.append((int(common[k]), int(common[e]), i, j)); k = e + 1
                    else:
                        k += 1
        return sorted(out, key=lambda m: m[1])

    done = set()
    for s_, e_, i, j in meetings():
        a, b = slots[i], slots[j]
        before = (looks(a, s_ - 6 * fps, s_, False), looks(b, s_ - 6 * fps, s_, False))
        after = (looks(a, e_, e_ + 6 * fps, True), looks(b, e_, e_ + 6 * fps, True))
        if any(v is None for v in before + after) or (s_, e_, i, j) in done:
            continue
        straight = np.linalg.norm(after[0] - before[0]) + np.linalg.norm(after[1] - before[1])
        crossed = np.linalg.norm(after[0] - before[1]) + np.linalg.norm(after[1] - before[0])
        margin = (straight - crossed) / (straight + crossed)
        done.add((s_, e_, i, j))
        names = (f"{role}_{a['k'] + 1}", f"{role}_{b['k'] + 1}")
        if margin > SWAP_MARGIN:   # clearly swapped: find where inside the meeting, then exchange everything after
            P, Q = before
            inside = [(d["frame"], np.linalg.norm(d["look"] - P), np.linalg.norm(d["look"] - Q), side)
                      for side, sl in ((0, a), (1, b)) for d in sl["dets"] if s_ <= d["frame"] <= e_ and d.get("look") is not None]
            def misfit(t):   # a's sightings are P up to t and Q after; b's the other way round
                return sum((dp if (f <= t) == (side == 0) else dq) for f, dp, dq, side in inside)
            cut = min([s_ - 1] + sorted({f for f, *_ in inside}), key=misfit)
            for key in ("hist", "boxes", "dets"):
                ta = [x for x in a[key] if (x["frame"] if key == "dets" else x[0]) > cut]
                tb = [x for x in b[key] if (x["frame"] if key == "dets" else x[0]) > cut]
                a[key] = [x for x in a[key] if (x["frame"] if key == "dets" else x[0]) <= cut] + tb
                b[key] = [x for x in b[key] if (x["frame"] if key == "dets" else x[0]) <= cut] + ta
            for sl in (a, b):
                for d in sl["dets"]:
                    d["slot"] = f"{role}_{sl['k'] + 1}"
            review.append({"frame": int(cut), "slots": names, "action": "swapped", "margin": round(float(margin), 3)})
        elif margin > -SWAP_MARGIN:
            review.append({"frame": e_, "slots": names, "action": "unsure", "margin": round(float(margin), 3)})


def nearest_gap(frames, seen):
    """Frames from each of `frames` to the nearest frame in `seen` (sorted). Same result as the full
    |frames x seen| table, without building it (a 28 min half made that table ~9 GB)."""
    seen = np.sort(np.asarray(seen)); i = np.searchsorted(seen, frames).clip(1, len(seen) - 1) if len(seen) > 1 else np.zeros(len(frames), int)
    if len(seen) == 1:
        return np.abs(np.asarray(frames) - seen[0])
    return np.minimum(np.abs(frames - seen[i - 1]), np.abs(frames - seen[i]))


def kalman_smooth(t_s, xy, sigma, accel=3.0):
    """Constant-velocity Kalman filter run forwards, then backwards (Rauch-Tung-Striebel smoother).
    Rows of xy that are NaN have no sighting: the forward pass carries momentum through them and the backward pass
    re-plans that stretch once it knows where the player came out, so the whole gap bends to fit both ends.
    sigma = how far each sighting may be off (metres): far-away sightings are trusted less.
    accel = how sharply a player can change speed (m/s^2)."""
    n = len(t_s)
    F = lambda dt: np.array([[1, 0, dt, 0], [0, 1, 0, dt], [0, 0, 1, 0], [0, 0, 0, 1]])
    def Q(dt):
        q = accel ** 2
        return q * np.array([[dt**4 / 4, 0, dt**3 / 2, 0], [0, dt**4 / 4, 0, dt**3 / 2],
                             [dt**3 / 2, 0, dt**2, 0], [0, dt**3 / 2, 0, dt**2]])
    Hm = np.array([[1., 0, 0, 0], [0, 1., 0, 0]])
    x = np.array([xy[0, 0], xy[0, 1], 0, 0.]); P = np.diag([sigma[0] ** 2] * 2 + [4.0] * 2)
    xs, Ps, xp_s, Pp_s = [], [], [], []
    for i in range(n):
        if i:
            dt = t_s[i] - t_s[i - 1]
            x = F(dt) @ x; P = F(dt) @ P @ F(dt).T + Q(dt)
        xp_s.append(x.copy()); Pp_s.append(P.copy())
        if not np.isnan(xy[i]).any():   # no sighting this frame: keep the prediction (momentum)
            R = np.eye(2) * sigma[i] ** 2
            K = P @ Hm.T @ np.linalg.inv(Hm @ P @ Hm.T + R)
            x = x + K @ (xy[i] - Hm @ x); P = (np.eye(4) - K @ Hm) @ P
        xs.append(x.copy()); Ps.append(P.copy())
    for i in range(n - 2, -1, -1):  # backwards pass uses the future too
        dt = t_s[i + 1] - t_s[i]
        C = Ps[i] @ F(dt).T @ np.linalg.inv(Pp_s[i + 1])
        xs[i] = xs[i] + C @ (xs[i + 1] - xp_s[i + 1])
        Ps[i] = Ps[i] + C @ (Ps[i + 1] - Pp_s[i + 1]) @ C.T
    return np.array(xs)


BOX_COLOURS = {"team_a": (255, 255, 255), "team_b": (255, 200, 0), "keeper_a": (255, 255, 255), "keeper_b": (255, 200, 0),
               "referee": (60, 60, 255)}  # BGR, picked to stand out on grass; keepers share their team's colour


def dashed_rect(frame, p1, p2, col, dash=5):
    (x1, y1), (x2, y2) = p1, p2
    for a, b in (((x1, y1), (x2, y1)), ((x2, y1), (x2, y2)), ((x2, y2), (x1, y2)), ((x1, y2), (x1, y1))):
        n = max(1, int(np.hypot(b[0] - a[0], b[1] - a[1]) // dash))
        for i in range(0, n, 2):
            s0, s1 = i / n, min(1, (i + 1) / n)
            cv2.line(frame, (int(a[0] + (b[0] - a[0]) * s0), int(a[1] + (b[1] - a[1]) * s0)),
                     (int(a[0] + (b[0] - a[0]) * s1), int(a[1] + (b[1] - a[1]) * s1)), col, 1, cv2.LINE_AA)


def draw_boxes(frame, dets, colours, hidden=False):
    """Boxes on the footage: team colour + label for counted people, thin grey for people ignored (not players),
    dashed for hidden players whose position is estimated from their movement."""
    for r in dets:
        x1, y1, x2, y2 = [int(v) for v in r["box"]]
        if r["role"] == "none" or "slot" not in r:
            cv2.rectangle(frame, (x1, y1), (x2, y2), (140, 140, 140), 1)
            continue
        col = colours.get(r["role"], (0, 255, 255))
        team, num = r["slot"].rsplit("_", 1)
        tag = {"team_a": "A", "team_b": "B", "keeper_a": "GK", "keeper_b": "GK", "referee": "REF"}[team] + ("" if team.startswith(("keeper", "ref")) else num)
        if hidden:
            dashed_rect(frame, (x1, y1), (x2, y2), col)
            cv2.putText(frame, tag + "?", (x1, y1 - 3), cv2.FONT_HERSHEY_SIMPLEX, 0.4, col, 1, cv2.LINE_AA)
            continue
        cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 0, 0), 3)
        cv2.rectangle(frame, (x1, y1), (x2, y2), col, 1)
        cv2.putText(frame, tag, (x1, y1 - 3), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 0), 3, cv2.LINE_AA)
        cv2.putText(frame, tag, (x1, y1 - 3), cv2.FONT_HERSHEY_SIMPLEX, 0.4, col, 1, cv2.LINE_AA)


def track(video, points_file, kits_file):
    """Detections -> roles -> fixed-slot tracks. Writes pano.positions.csv and pano.review.json (no videos, so it
    is quick to re-run after a tracking change and then score)."""
    base, background, L, W, rows = load_setup(video, points_file)
    kit = json.loads(Path(kits_file).read_text())
    labels = kit["groups"]
    # a labelling file may carry its own group centres (a new kits run orders the groups differently)
    centres = np.float32(kit["centres"]) if "centres" in kit else np.load(f"{base}.kits/groups.npz")["centres"]
    rows = add_descriptors(video, rows, background)
    rows = label_detections(rows, centres, labels, kit.get("keeper_left"), W)
    cap = cv2.VideoCapture(video)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    n_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    # Short-term identity (tracker IDs, or pitch-space linking for ID-less boxes) only to steady each detection's
    # role: a piece votes on its role, so one odd shirt reading can't flip a player to the other team.
    with_id = [r for r in rows if r["id"] is not None]
    no_id = [r for r in rows if r["id"] is None]
    for piece in (pieces_from_ids(with_id, fps) if with_id else []) + (follow(no_id, fps) if no_id else []):
        mean_conf = float(np.mean([r["conf"] for r in piece["pts"]]))
        for r in piece["pts"]:
            r["role"] = piece["role"]
            if r["id"] is not None and mean_conf < (MIN_KEEPER_CONF if piece["role"].startswith("keeper") else MIN_PLAYER_CONF):
                r["role"] = "none"   # the football model is unsure all along: a coach, steward or passer-by
            if r["id"] is None and piece["role"] != "referee":
                r["role"] = "none"   # the general model only supplies the referee (our model ignores him)
    pos, hidden_boxes, review = slot_tracking([r for r in rows if r["role"] != "none"], fps, n_frames, W)
    Path(f"{base}.review.json").write_text(json.dumps(review, indent=1))
    print(f"Linking: {sum(r['action'] == 'swapped' for r in review)} name swaps fixed by appearance, "
          f"{sum(r['action'] == 'unsure' for r in review)} unclear meetings listed in {base}.review.json")
    ignored = [r for r in rows if r["role"] == "none"]
    print(f"Ignored as not players: {len(ignored)} detections")
    print(f"Tracking: {sum(SLOTS.values())} fixed slots, {len({p['id'] for f in pos.values() for p in f})} in use")
    with open(f"{base}.positions.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["frame", "time_s", "track_id", "role", "x_m", "y_m", "estimated"])
        for f in sorted(pos):
            for p in pos[f]:
                w.writerow([f, round(f / fps, 3), p["id"], ROLE_NAMES[p["role"]], round(p["x"], 2), round(p["y"], 2), int(p["est"])])
    return base, L, W, rows, pos, hidden_boxes, fps


def render(video, points_file, kits_file, scale=8, pad=24, ball_dets=None, ball_model=None):
    base, L, W, rows, pos, hidden_boxes, fps = track(video, points_file, kits_file)
    cap = cv2.VideoCapture(video)
    # Dot colour = the real kit colour of that role in this match.
    colours = {}
    for rl in MAX_PER_FRAME:
        cs = [r["colour"] for r in rows if r["role"] == rl]
        if cs:
            colours[rl] = tuple(int(c) for c in np.median(cs, axis=0))
    for gk, team in (("keeper_a", "team_a"), ("keeper_b", "team_b")):   # keepers shown in their team's colour
        if team in colours:
            colours[gk] = colours[team]
    pitch, P = draw_pitch(L, W, scale, pad)
    pw = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)); ph = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    out_w = 1920
    top_h = int(ph * out_w / pw) // 2 * 2
    map_w = int(out_w * 0.6) // 2 * 2
    map_h = int(pitch.shape[0] * map_w / pitch.shape[1]) // 2 * 2
    H_out = top_h + map_h + 20
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{out_w}x{H_out}",
                            "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
                            "-pix_fmt", "yuv420p", "-movflags", "+faststart", f"{base}.map.mp4"], stdin=subprocess.PIPE)
    det_by_frame, shown = {}, []
    for r in rows:
        det_by_frame.setdefault(r["frame"], []).append(r)
    boxes_enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{pw}x{ph}", "-r", str(fps), "-i", "-",
                                  "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                                  f"{base}.boxes.mp4"], stdin=subprocess.PIPE)
    ball_box, probe = {}, None
    if ball_dets:   # the ball detector's candidates (run_dets.py output): tracked, then one box per frame
        import balltrack
        bd = json.loads(Path(ball_dets).read_text())
        ball_box = balltrack.boxes_per_frame(bd, balltrack.track(bd, players=balltrack.load_players(f"{base}.tracks.jsonl")))
        if ball_model:   # frames between the scanned ones: one tile around the interpolated spot, snap to a real detection
            import balldetect
            probe = balldetect.BallModel(ball_model).probe
    trail, n = {}, 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        if probe and n in ball_box and str(n) not in bd:   # before any boxes are drawn on this frame
            b = ball_box[n]
            ball_box[n] = balltrack.refine(b, probe(frame, (b[0] + b[2]) / 2, (b[1] + b[3]) / 2))
        last = pos.get(n, [])
        for r in last:
            trail.setdefault(r["id"], []).append((r["x"], r["y"]))
            trail[r["id"]] = trail[r["id"]][-40:]
        m = pitch.copy()
        for r in last:
            col = colours[r["role"]]
            pts = np.array([P(x, y) for x, y in trail.get(r["id"], [])], np.int32)
            if len(pts) > 1:
                cv2.polylines(m, [pts], False, col, 2, cv2.LINE_AA)
            if r["est"]:  # not seen right now: position estimated between sightings
                cv2.circle(m, P(r["x"], r["y"]), 8, col, 3, cv2.LINE_AA)
            else:
                cv2.circle(m, P(r["x"], r["y"]), 9, col, -1, cv2.LINE_AA)
                cv2.circle(m, P(r["x"], r["y"]), 9, (0, 0, 0), 1, cv2.LINE_AA)
            if r["role"] == "referee":
                cv2.circle(m, P(r["x"], r["y"]), 13, (255, 255, 255), 1, cv2.LINE_AA)
        if n in det_by_frame:
            shown = det_by_frame[n]
        draw_boxes(frame, shown, BOX_COLOURS)
        draw_boxes(frame, hidden_boxes.get(n, []), BOX_COLOURS, hidden=True)
        if n in ball_box:   # tight 1 px box, right outside the detector's box; green = seen, orange = filled in by the tracker
            bx = ball_box[n]
            cv2.rectangle(frame, (int(round(bx[0])) - 1, int(round(bx[1])) - 1), (int(round(bx[2])) + 1, int(round(bx[3])) + 1), (0, 140, 255) if bx[4] else (0, 255, 0), 1)
        boxes_enc.stdin.write(frame.tobytes())
        canvas = np.full((H_out, out_w, 3), 18, np.uint8)
        canvas[:top_h] = cv2.resize(frame, (out_w, top_h), interpolation=cv2.INTER_AREA)
        x0 = (out_w - map_w) // 2
        canvas[top_h + 10:top_h + 10 + map_h, x0:x0 + map_w] = cv2.resize(m, (map_w, map_h), interpolation=cv2.INTER_AREA)
        for i, (k, col) in enumerate(colours.items()):  # legend
            ly = top_h + 40 + i * 34
            cv2.circle(canvas, (x0 + map_w + 40, ly), 10, col, -1, cv2.LINE_AA)
            cv2.circle(canvas, (x0 + map_w + 40, ly), 10, (120, 120, 120), 1, cv2.LINE_AA)
            cv2.putText(canvas, ROLE_NAMES[k], (x0 + map_w + 60, ly + 6), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (220, 220, 220), 1, cv2.LINE_AA)
        enc.stdin.write(canvas.tobytes())
        n += 1
    enc.stdin.close()
    enc.wait()
    boxes_enc.stdin.close()
    boxes_enc.wait()
    allp = [p for f in pos.values() for p in f]
    counts = {ROLE_NAMES[k]: round(v / max(1, n), 1) for k, v in sorted(Counter(p["role"] for p in allp).items())}
    print(f"Saved {base}.map.mp4 and {base}.positions.csv | average per frame: {counts}")


def score(video, points_file, key_file, max_dist=2.0):
    """Compare pano.positions.csv with a hand-checked answer key: who was found, who was missed, extra dots,
    right role, and how far off the positions are."""
    from scipy.optimize import linear_sum_assignment

    base = Path(video).with_suffix("")
    geo = Geometry(f"{base}.geometry.npz")
    points = {k: v for k, v in json.loads(Path(points_file).read_text())["points"].items() if v}
    import contextlib, io
    with contextlib.redirect_stdout(io.StringIO()):
        Hs, L, W = calibrate(points, geo, cv2.imread(f"{base}.background.jpg"))
    ours = {}
    with open(f"{base}.positions.csv") as fh:
        for r in csv.DictReader(fh):
            ours.setdefault(int(r["frame"]), []).append((float(r["x_m"]), float(r["y_m"]), r["role"]))
    name_to_key = {v: k for k, v in ROLE_NAMES.items()}
    tot = Counter()
    errs = []
    for f in json.loads(Path(key_file).read_text())["frames"]:
        truth = []
        for x, y, role in f["dots"]:
            seen = geo.to_camera([(x, y)])[0]
            if seen:
                q = [Hs[c] @ np.r_[px, 1] for c, px in seen]
                truth.append((*np.mean([v[:2] / v[2] for v in q], axis=0), role))
        mine = ours.get(f["frame"], [])
        tot["truth"] += len(truth); tot["ours"] += len(mine)
        if not truth or not mine:
            continue
        D = np.array([[np.hypot(t[0] - m[0], t[1] - m[1]) for m in mine] for t in truth])
        for i, j in zip(*linear_sum_assignment(D)):
            if D[i, j] <= max_dist:
                tot["found"] += 1; errs.append(D[i, j])
                tot["role_ok"] += name_to_key.get(mine[j][2]) == truth[i][2]
    found = tot["found"]
    print(f"Answer key: {tot['truth']} people in {len(json.loads(Path(key_file).read_text())['frames'])} frames")
    print(f"  found   {found / max(1, tot['truth']):.0%}  ({found} of {tot['truth']}, within {max_dist} m)")
    print(f"  extra   {tot['ours'] - found} dots that match nobody")
    print(f"  role    {tot['role_ok'] / max(1, found):.0%} of found people have the right team/role")
    print(f"  error   {np.median(errs) if errs else float('nan'):.2f} m median position error")
    return {"truth": tot["truth"], "found": found, "extra": tot["ours"] - found, "role_ok": int(tot["role_ok"]),
            "median_err_m": round(float(np.median(errs)), 3) if errs else None}


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("detect"); d.add_argument("video"); d.add_argument("--every", type=int, default=2, help="detect on every Nth frame")
    d.add_argument("--model", default="yolo11s.pt", help="player detector (.onnx football model or YOLO .pt)")
    d.add_argument("--extra-model", help="second detector filling gaps, e.g. yolo11s.pt for the referee")
    k = sub.add_parser("kits"); k.add_argument("video"); k.add_argument("points"); k.add_argument("--groups", type=int, default=7)
    r = sub.add_parser("render"); r.add_argument("video"); r.add_argument("points"); r.add_argument("kits"); r.add_argument("--ball-model", help="ball .onnx: refines the ball box on frames between the scanned ones"); r.add_argument("--ball-dets", help="ball detections json (run_dets output): draws the tracked ball in the boxes video")
    t = sub.add_parser("track", help="positions only (no videos): quick re-run after a tracking change"); t.add_argument("video"); t.add_argument("points"); t.add_argument("kits")
    sc = sub.add_parser("score"); sc.add_argument("video"); sc.add_argument("points"); sc.add_argument("key")
    a = ap.parse_args()
    if a.cmd == "detect":
        detect(a.video, a.every, a.model, a.extra_model)
    elif a.cmd == "kits":
        kits(a.video, a.points, a.groups)
    elif a.cmd == "score":
        score(a.video, a.points, a.key)
    elif a.cmd == "track":
        track(a.video, a.points, a.kits)
    else:
        render(a.video, a.points, a.kits, ball_dets=a.ball_dets, ball_model=a.ball_model)


if __name__ == "__main__":
    main()
