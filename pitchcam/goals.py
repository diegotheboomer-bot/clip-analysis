"""Find each goal frame (two posts + crossbar) in the panorama, so a shot can be placed on the goal face.

    python3 pitchcam/goals.py pano5.mp4 pitchcam/testdata/pano5_points.json [-o pano5.goals.json] [--check goals.jpg]

How it works:
- The pitch calibration says where each post stands on the ground: on the goal line, GOAL_W / 2 either side of the
  centre. We map a grid of panorama pixels around each goal to pitch metres and take the pixel nearest each post base.
- From each base we climb the white post in the background picture, row by row, until the white stops. That top
  is where the crossbar meets the post.
- The four corners (two bases, two tops) give a homography from the panorama to the goal face in metres
  (across: -3.66..3.66 m from the centre, up: 0..2.44 m). A ball seen at the goal line can then be placed on it.

- A full 3D camera (position, direction, focal length) is fitted to each camera's ground calibration. Checked on the
  test clip: fitted to the ground lines only, it puts the crossbar corners within ~3 px (~0.2 m) of the traced ones.
  With it, a shot's flight after the kick is fitted as a parabola (gravity only, no drag or spin) to the ball's
  pixels, which gives where it crosses the goal line: across AND height.

Known limits: the goal face is a vertical plane, so the homography is only right for a ball that is AT the goal
line (crossing it, or stopped there by the keeper). A ball still in flight in front of the goal projects onto the
face higher than it really is. Youth goals are smaller; GOAL_W / GOAL_H assume full size and only scale the drawing.
"""
import argparse
import json
from pathlib import Path

import cv2
import numpy as np

import pitchmap

GOAL_W = 7.32       # m between the posts (Laws of the Game, 11v11)
GOAL_H = 2.44       # m under the crossbar
POST_TOPHAT = 22    # a post is a thin bright line: this much brighter than the pixels 4 px either side of it
POST_SAT = 90       # ...and white/grey, not green (HSV saturation below this)
CLIMB_DX = 2        # px: from one row to the next the post may move this much sideways (posts lean in the panorama)
CLIMB_GAP = 3       # rows: a gap this long (net knot, video compression) does not end the post
SEARCH_PX = 12      # px: look for the post this far around where the calibration puts its base (calibration ~0.3-1 m off)
MIN_POST_PX = 12    # px: a shorter white run is not a post


def pitch_coords(geo, Hs, px):
    """Pitch metres for an array of panorama pixels (mean over the cameras that see each pixel)."""
    acc = np.zeros((len(px), 2))
    n = np.zeros(len(px))
    for cam, (ok, U) in enumerate(geo.to_camera_many(px.astype(np.float64))):
        if not ok.any():
            continue
        q = np.c_[U, np.ones(len(U))] @ Hs[cam].T
        acc[ok] += q[:, :2] / q[:, 2:3]
        n[ok] += 1
    out = np.full((len(px), 2), np.nan)
    out[n > 0] = acc[n > 0] / n[n > 0, None]
    return out


def base_pixel(geo, Hs, target, box):
    """Panorama pixel whose ground point is nearest `target` (metres), searched inside box (x0, y0, x1, y1)."""
    x0, y0, x1, y1 = box
    xs, ys = np.meshgrid(np.arange(x0, x1, 2), np.arange(y0, y1, 2))
    px = np.c_[xs.ravel(), ys.ravel()]
    m = pitch_coords(geo, Hs, px)
    d = np.hypot(m[:, 0] - target[0], m[:, 1] - target[1])
    i = int(np.nanargmin(d))
    return px[i].astype(float), float(d[i])


def post_mask(bg):
    """Thin bright, non-green, roughly vertical lines (posts). Horizontal lines (goal line, crossbar) mostly drop out
    because the brightness is compared with the pixels beside it, not above and below it."""
    hsv = cv2.cvtColor(bg, cv2.COLOR_BGR2HSV)
    th = cv2.morphologyEx(hsv[..., 2], cv2.MORPH_TOPHAT, np.ones((1, 9), np.uint8))
    return ((th > POST_TOPHAT) & (hsv[..., 1] < POST_SAT)).astype(np.uint8)


def climb_from(mask, x, y):
    """Follow a white run upwards from (x, y). Returns the pixels on it, bottom first."""
    h, w = mask.shape
    path, gap = [], 0
    for yy in range(int(y), max(0, int(y) - 400), -1):
        lo, hi = max(0, int(round(x)) - CLIMB_DX), min(w, int(round(x)) + CLIMB_DX + 1)
        cols = np.nonzero(mask[yy, lo:hi])[0]
        if len(cols):
            x = lo + cols.mean()
            path.append((float(x), yy))
            gap = 0
        elif path:
            gap += 1
            if gap > CLIMB_GAP:
                break
    return path


def find_post(mask, base):
    """The post nearest where the calibration puts its base: try every start within SEARCH_PX, keep the run that is
    long and whose bottom is close to the predicted base. Returns (bottom, top, length in px) or None."""
    bx, by = base
    best = None
    for x in range(int(bx) - SEARCH_PX, int(bx) + SEARCH_PX + 1):
        for y in range(int(by) + SEARCH_PX // 2, int(by) - SEARCH_PX // 2, -2):
            if not mask[y, x]:
                continue
            p = climb_from(mask, x, y)
            if len(p) < MIN_POST_PX:
                continue
            score = len(p) - 2 * np.hypot(p[0][0] - bx, p[0][1] - by)
            if best is None or score > best[0]:
                best = (score, p)
    if not best:
        return None
    p = best[1]
    return p[0], p[-1], len(p)


def find_goals(video, points_file):
    base = Path(video).with_suffix("")
    geo = pitchmap.Geometry(f"{base}.geometry.npz")
    pts = {k: v for k, v in json.loads(Path(points_file).read_text())["points"].items() if v}
    bg = cv2.imread(f"{base}.background.jpg")
    Hs, L, W = pitchmap.calibrate(pts, geo, bg)
    mask = post_mask(bg)
    hsv = cv2.cvtColor(bg, cv2.COLOR_BGR2HSV)
    white = (cv2.morphologyEx(hsv[..., 2], cv2.MORPH_TOPHAT, np.ones((9, 9), np.uint8)) > POST_TOPHAT).astype(np.uint8)
    goals = {}
    for side, sign in (("left", -1), ("right", 1)):
        a, b = pts.get(f"{side}_box_far_goal"), pts.get(f"{side}_box_near_goal")
        if not (a and b):
            continue
        x0, x1 = int(min(a[0], b[0])) - 60, int(max(a[0], b[0])) + 60
        y0, y1 = int(min(a[1], b[1])) - 60, int(max(a[1], b[1])) + 60
        gx = sign * L / 2
        corners = {}
        for name, gy in (("near", -GOAL_W / 2), ("far", GOAL_W / 2)):
            px, err = base_pixel(geo, Hs, (gx, gy), (x0, y0, x1, y1))
            post = find_post(mask, px)
            r = lambda p: [round(float(p[0]), 1), round(float(p[1]), 1)]
            corners[name] = dict(predicted=r(px), base=r(post[0]) if post else r(px), top=r(post[1]) if post else None,
                                 post_px=post[2] if post else 0, off_px=round(float(np.hypot(*(np.array(post[0]) - px))), 1) if post else None)
        ok = all(c["top"] for c in corners.values())
        g = dict(side=side, x_m=round(gx, 2), corners=corners, found=ok)
        if ok:
            src = np.float32([corners["near"]["base"], corners["far"]["base"], corners["far"]["top"], corners["near"]["top"]])
            dst = np.float32([[-GOAL_W / 2, 0], [GOAL_W / 2, 0], [GOAL_W / 2, GOAL_H], [-GOAL_W / 2, GOAL_H]])
            g["face_H"] = cv2.getPerspectiveTransform(src, dst).round(8).tolist()
            # crossbar check: share of white pixels on the straight line between the two tops
            t0, t1 = np.array(corners["near"]["top"]), np.array(corners["far"]["top"])
            n = max(2, int(np.linalg.norm(t1 - t0)))
            on = [white[max(0, int(round(p[1])) - 2):int(round(p[1])) + 3, int(round(p[0]))].any()
                  for p in (t0 + (t1 - t0) * u for u in np.linspace(0, 1, n))]
            g["crossbar_white"] = round(float(np.mean(on)), 2)
        goals[side] = g
    cams = camera_3d(geo, Hs, L, W)
    for g in goals.values():   # check the 3D cameras against the traced crossbar corners (not used in the fit)
        errs = []
        for k, gy in (("near", -GOAL_W / 2), ("far", GOAL_W / 2)):
            if not g["corners"][k]["top"]:
                continue
            for c, px in geo.to_camera([g["corners"][k]["top"]])[0]:
                errs.append(float(np.linalg.norm(project(cams[c], [[g["x_m"], gy, GOAL_H]])[0] - px)))
        g["crossbar_check_px"] = round(max(errs), 1) if errs else None
    return dict(pitch=[round(L, 2), round(W, 2)], goal=[GOAL_W, GOAL_H], goals=goals, cameras=cams)


G = 9.81            # m/s^2
BALL_R = 0.11       # m: ball radius; the ball's centre is this high when it rolls
FIT_MAX_S = 1.5     # s: fit at most this much flight after the kick (bounces and drag make longer fits wrong)
FIT_MIN_PTS = 4     # ball samples needed for a flight fit


def camera_3d(geo, Hs, L, W):
    """Per camera: rvec, tvec, focal length, principal point that reproduce its ground homography.
    Fitted to a grid of pitch points mapped through the homography (exact ground correspondences)."""
    from scipy.optimize import least_squares
    w, h = geo.size
    out = []
    for H in Hs:
        Hi = np.linalg.inv(H)
        P, I = [], []
        for x in np.linspace(-L / 2, L / 2, 23):
            for y in np.linspace(-W / 2, W / 2, 13):
                q = Hi @ np.r_[x, y, 1]
                q = q[:2] / q[2]
                if 0 <= q[0] < w and 0 <= q[1] < h:
                    P.append([x, y, 0.0]); I.append(q)
        P, I = np.float64(P), np.float64(I)
        f0 = geo.lens_f or w
        M = np.linalg.inv(np.array([[f0, 0, w / 2], [0, f0, h / 2], [0, 0, 1]])) @ Hi
        s = 1 / np.mean([np.linalg.norm(M[:, 0]), np.linalg.norm(M[:, 1])])
        s = -s if (s * M[:, 2])[2] < 0 else s
        R = np.c_[s * M[:, 0], s * M[:, 1], np.cross(s * M[:, 0], s * M[:, 1])]
        U, _, Vt = np.linalg.svd(R)
        p0 = np.r_[cv2.Rodrigues(U @ Vt)[0].ravel(), s * M[:, 2], f0, 0, 0]
        sol = least_squares(lambda p: (project(dict(p=p.tolist(), size=[w, h]), P) - I).ravel(), p0, loss="soft_l1", f_scale=2)
        out.append(dict(p=sol.x.round(6).tolist(), size=[w, h]))
    return out


def project(cam, X):
    """3D pitch points (x, y, height up; metres) -> corrected camera pixels."""
    p, (w, h) = np.asarray(cam["p"]), cam["size"]
    K = np.array([[p[6], 0, w / 2 + p[7]], [0, p[6], h / 2 + p[8]], [0, 0, 1]])
    X = np.float64(X).reshape(-1, 3)   # x right, y to the far touchline, height up (x cross y)
    q, _ = cv2.projectPoints(X, p[:3], p[3:6], K, None)
    return q[:, 0]


def flight(cam, start, samples, goal_x):
    """Fit the ball's flight after a kick. start = kick point on the pitch (x, y) in metres; samples = [(seconds
    after the kick, corrected camera pixel)]. Returns dict with the launch velocity, the top height, and where it
    crosses the goal line x = goal_x (across, height), or None if it does not get there going forward."""
    from scipy.optimize import least_squares
    t = np.float64([s for s, _ in samples])
    px = np.float64([p for _, p in samples])
    if len(t) < FIT_MIN_PTS:
        return None
    X0 = np.r_[start, BALL_R]

    def pos(v, tt):
        tt = np.asarray(tt)[:, None]
        return X0 + v * tt + np.c_[np.zeros_like(tt), np.zeros_like(tt), -0.5 * G * tt ** 2]

    # start from the ground-only guess: direction and speed from the first and last sample on the ground plane
    v0 = np.r_[(goal_x - start[0]) / 1.0, 0.0, 3.0]
    sol = least_squares(lambda v: (project(cam, pos(v, t)) - px).ravel(), v0, loss="soft_l1", f_scale=3)
    v = sol.x
    err = float(np.median(np.hypot(*(project(cam, pos(v, t)) - px).T)))
    res = dict(v=v.round(2).tolist(), speed=round(float(np.linalg.norm(v)), 1), fit_px=round(err, 1),
               top=round(float(BALL_R + max(0.0, v[2]) ** 2 / (2 * G)), 2))
    if abs(v[0]) < 1e-6 or (goal_x - start[0]) / v[0] <= 0:
        return res
    tc = (goal_x - start[0]) / v[0]
    c = pos(v, [tc])[0]
    res.update(cross_t=round(float(tc), 2), across=round(float(c[1]), 2), height=round(float(c[2]), 2),
               bounced=bool(c[2] < 0))   # under the ground at the line = it bounced on the way (height unknown)
    return res


def ray_to_plane(cam, px, gx):
    """Camera pixel -> (across, height) where its ray meets the vertical goal-line plane x = gx."""
    p, (w, h) = np.asarray(cam["p"]), cam["size"]
    K = np.array([[p[6], 0, w / 2 + p[7]], [0, p[6], h / 2 + p[8]], [0, 0, 1]])
    R = cv2.Rodrigues(p[:3])[0]
    C = -R.T @ p[3:6]
    d = R.T @ np.linalg.inv(K) @ np.r_[px, 1.0]
    s = (gx - C[0]) / d[0]
    X = C + s * d
    return float(X[1]), float(X[2])


def place_shot(cam, start, samples, gx):
    """Where a shot crosses the goal line, as (across, height) in metres from the goal centre / the ground.
    The flight fit (parabola) is good at WHEN the ball reaches the line but weak at left/right, because the camera
    looks along that direction from the side. So: take the fitted crossing time, read the ball's actual pixel at that
    moment (between the two nearest samples) and intersect its ray with the goal-line plane, where it really is.
    Synthetic test (pano5 camera, 2 px noise, 10 samples/s): across median 0.7 m (90% within 1.9 m), height median
    0.13 m (90% within 0.45 m); the fit alone: across 1.1 m / 3.6 m. Falls back to the fit when the ball is not
    seen around the crossing. Real shots have not been checked yet (the test clip has none)."""
    fit = flight(cam, start, [(t, p) for t, p in samples if t <= FIT_MAX_S], gx)
    if not fit or "cross_t" not in fit:
        return None
    ts = np.float64([t for t, _ in samples])
    i = int(np.searchsorted(ts, fit["cross_t"]))
    out = dict(fit, method="fit")
    if 0 < i < len(ts) and ts[i] - ts[i - 1] <= 0.25:
        u = (fit["cross_t"] - ts[i - 1]) / (ts[i] - ts[i - 1])
        pc = np.asarray(samples[i - 1][1]) * (1 - u) + np.asarray(samples[i][1]) * u
        out["across"], out["height"] = [round(v, 2) for v in ray_to_plane(cam, pc, gx)]
        out["method"] = "seen at the line"
    out["on_target"] = abs(out["across"]) <= GOAL_W / 2 and 0 <= out["height"] <= GOAL_H
    return out


def on_face(goal, px):
    """Panorama pixel -> (across, up) in metres on the goal face; only meaningful for a ball at the goal line."""
    H = np.array(goal["face_H"])
    q = H @ np.r_[px, 1.0]
    return float(q[0] / q[2]), float(q[1] / q[2])


def draw_check(video, res, out):
    bg = cv2.imread(f"{Path(video).with_suffix('')}.background.jpg")
    crops = []
    for g in res["goals"].values():
        c = g["corners"]
        poly = [c["near"]["base"], c["far"]["base"]] + ([c["far"]["top"], c["near"]["top"]] if g["found"] else [])
        P = np.int32(poly)
        img = bg.copy()
        cv2.polylines(img, [P], g["found"], (40, 140, 255), 1, cv2.LINE_AA)
        for p in poly:
            cv2.circle(img, tuple(int(v) for v in p), 3, (40, 140, 255), -1, cv2.LINE_AA)
        x, y = P[:, 0].mean(), P[:, 1].mean()
        x0, y0 = int(max(0, x - 150)), int(max(0, y - 90))
        crops.append(cv2.resize(img[y0:y0 + 180, x0:x0 + 300], (900, 540), interpolation=cv2.INTER_CUBIC))
    cv2.imwrite(out, np.vstack(crops))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("points")
    ap.add_argument("-o", "--out")
    ap.add_argument("--check", help="write a picture of the traced frames")
    a = ap.parse_args()
    res = find_goals(a.video, a.points)
    for g in res["goals"].values():
        c = g["corners"]
        print(f"{g['side']:5s} found={g['found']} | " + " | ".join(
            f"{k} post: base {c[k]['base']} ({c[k]['off_px']} px from the calibration) top {c[k]['top']} ({c[k]['post_px']} px tall)"
            for k in ("near", "far")) + f" | crossbar white {g.get('crossbar_white')} | 3D camera vs crossbar {g.get('crossbar_check_px')} px")
    out = a.out or f"{Path(a.video).with_suffix('')}.goals.json"
    Path(out).write_text(json.dumps(res, indent=1))
    if a.check:
        draw_check(a.video, res, a.check)


if __name__ == "__main__":
    main()
