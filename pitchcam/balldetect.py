"""Ball detector wrapper: our ONNX ball model run on 640 px tiles of the panorama, upscaled to 1280 (how it was trained).

  python3 balldetect.py video.mp4 ball.onnx dets.json [--start N]
      full scan of every 3rd frame (frame % 3 == 1): candidates [x, y, w, h, conf] in panorama pixels, input of balltrack.py

Also used by `pitchmap.py render --ball-model`: probe() looks at ONE tile around where the tracked ball should be, so
the frames between the scanned ones get a real detection instead of a straight-line guess (the ball bounces and is
kicked, so a straight line between two scans is up to a ball width and a half off)."""
import argparse
import json
import time

import cv2
import numpy as np

TILE, STRIDE, SZ = 640, 480, 1280   # tile size, tile spacing, model input size
MIN_CONF = 0.03


class BallModel:
    def __init__(self, path):
        import onnxruntime as ort
        self.sess = ort.InferenceSession(path, providers=[p for p in ("CUDAExecutionProvider", "CPUExecutionProvider") if p in ort.get_available_providers()])
        self.inp = self.sess.get_inputs()[0].name

    def tile(self, img, x0, y0):
        """Candidates [x, y, w, h, conf] (panorama pixels) in the 640 px tile whose top-left corner is (x0, y0)."""
        t = cv2.resize(img[y0:y0 + TILE, x0:x0 + TILE], (SZ, SZ))
        blob = (t[:, :, ::-1].astype(np.float32) / 255).transpose(2, 0, 1)[None]
        o = self.sess.run(None, {self.inp: blob})[0][0]
        keep = o[4] > MIN_CONF
        b, c = o[:4, keep].T, o[4, keep]
        if len(c) == 0:
            return []
        boxes = [[float(cx - w / 2), float(cy - h / 2), float(w), float(h)] for cx, cy, w, h in b]
        out = []
        for i in np.array(cv2.dnn.NMSBoxes(boxes, [float(v) for v in c], MIN_CONF, 0.45)).flatten():
            cx, cy, w, h = b[i]
            out.append([float(x0 + cx / 2), float(y0 + cy / 2), float(w / 2), float(h / 2), float(c[i])])
        return out

    def scan(self, img, x_from=0, x_to=None):
        """Tiles across the pitch band from x_from to x_to (the sky and the near touchline rows are skipped like in
        training). The default is the full width: an old fixed start at x=1300 (right for the first test panorama)
        left the whole left third of the 11 Dec pitch unscanned."""
        H, W = img.shape[:2]
        x_to = W if x_to is None else min(x_to, W)
        xs = list(range(x_from, x_to - TILE, STRIDE)) + [x_to - TILE]
        ys = [100, H - TILE]
        return [d for y0 in ys for x0 in xs for d in self.tile(img, x0, y0)]

    def probe(self, img, cx, cy):
        """One tile centred on (cx, cy): where the tracked ball should be."""
        H, W = img.shape[:2]
        x0 = int(np.clip(cx - TILE / 2, 0, W - TILE)); y0 = int(np.clip(cy - TILE / 2, 0, H - TILE))
        return self.tile(img, x0, y0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video"); ap.add_argument("model"); ap.add_argument("out"); ap.add_argument("--start", type=int, default=0)
    ap.add_argument("--x-from", type=int, default=0, help="left edge of the scanned band (the first test panorama used 1300)")
    ap.add_argument("--x-to", type=int, help="right edge of the scanned band (default: full width)")
    a = ap.parse_args()
    m = BallModel(a.model); cap = cv2.VideoCapture(a.video)
    res, f, n, t0 = {}, -1, 0, time.time()
    while True:
        ok, img = cap.read(); f += 1
        if not ok:
            break
        if f < a.start or f % 3 != 1:
            continue
        res[f] = m.scan(img, a.x_from, a.x_to); n += 1
        if n % 500 == 0:
            json.dump(res, open(a.out, "w")); print(n, f, f"{time.time() - t0:.0f}s", flush=True)
    json.dump(res, open(a.out, "w")); print("DONE", n)


if __name__ == "__main__":
    main()
