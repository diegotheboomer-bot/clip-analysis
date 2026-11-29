"""Stitch two side-by-side camera videos into one wide panorama video.

    python3 stitch.py left.mp4 right.mp4 -o pano.mp4

1. Lines the videos up in time: PitchCam's session.json if present, else the audio, or --offset.
2. Works out how the two cameras overlap once, from one frame pair.
3. Re-uses that same geometry for every frame (fast, no wobble), with a
   narrow blend in the middle of the overlap and a clean rectangular crop.

Needs: pip install opencv-python-headless numpy scipy, and ffmpeg.
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height,r_frame_rate:format=duration", "-of", "default=nw=1", path],
                         capture_output=True, text=True, check=True).stdout
    d = dict(l.split("=") for l in out.split())
    num, den = d["r_frame_rate"].split("/")
    return int(d["width"]), int(d["height"]), float(num) / float(den), float(d["duration"])


def audio_offset(a_path, b_path, rate=8000):
    """Seconds to skip in B so it lines up with A (negative: skip in A instead)."""
    from scipy.signal import fftconvolve

    def pcm(p):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-vn", "-ac", "1", "-ar", str(rate), "-f", "s16le", "-"],
                             capture_output=True, check=True).stdout
        x = np.frombuffer(raw, np.int16).astype(np.float32)
        return x - x.mean()

    a, b = pcm(a_path), pcm(b_path)
    if len(a) < rate or len(b) < rate:
        return None, 0
    c = fftconvolve(a, b[::-1])
    peak = int(np.argmax(c))
    lag = peak - (len(b) - 1)  # a[n] ~ b[n - lag]
    far = np.abs(np.arange(len(c)) - peak) > rate // 10
    confidence = c[peak] / np.abs(c[far]).max()  # >2 means one clear match
    return -lag / rate, confidence


def frame_at(path, t):
    cap = cv2.VideoCapture(path)
    cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
    ok, f = cap.read()
    cap.release()
    return f if ok else None


def reader(path, start, w, h):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{start:.3f}", "-i", path, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)  # quiet "broken pipe" when we stop early
    n = w * h * 3
    while True:
        buf = p.stdout.read(n)
        if len(buf) < n:
            break
        yield np.frombuffer(buf, np.uint8).reshape(h, w, 3)


def calibrate(frames_by_time):
    """Run OpenCV's panorama estimator on the first frame pair it succeeds on."""
    for t, pair in frames_by_time:
        s = cv2.Stitcher.create(cv2.Stitcher_PANORAMA)
        if s.estimateTransform(pair) == cv2.Stitcher_OK and len(s.component()) == 2:
            print(f"Calibrated on frames at {t:.1f}s")
            return s
    sys.exit("Could not find enough overlap between the cameras. Is the same area visible in both?")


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


def layout(maps, size):
    """Canvas placement, blend weights and a crop with no black edges."""
    x0 = min(r[0] for r, _, _ in maps); y0 = min(r[1] for r, _, _ in maps)
    W = max(r[0] + xm.shape[1] for r, xm, _ in maps) - x0  # maps are 1px larger than the roi
    H = max(r[1] + xm.shape[0] for r, xm, _ in maps) - y0
    white = np.full((size[1], size[0]), 255, np.uint8)
    masks = []
    for (r, xm, ym) in maps:
        m = np.zeros((H, W), np.uint8)
        warped = cv2.remap(white, xm, ym, cv2.INTER_NEAREST, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        warped = cv2.erode(warped, np.ones((5, 5), np.uint8))  # drop soft edge pixels
        m[r[1] - y0:r[1] - y0 + warped.shape[0], r[0] - x0:r[0] - x0 + warped.shape[1]] = warped
        masks.append(m)
    # Seam = middle of the overlap; blend only a narrow band around it so moving players don't ghost.
    d0 = cv2.distanceTransform(masks[0], cv2.DIST_L2, 5)
    d1 = cv2.distanceTransform(masks[1], cv2.DIST_L2, 5)
    band = max(8.0, W / 200)
    alpha = np.clip((d0 - d1) / band + 0.5, 0, 1)
    alpha[(masks[0] > 0) & (masks[1] == 0)] = 1
    alpha[(masks[1] > 0) & (masks[0] == 0)] = 0
    valid = (masks[0] > 0) | (masks[1] > 0)
    crop = largest_rect(valid)
    return (x0, y0, W, H), alpha.astype(np.float32)[..., None], crop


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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("left"); ap.add_argument("right")
    ap.add_argument("-o", "--out", default="pano.mp4")
    ap.add_argument("--offset", type=float, help="seconds the right video is ahead (skip in right). Default: from audio")
    ap.add_argument("--width", type=int, default=3840, help="panorama width before cropping")
    ap.add_argument("--seconds", type=float, help="only stitch this many seconds")
    ap.add_argument("--still", help="also save one stitched frame as an image")
    a = ap.parse_args()

    wA, hA, fps, durA = probe(a.left)
    wB, hB, _, durB = probe(a.right)
    if (wA, hA) != (wB, hB):
        sys.exit("Both videos must have the same resolution.")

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
    sA, sB = max(0, -off), max(0, off)
    length = min(durA - sA, durB - sB)
    if a.seconds:
        length = min(length, a.seconds)

    tries = [length * f for f in (0.5, 0.25, 0.75, 0.1, 0.9)]
    s = calibrate((t, [frame_at(a.left, sA + t), frame_at(a.right, sB + t)]) for t in tries)
    maps = build_maps(s, (wA, hA), a.width)
    (x0, y0, W, H), alpha, (t, b, l, r) = layout(maps, (wA, hA))
    ow, oh = (r - l) // 2 * 2, (b - t) // 2 * 2
    print(f"Panorama {ow}x{oh}, {length:.1f}s at {fps:g} fps")

    enc = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{ow}x{oh}", "-r", f"{fps}", "-i", "-",
         "-ss", f"{sA:.3f}", "-t", f"{length:.3f}", "-i", a.left, "-map", "0:v", "-map", "1:a?",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac",
         "-movflags", "+faststart", "-shortest", a.out],
        stdin=subprocess.PIPE)

    canvas = [np.zeros((H, W, 3), np.uint8) for _ in range(2)]
    n_total = int(length * fps)
    for n, (fa, fb) in enumerate(zip(reader(a.left, sA, wA, hA), reader(a.right, sB, wB, hB))):
        if n >= n_total:
            break
        for c, f, (roi, xm, ym) in zip(canvas, (fa, fb), maps):
            w = cv2.remap(f, xm, ym, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
            c[roi[1] - y0:roi[1] - y0 + w.shape[0], roi[0] - x0:roi[0] - x0 + w.shape[1]] = w
        out = (canvas[0][t:b, l:r] * alpha[t:b, l:r] + canvas[1][t:b, l:r] * (1 - alpha[t:b, l:r])).astype(np.uint8)
        out = np.ascontiguousarray(out[:oh, :ow])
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
