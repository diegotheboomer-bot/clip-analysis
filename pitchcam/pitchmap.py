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

def detect(video, every=2, model_name="yolo11s.pt"):
    from ultralytics import YOLO

    model = YOLO(model_name)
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
                r = model.track(frame, imgsz=frame.shape[1] // 32 * 32, classes=[0], conf=0.1, persist=True,
                                tracker="bytetrack.yaml", verbose=False)[0]
                people = []
                if r.boxes is not None and len(r.boxes):
                    ids = r.boxes.id.int().tolist() if r.boxes.id is not None else [None] * len(r.boxes)
                    for box, conf, tid in zip(r.boxes.xyxy.tolist(), r.boxes.conf.tolist(), ids):
                        people.append({"id": tid, "box": [round(v, 1) for v in box], "conf": round(conf, 3)})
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


def assign_roles(rows, centres, labels):
    """Role per track = most common label of its detections' colour groups; then football's head counts."""
    X = np.float32([r["desc"] for r in rows])
    grp = np.argmin(((X[:, None, :] - centres[None]) ** 2).sum(-1), axis=1)
    votes = {}
    for r, g in zip(rows, grp):
        votes.setdefault(r["id"], []).append(labels.get(str(int(g)), "none"))
    role = {tid: Counter(v).most_common(1)[0][0] for tid, v in votes.items()}
    kept, by_frame = [], {}
    for r in rows:
        if role[r["id"]] != "none":
            by_frame.setdefault(r["frame"], []).append(r)
    for rs in by_frame.values():
        for rl, cap in MAX_PER_FRAME.items():
            same = sorted((r for r in rs if role[r["id"]] == rl), key=lambda r: -r["conf"])
            kept += same[:cap]  # detections beyond the head count are duplicates or false finds
    for r in kept:
        r["role"] = role[r["id"]]
    return sorted(kept, key=lambda r: (r["frame"], r["id"] or 0))


def smooth_tracks(rows, k=5):
    """Box edges wobble frame to frame, real players don't: average each track over a few detections."""
    tracks = {}
    for r in rows:
        tracks.setdefault(r["id"], []).append(r)
    for tr in tracks.values():
        kk = min(k, len(tr))
        kern = np.ones(kk) / kk
        for key in ("x", "y"):
            v = np.array([r[key] for r in tr])
            v = np.convolve(np.pad(v, (kk // 2, kk - 1 - kk // 2), mode="edge"), kern, "valid")
            for r, val in zip(tr, v):
                r[key] = float(val)


def render(video, points_file, kits_file, scale=8, pad=24):
    base, background, L, W, rows = load_setup(video, points_file)
    labels = json.loads(Path(kits_file).read_text())["groups"]
    centres = np.load(f"{base}.kits/groups.npz")["centres"]
    rows = add_descriptors(video, rows, background)
    rows = assign_roles(rows, centres, labels)
    smooth_tracks(rows)
    with open(f"{base}.positions.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["frame", "time_s", "track_id", "role", "x_m", "y_m"])
        for r in rows:
            w.writerow([r["frame"], r["t"], r["id"], ROLE_NAMES[r["role"]], round(r["x"], 2), round(r["y"], 2)])

    # Dot colour = the real kit colour of that role in this match.
    colours = {}
    for rl in MAX_PER_FRAME:
        cs = [r["colour"] for r in rows if r["role"] == rl]
        if cs:
            colours[rl] = tuple(int(c) for c in np.median(cs, axis=0))
    pitch, P = draw_pitch(L, W, scale, pad)
    by_frame = {}
    for r in rows:
        by_frame.setdefault(r["frame"], []).append(r)
    cap = cv2.VideoCapture(video)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    pw = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)); ph = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    out_w = 1920
    top_h = int(ph * out_w / pw) // 2 * 2
    map_w = int(out_w * 0.6) // 2 * 2
    map_h = int(pitch.shape[0] * map_w / pitch.shape[1]) // 2 * 2
    H_out = top_h + map_h + 20
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{out_w}x{H_out}",
                            "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
                            "-pix_fmt", "yuv420p", "-movflags", "+faststart", f"{base}.map.mp4"], stdin=subprocess.PIPE)
    trail, last, n = {}, [], 0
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
                cv2.polylines(m, [pts], False, col, 2, cv2.LINE_AA)
            cv2.circle(m, P(r["x"], r["y"]), 9, col, -1, cv2.LINE_AA)
            cv2.circle(m, P(r["x"], r["y"]), 9, (0, 0, 0), 1, cv2.LINE_AA)
            if r["role"] == "referee":
                cv2.circle(m, P(r["x"], r["y"]), 13, (255, 255, 255), 1, cv2.LINE_AA)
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
    per_frame = Counter(r["frame"] for r in rows)
    counts = {ROLE_NAMES[k]: round(v / max(1, len(per_frame)), 1) for k, v in sorted(Counter(r["role"] for r in rows).items())}
    print(f"Saved {base}.map.mp4 and {base}.positions.csv | average per frame: {counts}")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("detect"); d.add_argument("video"); d.add_argument("--every", type=int, default=2, help="detect on every Nth frame")
    k = sub.add_parser("kits"); k.add_argument("video"); k.add_argument("points"); k.add_argument("--groups", type=int, default=7)
    r = sub.add_parser("render"); r.add_argument("video"); r.add_argument("points"); r.add_argument("kits")
    a = ap.parse_args()
    if a.cmd == "detect":
        detect(a.video, a.every)
    elif a.cmd == "kits":
        kits(a.video, a.points, a.groups)
    else:
        render(a.video, a.points, a.kits)


if __name__ == "__main__":
    main()
