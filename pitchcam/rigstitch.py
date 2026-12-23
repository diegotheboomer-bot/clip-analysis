"""Fixed-rig stitch for the two Hauk Cam cameras.

The cameras never move inside the case, so the stitch is measured once per rig (`calibrate`) and then applied to
every frame without looking at the picture again (the "straight stitch" ActionStitch and Veo-style rigs use):
lens = focal length f + one radial term k1, plus the 3D rotation between the two cameras. Both cameras are
projected onto one shared cylinder and joined with a fixed straight seam in the middle of the overlap.
Only the colour balance is matched live, because auto exposure differs per camera and per scene.
The live stitch needs only numpy (no OpenCV on the Pi); OpenCV is used for `calibrate` and `video` only.

    python3 pitchcam/rigstitch.py calibrate LEFT.mp4 RIGHT.mp4 -o pitchcam/rig.json
    python3 pitchcam/rigstitch.py video LEFT.mp4 RIGHT.mp4 -o pano.mp4 [--cal pitchcam/rig.json]

On our rig the LEFT view is cam1.mp4 (camera 1) and the RIGHT view is cam0.mp4 (camera 0).
"""
import argparse
import json
import subprocess
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
DEFAULT_CAL = HERE / "rig.json"
SEAM_BLEND_PX = 6      # blend width at the seam; wider blends showed a faint second image where the views disagree
GAIN_RAMP = 700 / 1920  # colour correction fades out over this share of the input width on each side of the seam


def _rodrigues(v):
    """Rotation vector -> matrix (same as cv2.Rodrigues)."""
    v = np.float64(v).ravel()
    t = np.linalg.norm(v)
    if t < 1e-12:
        return np.eye(3)
    k = v / t
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + np.sin(t) * K + (1 - np.cos(t)) * K @ K


def _inner_rect(valid, step=2):
    """Largest axis-aligned rectangle where every pixel is covered by a camera -> (r0, r1, c0, c1)."""
    H, W = valid.shape
    # rows covered per column (lens shapes have no holes inside a column)
    top = np.where(valid.any(0), valid.argmax(0), H)
    bot = np.where(valid.any(0), H - valid[::-1].argmax(0), 0)
    best = (0, 0, H, 0, W)
    for r0 in range(0, H, step):
        ok_top = top <= r0
        for r1 in range(H, r0, -step):
            ok = ok_top & (bot >= r1)
            if not ok.any() or (r1 - r0) * ok.sum() <= best[0]:
                continue
            # longest run of neighbouring columns that cover rows r0..r1
            d = np.diff(np.r_[0, ok.astype(np.int8), 0])
            starts, ends = np.nonzero(d == 1)[0], np.nonzero(d == -1)[0]
            k = np.argmax(ends - starts)
            area = (r1 - r0) * (ends[k] - starts[k])
            if area > best[0]:
                best = (area, r0, r1, starts[k], ends[k])
    return best[1:]


def _rays(p, f, k1, w, h, fish=False):
    x = (p[:, 0] - w / 2) / f
    y = (p[:, 1] - h / 2) / f
    if fish:                                    # wide lens: distance from the centre grows with the angle, r = a (1 + k1 a^2)
        r = np.maximum(np.hypot(x, y), 1e-9)
        a = r.copy()
        for _ in range(8):
            a = a - (a * (1 + k1 * a * a) - r) / (1 + 3 * k1 * a * a)
        return np.c_[x / r * np.sin(a), y / r * np.sin(a), np.cos(a)]
    s = 1 / (1 + k1 * (x * x + y * y))
    v = np.c_[x * s, y * s, np.ones(len(p))]
    return v / np.linalg.norm(v, axis=1, keepdims=True)


def _kabsch(a, b):
    """Rotation R with R @ b ~ a."""
    U, _, Vt = np.linalg.svd(a.T @ b)
    D = np.diag([1, 1, np.sign(np.linalg.det(U @ Vt))])
    return U @ D @ Vt


def measure_lens(frames, board=(9, 6)):
    """The wide lens on its own, from pictures of a chessboard (inner corners) held all over the view, also near the edges.
    The small overlap of the two cameras cannot tell the lens and the angle between the cameras apart, so do this first."""
    import cv2

    h, w = frames[0].shape[:2]
    obj = np.zeros((1, board[0] * board[1], 3), np.float64)
    obj[0, :, :2] = np.mgrid[:board[0], :board[1]].T.reshape(-1, 2)
    pts = []
    for im in frames:
        g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
        ok, c = cv2.findChessboardCorners(g, board, flags=cv2.CALIB_CB_ADAPTIVE_THRESH | cv2.CALIB_CB_NORMALIZE_IMAGE | cv2.CALIB_CB_FAST_CHECK)
        if ok:
            pts.append(cv2.cornerSubPix(g, c, (7, 7), (-1, -1), (3, 40, 1e-3)).reshape(1, -1, 2).astype(np.float64))
    if len(pts) < 8:
        raise RuntimeError(f"the chessboard was found in only {len(pts)} pictures: hold it still, flat, well lit and fully in view")
    from scipy.optimize import least_squares
    F = obj[0]

    def fit(q):                                 # q: f/w, k1, then rotation and position of the board in every picture
        out = []
        for i, p in enumerate(pts):
            r = q[2 + i * 6:8 + i * 6]
            v = F @ _rodrigues(r[:3]).T + r[3:]
            n = np.maximum(np.hypot(v[:, 0], v[:, 1]), 1e-9)
            a = np.arctan2(n, v[:, 2])
            s = q[0] * w * a * (1 + q[1] * a * a) / n
            out.append(np.c_[v[:, 0] * s + w / 2, v[:, 1] * s + h / 2] - p[0])
        return np.concatenate(out).ravel()

    best = None
    for f0 in (.42, .55):
        q = [f0, 0.0]
        for p in pts:                           # first guess of each board position: treat its rays as a flat camera
            d = _rays(p[0], f0 * w, 0, w, h, True)
            m = d.mean(0) / np.linalg.norm(d.mean(0))
            z = np.array([0, 0, 1.0])
            ax = np.cross(z, m)
            t = np.arcsin(min(1, np.linalg.norm(ax)))
            Rm = _rodrigues(ax / max(np.linalg.norm(ax), 1e-9) * t)
            c = d @ Rm                          # turned so the board is straight ahead
            c = c[:, :2] / c[:, 2:]
            _, rv, tv = cv2.solvePnP(obj[0], c, np.eye(3), None)
            v = Rm @ _rodrigues(rv.ravel())
            q += cv2.Rodrigues(v)[0].ravel().tolist() + (Rm @ tv.ravel()).tolist()
        r = least_squares(fit, q, loss="soft_l1", method="trf", x_scale="jac", max_nfev=60)
        if best is None or r.cost < best.cost:
            best = r
    e = float(np.sqrt((best.fun.reshape(-1, 2) ** 2).sum(1).mean()))
    a = _rays(np.float64([[0, h / 2], [w, h / 2]]), best.x[0] * w, best.x[1], w, h, True)
    return {"lens": "fisheye", "f_over_width": float(best.x[0]), "k1": round(float(best.x[1]), 4), "pictures": len(pts), "error_px": round(e, 2),
            "width_deg": round(float(np.degrees(np.arccos(np.clip(a[0] @ a[1], -1, 1)))), 1)}


def calibrate(left_frames, right_frames, lens=None):
    """Lens and rotation from matches pooled over many frame pairs (more frames = more of the overlap covered).
    With `lens` (from measure_lens) only the rotation is fitted."""
    import cv2

    h, w = left_frames[0].shape[:2]
    sift = cv2.SIFT_create(8000)
    PA, PB = [], []
    for A, B in zip(left_frames, right_frames):
        ka, da = sift.detectAndCompute(cv2.cvtColor(A[:, w // 2:], cv2.COLOR_BGR2GRAY), None)
        kb, db = sift.detectAndCompute(cv2.cvtColor(B[:, :w // 2], cv2.COLOR_BGR2GRAY), None)
        if da is None or db is None:
            continue
        for m in cv2.BFMatcher().knnMatch(da, db, 2):
            if len(m) == 2 and m[0].distance < .75 * m[1].distance:
                PA.append((ka[m[0].queryIdx].pt[0] + w // 2, ka[m[0].queryIdx].pt[1]))
                PB.append(kb[m[0].trainIdx].pt)
    PA, PB = np.float64(PA), np.float64(PB)
    if len(PA) < 20:
        raise RuntimeError(f"only {len(PA)} matches in the overlap: film something with detail where the views meet")
    rng = np.random.default_rng(0)
    best = None
    for f in np.arange(0.40, 0.85, 0.025) * w if lens is None else [lens["f_over_width"] * w]:          # focal length as a share of the image width
        for k1 in np.arange(-0.25, 0.26, 0.05) if lens is None else [lens["k1"]]:
            a, b = _rays(PA, f, k1, w, h, lens is not None), _rays(PB, f, k1, w, h, lens is not None)
            top = None
            for _ in range(400):                         # RANSAC: rotation from 3 matches, count matches within 2 px
                s = rng.choice(len(a), 3, replace=False)
                Rm = _kabsch(a[s], b[s])
                ok = f * np.arccos(np.clip((a * (b @ Rm.T)).sum(1), -1, 1)) < 2
                if top is None or ok.sum() > top[0].sum():
                    top = (ok, Rm)
            Rm = _kabsch(a[top[0]], b[top[0]])
            e = f * np.arccos(np.clip((a * (b @ Rm.T)).sum(1), -1, 1))
            ok = e < 2
            score = (ok.sum(), -np.median(e[ok]))
            if best is None or score > best[0]:
                best = (score, f, k1, Rm)
    (n, merr), f, k1, Rm = best
    angle = float(np.degrees(np.arccos((np.trace(Rm) - 1) / 2)))
    return {**({"lens": "fisheye"} if lens else {}), "f_over_width": f / w, "k1": round(float(k1), 4), "rotation": cv2.Rodrigues(Rm)[0].ravel().tolist(),
            "aspect": h / w, "angle_deg": round(angle, 2), "matches": int(n), "median_error_px": round(-merr, 2),
            "calibrated_at_width": w}


class Stitcher:
    """Precomputed lookup tables for one input size; `stitch(left, right)` costs two remaps and a blend."""

    def __init__(self, cal, w, h):
        f, k1 = cal["f_over_width"] * w, cal["k1"]
        Rh = _rodrigues(np.float64(cal["rotation"]) / 2)   # world frame halfway between the cameras
        half = np.arctan(w / 2 / f) * 1.05
        yaw = abs(np.arctan2(Rh[0, 2], Rh[2, 2]))
        th = np.arange(-yaw - half, yaw + half, 1 / f)
        hv = np.arange(-h / 2 / f * 1.1, h / 2 / f * 1.1, 1 / f)
        TH, HV = np.meshgrid(th, hv)
        d = np.stack([np.sin(TH), HV, np.cos(TH)], -1)

        def cam_map(Rw):
            c = d @ Rw.T
            ok = c[..., 2] > 0.05
            x = c[..., 0] / np.maximum(c[..., 2], 1e-6)
            y = c[..., 1] / np.maximum(c[..., 2], 1e-6)
            ru = np.minimum(np.hypot(x, y), 3.0)   # rays far outside the lens: keep the maths finite, masked below
            rd = ru.copy()
            for _ in range(8):   # invert the lens model with Newton steps
                rd = rd - (rd / (1 + k1 * rd ** 2) - ru) / ((1 - k1 * rd ** 2) / (1 + k1 * rd ** 2) ** 2)
            s = np.where(ru > 1e-9, rd / np.maximum(ru, 1e-9), 1)
            X = (x * s * f + w / 2).astype(np.float32)
            Y = (y * s * f + h / 2).astype(np.float32)
            ok &= (X >= 2) & (X < w - 3) & (Y >= 2) & (Y < h - 3)
            X[~ok] = -10
            Y[~ok] = -10
            return X, Y, ok

        # rays_left = Rm rays_right; left camera ray = Rh world, right camera ray = Rh^T world
        XA, YA, ma = cam_map(Rh)
        XB, YB, mb = cam_map(Rh.T)
        r0, r1, c0, c1 = _inner_rect(ma | mb)   # clean rectangle: no black curved edges
        r1 -= (r1 - r0) % 2
        c1 -= (c1 - c0) % 2
        sl = (slice(r0, r1), slice(c0, c1))
        XA, YA, ma, XB, YB, mb = (m[sl] for m in (XA, YA, ma, XB, YB, mb))
        self.size = (ma.shape[1], ma.shape[0])
        ov = ma & mb
        oc = np.nonzero(ov.any(0))[0]
        self.overlap_px = int(oc.max() + 1 - oc.min()) if len(oc) else 0
        mid = (oc.min() + oc.max() + 1) / 2 if len(oc) else ma.shape[1] / 2
        cols = np.arange(ma.shape[1])
        wb = np.clip((cols[None, :] - mid) / SEAM_BLEND_PX + .5, 0, 1).astype(np.float32)
        wB = np.where(mb, np.where(ma, wb, 1), 0).astype(np.float32)[..., None]
        wA = (np.where(ma | mb, 1, 0)[..., None] - wB).astype(np.float32)
        # each camera is only looked up in the columns where it shows (about half the canvas each)
        ca, cb = np.nonzero(wA[..., 0].any(0))[0], np.nonzero(wB[..., 0].any(0))[0]
        self.sa, self.sb = slice(ca[0], ca[-1] + 1), slice(cb[0], cb[-1] + 1)
        self.wA, self.wB = wA[:, self.sa], wB[:, self.sb]
        self.tapsA = self._taps(XA[:, self.sa], YA[:, self.sa], ma[:, self.sa], w)
        self.tapsB = self._taps(XB[:, self.sb], YB[:, self.sb], mb[:, self.sb], w)
        self.ramp = np.clip(1 - np.abs(cols - mid) / (GAIN_RAMP * w), 0, 1).astype(np.float32)[None, :, None]
        ys, xs = np.nonzero(ov)
        keep = np.linspace(0, len(ys) - 1, min(len(ys), 4000)).astype(int) if len(ys) else np.zeros(0, int)
        ys, xs = ys[keep], xs[keep]   # overlap pixels sampled for the colour match
        self.ovA = self._taps(XA[ys, xs][None], YA[ys, xs][None], ma[ys, xs][None], w)
        self.ovB = self._taps(XB[ys, xs][None], YB[ys, xs][None], mb[ys, xs][None], w)
        self.n_ov = len(ys)
        self.gain = np.ones(3, np.float32)
        self.n = 0
        self._gains()

    @staticmethod
    def _taps(X, Y, ok, w):
        """Bilinear lookup precomputed as 4 flat pixel indices + weights (a numpy stand-in for cv2.remap)."""
        x0 = np.floor(np.where(ok, X, 0)).astype(np.int64)
        y0 = np.floor(np.where(ok, Y, 0)).astype(np.int64)
        fx = (np.where(ok, X, 0) - x0).astype(np.float32)[..., None]
        fy = (np.where(ok, Y, 0) - y0).astype(np.float32)[..., None]
        i = y0 * w + x0
        z = ok[..., None].astype(np.float32)
        return [(i, (1 - fx) * (1 - fy) * z), (i + 1, fx * (1 - fy) * z), (i + w, (1 - fx) * fy * z), (i + w + 1, fx * fy * z)]

    @staticmethod
    def _remap(img, taps):
        flat = img.reshape(-1, img.shape[2])
        out = None
        for i, wt in taps:
            v = flat[i] * wt
            out = v if out is None else out + v
        return out

    def _gains(self):
        lg = np.log(self.gain)[None, None]
        self.WA = (np.exp(-0.5 * lg * self.ramp[:, self.sa]) * self.wA).astype(np.float32)
        self.WB = (np.exp(0.5 * lg * self.ramp[:, self.sb]) * self.wB).astype(np.float32)

    def stitch(self, left, right):
        if self.n % 15 == 0 and self.n_ov:   # colour: left/right gain from well-exposed overlap pixels
            a = self._remap(left, self.ovA)[0]
            b = self._remap(right, self.ovB)[0]
            ok = (a.max(1) < 245) & (b.max(1) < 245) & (a.min(1) > 15) & (b.min(1) > 15)
            if ok.sum() > 100:
                g = np.clip(np.median(a[ok], 0) / np.maximum(np.median(b[ok], 0), 1), 0.4, 2.5)
                self.gain = np.float32(self.gain * 0.7 + g * 0.3 if self.n else g)
                self._gains()
        self.n += 1
        out = np.zeros((self.size[1], self.size[0], left.shape[2]), np.float32)
        out[:, self.sa] += self._remap(left, self.tapsA) * self.WA
        out[:, self.sb] += self._remap(right, self.tapsB) * self.WB
        return np.clip(out, 0, 255).astype(np.uint8)


def load(path=DEFAULT_CAL):
    return json.loads(Path(path).read_text())


def _frames(path, count):
    import cv2

    c = cv2.VideoCapture(str(path))
    n = int(c.get(cv2.CAP_PROP_FRAME_COUNT))
    out = []
    for i in np.linspace(0, max(n - 2, 0), count).astype(int):
        c.set(cv2.CAP_PROP_POS_FRAMES, int(i))
        ok, fr = c.read()
        if ok:
            out.append(fr)
    return out


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("calibrate", help="measure the rig from a recording (left and right camera files)")
    c.add_argument("left")
    c.add_argument("right")
    c.add_argument("-o", "--out", default=str(DEFAULT_CAL))
    c.add_argument("--frames", type=int, default=24)
    c.add_argument("--upside-down", action="store_true", help="the cameras are mounted upside down (new case)")
    c.add_argument("--lens", help="file from `lens` (needed for the new camera's wide lens)")
    o = sub.add_parser("lens", help="measure a wide lens from a video of a chessboard moved all over the view")
    o.add_argument("video")
    o.add_argument("-o", "--out", default="lens.json")
    o.add_argument("--board", default="9x6", help="inner corners, e.g. 9x6 for a board of 10 by 7 squares")
    o.add_argument("--frames", type=int, default=30)
    v = sub.add_parser("video", help="stitch a recording with a saved calibration")
    v.add_argument("left")
    v.add_argument("right")
    v.add_argument("-o", "--out", default="pano.mp4")
    v.add_argument("--cal", default=str(DEFAULT_CAL))
    a = ap.parse_args()
    import cv2

    if a.cmd == "calibrate":
        turn = (lambda l: [im[::-1, ::-1].copy() for im in l]) if a.upside_down else list
        cal = calibrate(turn(_frames(a.left, a.frames)), turn(_frames(a.right, a.frames)), json.loads(Path(a.lens).read_text()) if a.lens else None)
        if a.upside_down:
            cal["upside_down"] = True
        Path(a.out).write_text(json.dumps(cal, indent=1) + "\n")
        print(json.dumps(cal))
        return
    if a.cmd == "lens":
        lens = measure_lens(_frames(a.video, a.frames), tuple(map(int, a.board.split("x"))))
        Path(a.out).write_text(json.dumps(lens, indent=1) + "\n")
        print(json.dumps(lens))
        return
    cl, cr = cv2.VideoCapture(a.left), cv2.VideoCapture(a.right)
    w, h, fps = int(cl.get(3)), int(cl.get(4)), cl.get(5) or 30
    st = Stitcher(load(a.cal), w, h)
    W, H = st.size
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(fps),
                            "-i", "-", "-c:v", "libx264", "-crf", "20", "-preset", "veryfast", "-pix_fmt", "yuv420p", a.out],
                           stdin=subprocess.PIPE)
    n = 0
    while True:
        ra, A = cl.read()
        rb, B = cr.read()
        if not (ra and rb):
            break
        enc.stdin.write(st.stitch(A, B).tobytes())
        n += 1
    enc.stdin.close()
    enc.wait()
    print(f"{n} frames, {W}x{H}, overlap {st.overlap_px} px")


if __name__ == "__main__":
    main()
