"""Stitch two side-by-side camera videos into one wide panorama video.

    python3 stitch.py left.mp4 right.mp4 -o pano.mp4

1. Lines the videos up in time: PitchCam's session.json if present, else the audio, or --offset.
2. Builds an empty-pitch picture per camera (median of many frames removes the players).
3. Measures the lens curvature (fisheye) automatically: the right amount of correction is the
   one where the two cameras' matching points agree best. Can be forced with --lens.
4. Works out how the two corrected cameras fit together, once, from the empty-pitch pictures.
5. Every frame, picks a join line that goes around players, so nobody is cut in half or shown twice.

Needs: pip install opencv-python-headless numpy scipy, and ffmpeg.
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

NO_PIXEL = -1e4


# ---------- input ----------

def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height,r_frame_rate:format=duration", "-of", "default=nw=1", path],
                         capture_output=True, text=True, check=True).stdout
    d = dict(l.split("=") for l in out.split())
    num, den = d["r_frame_rate"].split("/")
    return int(d["width"]), int(d["height"]), float(num) / float(den), float(d["duration"])


def audio_offset(a_path, b_path, rate=8000):
    """Seconds the right video is ahead (skip that much of it). Also returns match strength."""
    from scipy.signal import fftconvolve

    def pcm(p):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-vn", "-ac", "1", "-ar", str(rate), "-f", "s16le", "-"],
                             capture_output=True).stdout
        x = np.frombuffer(raw, np.int16).astype(np.float32)
        return x - x.mean() if len(x) else x

    a, b = pcm(a_path), pcm(b_path)
    if len(a) < rate or len(b) < rate:
        return None, 0
    c = fftconvolve(a, b[::-1])
    peak = int(np.argmax(c))
    lag = peak - (len(b) - 1)  # a[n] ~ b[n - lag]
    far = np.abs(np.arange(len(c)) - peak) > rate // 10
    return -lag / rate, c[peak] / np.abs(c[far]).max()


def frame_at(path, t):
    cap = cv2.VideoCapture(path)
    cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
    ok, f = cap.read()
    cap.release()
    return f if ok else None


def reader(path, start, w, h):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{start:.3f}", "-i", path, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    n = w * h * 3
    try:
        while True:
            buf = p.stdout.read(n)
            if len(buf) < n:
                break
            yield np.frombuffer(buf, np.uint8).reshape(h, w, 3)
    finally:
        p.kill()


def synced(frames, start, fps, sync, margin):
    """Right-camera frames re-paired to the left camera when the cameras drift apart in time.
    `sync` = rows of (seconds into the left video, frames the right camera is ahead from then on); `frames` must
    start `margin` frames before the plain --offset pairing so the reader can also step back."""
    from collections import deque
    t, k = sync[:, 0], sync[:, 1].astype(int)
    buf, have = deque(maxlen=2 * margin + 2), -1
    it = iter(frames)
    n = 0
    while True:
        i = np.searchsorted(t, start + n / fps, side="right") - 1
        want = n + margin + (k[max(i, 0)])
        while have < want:
            f = next(it, None)
            if f is None:
                return
            buf.append(f); have += 1
        yield buf[max(0, len(buf) - 1 - (have - want))]
        n += 1


# ---------- lens ----------

def fisheye_maps(f, size):
    """Maps that turn a fisheye frame into a straight-line (rectilinear) one of the same size."""
    w, h = size
    K = np.array([[f, 0, w / 2], [0, f, h / 2], [0, 0, 1]])
    nK = K.copy()
    nK[0, 0] = nK[1, 1] = f * 0.5  # zoomed out so the whole fisheye picture still fits
    return cv2.fisheye.initUndistortRectifyMap(K, np.zeros(4), np.eye(3), nK, size, cv2.CV_32FC1)


def match_points(a, b):
    h = a.shape[0]
    mask = np.zeros(a.shape[:2], np.uint8)
    mask[int(h * 0.2):] = 255  # mostly pitch, skip sky
    sift = cv2.SIFT_create(8000)
    kA, dA = sift.detectAndCompute(cv2.cvtColor(a, cv2.COLOR_BGR2GRAY), mask)
    kB, dB = sift.detectAndCompute(cv2.cvtColor(b, cv2.COLOR_BGR2GRAY), mask)
    if dA is None or dB is None:
        return np.zeros((0, 2)), np.zeros((0, 2))
    good = [m[0] for m in cv2.BFMatcher().knnMatch(dA, dB, k=2) if len(m) == 2 and m[0].distance < 0.7 * m[1].distance]
    return (np.float64([kA[m.queryIdx].pt for m in good]), np.float64([kB[m.trainIdx].pt for m in good]))


def lens_score(pA, pB, f, size):
    """How many matching points one straight-line mapping explains, after correcting with focal f."""
    if f is None:
        uA, uB, tol = pA, pB, 1.5
    else:
        w, h = size
        K = np.array([[f, 0, w / 2], [0, f, h / 2], [0, 0, 1]])
        uA = cv2.fisheye.undistortPoints(pA[:, None], K, np.zeros(4))[:, 0]
        uB = cv2.fisheye.undistortPoints(pB[:, None], K, np.zeros(4))[:, 0]
        tol = 1.5 / f
    best = 0
    for _ in range(3):  # RANSAC is random; take the best of a few runs
        _, inl = cv2.findHomography(uB, uA, cv2.RANSAC, tol, maxIters=5000)
        if inl is not None:
            best = max(best, int(inl.sum()))
    return best


def find_lens(bgA, bgB, size):
    pA, pB = match_points(bgA, bgB)
    if len(pA) < 30:
        print("Lens: too few matching points, no correction")
        return None
    w = size[0]
    candidates = [None] + [w * k for k in (0.35, 0.4, 0.45, 0.5, 0.55, 0.6, 0.7, 0.8, 1.0, 1.3)]
    scores = {f: lens_score(pA, pB, f, size) for f in candidates}
    best = max(scores, key=lambda k: scores[k])
    if best is not None:  # refine around the best value
        for f in np.linspace(best * 0.9, best * 1.1, 9):
            scores[float(f)] = lens_score(pA, pB, float(f), size)
        best = max(scores, key=lambda k: scores[k])
    print(f"Lens: {'no correction' if best is None else f'fisheye f={best:.0f}px'} "
          f"({scores[best]} of {len(pA)} matching points agree; uncorrected: {scores[None]})", flush=True)
    return best


# ---------- geometry ----------

def calibrate(images):
    s = cv2.Stitcher.create(cv2.Stitcher_PANORAMA)
    if s.estimateTransform(images) == cv2.Stitcher_OK and len(s.component()) == 2:
        return s
    return None


def build_maps(s, size, out_width):
    cams = s.cameras()
    aspect = 1 / s.workScale()  # cameras are estimated at a reduced work size
    Ks, Rs = [], []
    for c in cams:
        K = c.K().astype(np.float32)
        K[0, 0] *= aspect; K[1, 1] *= aspect; K[0, 2] *= aspect; K[1, 2] *= aspect
        Ks.append(K)
        Rs.append(c.R.astype(np.float32))
    scale = float(np.median([c.focal for c in cams])) * aspect

    def maps(sc):
        w = cv2.PyRotationWarper("spherical", sc)
        return [w.buildMaps(size, K, R) for K, R in zip(Ks, Rs)]

    m = maps(scale)
    x0 = min(r[0] for r, _, _ in m); x1 = max(r[0] + r[2] for r, _, _ in m)
    return maps(scale * out_width / (x1 - x0))  # rebuild directly at output size (faster per frame)


def canvas_maps(maps, raw_size, lens):
    """One map per camera from the shared, cropped panorama straight to the raw video pixels."""
    x0 = min(r[0] for r, _, _ in maps); y0 = min(r[1] for r, _, _ in maps)
    W = max(r[0] + xm.shape[1] for r, xm, _ in maps) - x0  # maps are 1px larger than the roi
    H = max(r[1] + xm.shape[0] for r, xm, _ in maps) - y0
    full = []
    for r, xm, ym in maps:
        X = np.full((H, W), NO_PIXEL, np.float32); Y = X.copy()
        X[r[1] - y0:r[1] - y0 + xm.shape[0], r[0] - x0:r[0] - x0 + xm.shape[1]] = xm
        Y[r[1] - y0:r[1] - y0 + ym.shape[0], r[0] - x0:r[0] - x0 + ym.shape[1]] = ym
        if lens is not None:  # panorama -> corrected picture -> raw fisheye pixel, in one map
            X, Y = (cv2.remap(m, X, Y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=NO_PIXEL) for m in lens)
        full.append((X, Y))
    masks = [valid_mask(X, Y, raw_size) for X, Y in full]
    t, b, l, r = largest_rect(masks[0] | masks[1])
    b = t + (b - t) // 2 * 2; r = l + (r - l) // 2 * 2  # even size for the video encoder
    return [(X[t:b, l:r].copy(), Y[t:b, l:r].copy()) for X, Y in full]


def valid_mask(X, Y, size, erode=5):
    m = ((X >= 0) & (X <= size[0] - 1) & (Y >= 0) & (Y <= size[1] - 1)).astype(np.uint8)
    return cv2.erode(m, np.ones((erode, erode), np.uint8)) > 0  # drop soft edge pixels


def largest_rect(valid):
    """Shrink the bounding box until every edge row/column is (almost) fully valid."""
    t, b, l, r = 0, valid.shape[0], 0, valid.shape[1]
    while b - t > 10 and r - l > 10:
        bad = {"t": 1 - valid[t, l:r].mean(), "b": 1 - valid[b - 1, l:r].mean(),
               "l": 1 - valid[t:b, l].mean(), "r": 1 - valid[t:b, r - 1].mean()}
        side = max(bad, key=bad.get)
        if bad[side] <= 0.002:
            break
        if side == "t": t += 1
        elif side == "b": b -= 1
        elif side == "l": l += 1
        else: r -= 1
    return t, b, l, r


def warp(f, XY):
    return cv2.remap(f, XY[0], XY[1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)


# ---------- seam ----------

try:  # optional: compiles the join search to machine code (~100x faster than the numpy loop below)
    import numba

    @numba.njit(cache=True)
    def _dp_nb(cost, prev, lam):
        h, w = cost.shape
        acc = np.empty(w, np.float32); nxt = np.empty(w, np.float32); back = np.zeros((h, w), np.int8)
        for c in range(w):
            acc[c] = cost[0, c] + lam * abs(c - prev[0])
        for r in range(1, h):
            for c in range(w):
                b = acc[c]; k = 0
                if c > 0 and acc[c - 1] < b:
                    b = acc[c - 1]; k = -1
                if c < w - 1 and acc[c + 1] < b:
                    b = acc[c + 1]; k = 1
                back[r, c] = k
                nxt[c] = b + cost[r, c] + lam * abs(c - prev[r])
            acc, nxt = nxt, acc
        x = np.empty(h, np.int64); x[h - 1] = np.argmin(acc)
        for r in range(h - 1, 0, -1):
            x[r - 1] = x[r] + back[r, x[r]]
        return x
except ImportError:
    numba = None


def dp_seam(cost, prev, lam):
    """Cheapest top-to-bottom path (moves at most 1px sideways per row), kept near last frame's path."""
    h, w = cost.shape
    if numba is not None:
        p = np.zeros(h, np.int64) if prev is None else np.asarray(prev, np.int64)
        return _dp_nb(np.ascontiguousarray(cost, np.float32), p, np.float32(lam if prev is not None else 0))
    if prev is not None:
        cost = cost + lam * np.abs(np.arange(w, dtype=np.float32)[None, :] - prev[:, None])
    acc = cost[0].copy()
    back = np.zeros((h, w), np.int8)
    cols = np.arange(w)
    inf = np.float32(1e9)
    for r in range(1, h):
        opts = np.vstack([np.r_[inf, acc[:-1]], acc, np.r_[acc[1:], inf]])
        i = opts.argmin(0)
        back[r] = i - 1
        acc = cost[r] + opts[i, cols]
    x = np.empty(h, np.int64)
    x[-1] = int(acc.argmin())
    for r in range(h - 1, 0, -1):
        x[r - 1] = x[r] + back[r, x[r]]
    return x


# ---------- main ----------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("left"); ap.add_argument("right")
    ap.add_argument("-o", "--out", default="pano.mp4")
    ap.add_argument("--offset", type=float, help="seconds the right video is ahead (skip in right). Default: automatic")
    ap.add_argument("--lens", default="auto", help="'auto', 'none', or a fisheye focal length in pixels")
    ap.add_argument("--width", type=int, default=3840, help="panorama width before cropping")
    ap.add_argument("--seconds", type=float, help="only stitch this many seconds")
    ap.add_argument("--calib-seconds", type=float, help="line the cameras up using only this many seconds after --start (light changes over a long match blur the empty-pitch picture)")
    ap.add_argument("--calib-at", type=float, help="start of the line-up window, seconds into the left video (default: --start)")
    ap.add_argument("--fast", action="store_true", help="one fixed join (found on the empty pitch) instead of a new join each frame around players: several times faster, players crossing the join can look cut")
    ap.add_argument("--line", help="straight join instead of one that moves around players: 'X,TILT,BLEND' in panorama pixels "
                    "(join at column X on the top row, X+TILT on the bottom row, blended over BLEND pixels); implies --fast")
    ap.add_argument("--sync", help="file of 'SECONDS FRAMES' rows: from SECONDS into the left video on, the right camera is "
                    "FRAMES frames ahead of --offset (for cameras that drift apart, e.g. dropped frames)")
    ap.add_argument("--pts", nargs=2, metavar=("LEFT_PTS", "RIGHT_PTS"),
                    help="the recorder's camN_pts.txt files: pair frames by their real capture times (exact, handles dropped frames)")
    ap.add_argument("--start", type=float, default=0, help="skip this many seconds at the start of both videos (e.g. while the camera is still being set up)")
    ap.add_argument("--still", help="also save one stitched frame as an image")
    ap.add_argument("--crf", type=int, default=20, help="video quality (lower = better and bigger; 14-16 for a file that is cut again later)")
    a = ap.parse_args()

    wA, hA, fps, durA = probe(a.left)
    wB, hB, _, durB = probe(a.right)
    if (wA, hA) != (wB, hB):
        sys.exit("Both videos must have the same resolution.")
    size = (wA, hA)

    off = a.offset
    sj = Path(a.left).parent / "session.json"  # PitchCam recordings: exact sync from sensor timestamps
    if off is None and sj.exists():
        ts = json.loads(sj.read_text()).get("first_frame_us")
        if ts and len(ts) == 2:
            off = (ts[0] - ts[1]) / 1e6
            print(f"Sync from session.json: right video is {off:+.3f}s ahead", flush=True)
    if off is None:
        off, conf = audio_offset(a.left, a.right)
        if off is None or conf < 2:
            sys.exit("Could not line up the audio. Pass --offset (seconds the right video is ahead).")
        print(f"Audio sync: right video is {off:+.3f}s ahead (match strength {conf:.1f})", flush=True)
    sA, sB = max(0, -off) + a.start, max(0, off) + a.start
    length = min(durA - sA, durB - sB)
    if a.seconds:
        length = min(length, a.seconds)

    # Empty-pitch pictures: the median over many moments removes the moving players.
    span = min(durA - sA, durB - sB, a.calib_seconds or 1e9)
    cA = sA if a.calib_at is None else a.calib_at
    cB = cA + (sB - sA)
    pairs = [(frame_at(a.left, cA + span * (i + 0.5) / 25), frame_at(a.right, cB + span * (i + 0.5) / 25)) for i in range(25)]
    pairs = [p for p in pairs if p[0] is not None and p[1] is not None]
    bgA = np.median(np.stack([p[0] for p in pairs]), axis=0).astype(np.uint8)
    bgB = np.median(np.stack([p[1] for p in pairs]), axis=0).astype(np.uint8)

    f_lens = find_lens(bgA, bgB, size) if a.lens == "auto" else (None if a.lens == "none" else float(a.lens))
    lens = fisheye_maps(f_lens, size) if f_lens else None
    fix = (lambda img: cv2.remap(img, lens[0], lens[1], cv2.INTER_LINEAR)) if lens else (lambda img: img)

    s = calibrate([fix(bgA), fix(bgB)])
    for p in (pairs if s is None else []):
        s = calibrate([fix(p[0]), fix(p[1])])
        if s:
            break
    if s is None:
        sys.exit("Could not find enough overlap between the cameras. Is the same area visible in both?")

    cmaps = canvas_maps(build_maps(s, size, a.width), size, lens)
    mA, mB = (valid_mask(X, Y, size) for X, Y in cmaps)
    ov = mA & mB
    if ov.sum() < 1000:
        sys.exit("The cameras barely overlap; aim them so the middle of the pitch is in both.")
    wA_bg, wB_bg = warp(bgA, cmaps[0]), warp(bgB, cmaps[1])
    gain = (wA_bg[ov].reshape(-1, 3).mean(0) / np.maximum(wB_bg[ov].reshape(-1, 3).mean(0), 1)).astype(np.float32)
    err = cv2.absdiff(cv2.cvtColor(wA_bg, cv2.COLOR_BGR2GRAY), cv2.cvtColor(wB_bg, cv2.COLOR_BGR2GRAY))[ov].mean()
    print(f"Overlap check: average difference {err:.1f}/255 on the empty pitch (lower is better), colour gain {np.round(gain, 2)}")

    oh, ow = mA.shape
    # Saved for pitchmap.py: how panorama pixels map back to each camera, and an empty-pitch picture.
    step = 4
    np.savez_compressed(Path(a.out).with_suffix(".geometry.npz"), step=step, size=np.array(size), lens_f=f_lens or 0.0,
                        pano_shape=np.array([oh, ow]),
                        maps=np.stack([np.stack([X[::step, ::step], Y[::step, ::step]]) for X, Y in cmaps]))
    bg_out = np.where((np.arange(ow)[None, :] < ow // 2)[..., None] & mA[..., None] | ~mB[..., None], wA_bg,
                      np.clip(wB_bg * gain, 0, 255).astype(np.uint8))
    cv2.imwrite(str(Path(a.out).with_suffix(".background.jpg")), bg_out, [cv2.IMWRITE_JPEG_QUALITY, 95])
    cols = np.nonzero(ov.any(0))[0]
    c0, c1 = int(cols.min()), int(cols.max()) + 1  # seam search window
    outside = np.where(ov[:, c0:c1], 0, 1e4).astype(np.float32)
    colgrid = np.arange(ow)[None, :]
    print(f"Panorama {ow}x{oh}, {length:.1f}s at {fps:g} fps", flush=True)

    enc = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{ow}x{oh}", "-r", f"{fps}", "-i", "-",
         "-ss", f"{sA:.3f}", "-t", f"{length:.3f}", "-i", a.left, "-map", "0:v", "-map", "1:a?",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", str(a.crf), "-pix_fmt", "yuv420p", "-c:a", "aac",
         "-movflags", "+faststart", "-shortest", a.out],
        stdin=subprocess.PIPE)

    prev = None
    n_total = int(length * fps)
    readB = lambda: reader(a.right, sB, wB, hB)
    sync = None
    if a.pts:
        # The mp4s are written at a constant frame rate, so frame i sits at i/fps in the file even if the camera
        # dropped frames. The pts files hold each frame's real capture time (seconds since that camera's first frame).
        tA, tB = (np.loadtxt(f, comments="#", ndmin=1) for f in a.pts)
        tB = tB - off  # same clock as the left camera (off = how far the right video is ahead)
        jB = np.clip(np.searchsorted(tB, tA), 1, len(tB) - 1)
        jB -= (tA - tB[jB - 1]) < (tB[jB] - tA)  # nearest right frame for each left frame
        iA = np.arange(len(tA))
        k = jB - (iA + int(round((sB - sA) * fps)))  # frames beyond the plain --offset pairing
        ch = np.r_[0, np.nonzero(np.diff(k))[0] + 1]
        sync = np.c_[iA[ch] / fps, k[ch]]
        print(f"Pairing by capture time: right camera {k.min():+d} to {k.max():+d} frames off the plain pairing", flush=True)
    elif a.sync:
        sync = np.loadtxt(a.sync, ndmin=2)
    if sync is not None:
        margin = int(np.abs(sync[:, 1]).max()) + 2
        back = min(margin / fps, sB)
        readB = lambda: synced(reader(a.right, sB - back, wB, hB), sA, fps, sync, int(round(back * fps)))
    if a.line:
        # Fixed straight join chosen by a person (e.g. on the join-setting page): two remaps and one blend per frame.
        lx, lt, lw = (float(v) for v in a.line.split(","))
        fm = [cv2.convertMaps(X, Y, cv2.CV_16SC2) for X, Y in cmaps]
        lut = np.stack([np.clip(np.arange(256) * g, 0, 255) for g in gain], 1).astype(np.uint8)[:, None, :]
        sx = lx + lt * np.arange(oh)[:, None] / oh
        t = np.clip((colgrid - sx + lw / 2) / max(lw, 1e-6), 0, 1) if lw > 0 else (colgrid >= sx).astype(np.float32)
        t = np.where(~mA, 1, np.where(~mB, 0, t)).astype(np.float32)  # never take a camera where it has no picture
        band = np.nonzero(((t > 0) & (t < 1)).any(0))[0]
        b0, b1 = (int(band.min()), int(band.max()) + 1) if len(band) else (0, 0)
        tB = t[:, b0:b1, None]
        takeB = ((t >= 0.5) * 255).astype(np.uint8)
        for n, (fa, fb) in enumerate(zip(reader(a.left, sA, wA, hA), readB())):
            if n >= n_total:
                break
            A = cv2.remap(fa, fm[0][0], fm[0][1], cv2.INTER_LINEAR)
            B = cv2.LUT(cv2.remap(fb, fm[1][0], fm[1][1], cv2.INTER_LINEAR), lut)
            mix = (A[:, b0:b1] * (1 - tB) + B[:, b0:b1] * tB).astype(np.uint8) if b1 > b0 else None
            out = A
            cv2.copyTo(B, takeB, out)
            if mix is not None:
                out[:, b0:b1] = mix
            enc.stdin.write(out.tobytes())
            if n % int(fps * 5) == 0:
                print(f"  {n / fps:.0f}s / {length:.0f}s", flush=True)
        enc.stdin.close(); enc.wait(); print("Saved", a.out)
        return
    if a.fast:
        # Same join rule as below (a new join each frame, routed where both cameras agree, i.e. around players, kept
        # close to last frame's join so it doesn't jump), but cheaper: fixed-point remaps, the join is searched at half
        # resolution, and only the overlap band is blended. Outside the band each pixel always comes from one camera.
        fm = [cv2.convertMaps(X, Y, cv2.CV_16SC2) for X, Y in cmaps]
        lut = np.stack([np.clip(np.arange(256) * g, 0, 255) for g in gain], 1).astype(np.uint8)[:, None, :]
        b0, b1 = max(0, c0 - 4), min(ow, c1 + 4)
        takeA = ((((colgrid < c0) & mA) | ~mB) * 255).astype(np.uint8)  # outside the band
        out_h = np.ascontiguousarray(outside[::2, ::2])
        bcol = np.arange(b0, b1)[None, :]
        mAb, mBb = mA[:, b0:b1], mB[:, b0:b1]
        # The two cameras differ in brightness near the join (lens vignetting, separate auto exposure), so a sharp
        # join shows as a light/dark line. Fine detail keeps the sharp join (no ghosted players); only the smooth
        # brightness is faded from one camera to the other across the whole overlap.
        ramp = np.clip((c1 - bcol) / max(c1 - c0, 1), 0, 1).astype(np.float32)
        wide = np.broadcast_to(ramp * ramp * (3 - 2 * ramp), mAb.shape)  # 1 = camera A's brightness, 0 = B's
        wide = np.where(~mAb, 0, np.where(~mBb, 1, wide)).astype(np.float32)[..., None]
        LOW = 8  # brightness is measured on a 1/8 size picture, smoothed over ~50 px
        bh, bw = oh, b1 - b0
        sm = (max(bw // LOW, 1), max(bh // LOW, 1))
        mAs = cv2.GaussianBlur(cv2.resize(mAb.astype(np.float32), sm, interpolation=cv2.INTER_AREA), (0, 0), 6)
        mBs = cv2.GaussianBlur(cv2.resize(mBb.astype(np.float32), sm, interpolation=cv2.INTER_AREA), (0, 0), 6)

        def low(img, msk, ms):
            s = cv2.GaussianBlur(cv2.resize(img.astype(np.float32) * msk[..., None], sm, interpolation=cv2.INTER_AREA), (0, 0), 6)
            return s / np.maximum(ms, 1e-3)[..., None]
        diff_ema = None
        for n, (fa, fb) in enumerate(zip(reader(a.left, sA, wA, hA), readB())):
            if n >= n_total:
                break
            A = cv2.remap(fa, fm[0][0], fm[0][1], cv2.INTER_LINEAR)
            B = cv2.LUT(cv2.remap(fb, fm[1][0], fm[1][1], cv2.INTER_LINEAR), lut)
            gA = cv2.cvtColor(A[::2, c0:c1:2], cv2.COLOR_BGR2GRAY); gB = cv2.cvtColor(B[::2, c0:c1:2], cv2.COLOR_BGR2GRAY)
            cost = cv2.GaussianBlur(cv2.absdiff(gA, gB).astype(np.float32), (0, 0), 1.5) + out_h[:gA.shape[0], :gA.shape[1]]
            seam_h = dp_seam(cost, prev, lam=0.3)
            prev = seam_h
            seam = np.repeat(seam_h * 2 + c0, 2)[:oh]
            useA = ((bcol < seam[:, None]) & mAb) | ~mBb
            w3 = cv2.blur(useA.astype(np.float32), (5, 5))[..., None]
            Ab, Bb = A[:, b0:b1], B[:, b0:b1]
            # brightness gap between the cameras; capped so a player seen in one camera only can't leave a smudge,
            # and eased over ~1 s so it doesn't flicker
            d = np.clip(low(Ab, mAb, mAs) - low(Bb, mBb, mBs), -90, 90)
            diff_ema = d if diff_ema is None else 0.9 * diff_ema + 0.1 * d
            dfull = cv2.resize(diff_ema, (bw, bh), interpolation=cv2.INTER_LINEAR)
            band = np.clip(Ab * w3 + Bb * (1 - w3) + dfull * (wide - w3), 0, 255).astype(np.uint8)
            out = B
            cv2.copyTo(A, takeA, out)  # in place, much cheaper than building a new frame
            out[:, b0:b1] = band
            if n == 0 and a.still:
                cv2.imwrite(a.still, out)
            enc.stdin.write(out.tobytes())
            if n % int(fps * 5) == 0:
                print(f"  {n / fps:.0f}s / {length:.0f}s", flush=True)
        enc.stdin.close(); enc.wait(); print("Saved", a.out)
        return
    for n, (fa, fb) in enumerate(zip(reader(a.left, sA, wA, hA), readB())):
        if n >= n_total:
            break
        A = warp(fa, cmaps[0])
        B = np.clip(warp(fb, cmaps[1]) * gain, 0, 255).astype(np.uint8)
        # The join goes where the two cameras agree, i.e. around players instead of through them.
        diff = cv2.absdiff(cv2.cvtColor(A[:, c0:c1], cv2.COLOR_BGR2GRAY), cv2.cvtColor(B[:, c0:c1], cv2.COLOR_BGR2GRAY))
        cost = cv2.GaussianBlur(diff.astype(np.float32), (0, 0), 3) + outside
        seam = dp_seam(cost, prev, lam=0.3)
        prev = seam
        useA = colgrid < (seam + c0)[:, None]
        useA = (useA & mA) | ~mB  # never take a camera where it has no picture
        wgt = cv2.blur(useA.astype(np.float32), (7, 7))[..., None]
        out = (A * wgt + B * (1 - wgt)).astype(np.uint8)
        if n == 0 and a.still:
            cv2.imwrite(a.still, out)
        enc.stdin.write(out.tobytes())
        if n % int(fps * 5) == 0:
            print(f"  {n / fps:.0f}s / {length:.0f}s", flush=True)
    enc.stdin.close()
    enc.wait()
    print("Saved", a.out)


if __name__ == "__main__":
    main()
