"""Reads shirt numbers from the match video, so nobody has to type them:

    python3 pitchcam/shirtnumbers.py VIDEO.mp4 CHUNKS_DIR number_reader.onnx -o numbers.json

VIDEO is the stitched wide video, CHUNKS_DIR the chunk_NNN.json files of web/match/build_chunks.py (every player's box in every picture).
A tracking slot can pass from one person to another when players cross, so the slot is first cut into runs: stretches where the player was
never hidden, never jumped and never touched another player. That is safely one person. The reader looks at up to 24 pictures of a run and
they vote. A run gets a number only when the vote is clear; everything else stays a question mark on the site.
Output: [half frame of the first picture, of the last picture, slot, number, how clear 0..1] per read run.
number_reader.onnx is our own small model (not in git). It was trained on drawn numbers and on the first half of the 11 December match."""
import argparse
import json
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np

MIN_H = 85            # px: numbers on smaller players cannot be read
LOOKS = 24            # pictures per run
MIN_VOTE, MIN_SHARE = 1.5, .7      # measured, see docs/SCORING.md
VIEWS = [(s, dx, dy) for s in (.72, .9, 1.1) for dx, dy in ((0, 0), (-.12, 0), (.12, 0), (0, .1))]    # a few framings of the back


def runs(boxes):
    """boxes: rows frame, slot, x1, y1, x2, y2, guessed. Gives every row the number of its run, -1 where it is not safe."""
    F = boxes[:, 0].astype(int)
    start = np.flatnonzero(np.r_[True, F[1:] != F[:-1]])
    lab, last, run, bad = np.full(len(boxes), -1), {}, defaultdict(int), defaultdict(lambda: 99)
    for a, b in zip(start, np.r_[start[1:], len(F)]):
        x1, y1, x2, y2 = boxes[a:b, 2:6].T
        w = np.clip(np.minimum(x2[:, None], x2) - np.maximum(x1[:, None], x1), 0, None)
        h = np.clip(np.minimum(y2[:, None], y2) - np.maximum(y1[:, None], y1), 0, None)
        area = (x2 - x1) * (y2 - y1)
        over = w * h / np.minimum(area[:, None], area)
        np.fill_diagonal(over, 0)
        for j, touch in enumerate(over.max(1) > .45):
            s = int(boxes[a + j, 1])
            if touch or boxes[a + j, 6]:
                bad[s] += 1
                continue
            x, y, tall, f = (x1[j] + x2[j]) / 2, y2[j], y2[j] - y1[j], F[a]
            l = last.get(s)
            if l is None or bad[s] > 1 or f - l[3] > 12 or np.hypot(x - l[0], y - l[1]) > (.5 + .12 * (f - l[3])) * tall:
                run[s] += 1
            bad[s], last[s], lab[a + j] = 0, (x, y, tall, f), run[s]
    return lab


def squares(m):
    H, W = m.shape[:2]
    out = []
    for s, dx, dy in VIEWS:
        z = max(12, s * min(H, W * 1.25))
        cx, cy = W / 2 + dx * W, H * .45 + dy * H
        q = m if z <= 96 else cv2.GaussianBlur(m, (0, 0), z / 64 * .45)
        M = np.float32([[64 / z, 0, 32 - cx * 64 / z], [0, 64 / z, 32 - cy * 64 / z]])
        out.append(cv2.warpAffine(q, M, (64, 64), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE))
    return np.stack(out)


class Reader:
    def __init__(self, path):
        import onnxruntime as ort
        self.net = ort.InferenceSession(str(path), providers=[p for p in ("CUDAExecutionProvider", "CPUExecutionProvider") if p in ort.get_available_providers()])

    def __call__(self, pictures):
        """How likely each number 0..99 is in each picture; all low when there is nothing to read."""
        x = np.concatenate([squares(m) for m in pictures]).transpose(0, 3, 1, 2).astype(np.float32)
        return self.net.run(None, {"x": x})[0].reshape(-1, len(VIEWS), 100).mean(1)


def vote(p):
    w = p.sum(0)
    n = int(w.argmax())
    return n, float(w[n]), float(w[n] / max(1e-6, w.sum()))


def load_boxes(folder):
    rows = []
    for file in sorted(Path(folder).glob("chunk_*.json")):
        c = json.loads(file.read_text())
        for off, row in zip(c["bf"], c["b"]):
            q = np.array(row, float).reshape(-1, 6)
            rows.append(np.c_[np.full(len(q), c["f0"] + off), q])
    b = np.concatenate(rows)
    return b[np.lexsort((b[:, 1], b[:, 0]))]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("video"); ap.add_argument("chunks"); ap.add_argument("model"); ap.add_argument("-o", "--out", default="numbers.json")
    ap.add_argument("--to", type=int, help="stop at this frame (for a quick test)")
    a = ap.parse_args()
    B = load_boxes(a.chunks)
    if a.to:
        B = B[B[:, 0] < a.to]
    lab, tall = runs(B), B[:, 5] - B[:, 3]
    groups = defaultdict(list)
    for i in np.flatnonzero((lab >= 0)):
        groups[int(B[i, 1]), int(lab[i])].append(i)
    want = defaultdict(list)
    for key, ix in groups.items():
        big = [i for i in ix if tall[i] > MIN_H]
        if len(big) >= 4:
            for j in np.unique(np.linspace(0, len(big) - 1, LOOKS).astype(int)):
                want[int(B[big[j], 0])].append((key, big[j]))
    read, votes, wait = Reader(a.model), defaultdict(lambda: np.zeros(100)), []

    def flush():
        for (key, _), p in zip(wait, read([m for _, m in wait])):
            votes[key] += p
        wait.clear()
    cap, n = cv2.VideoCapture(a.video), 0
    while want and n <= max(want):
        if not cap.grab():
            break
        if n in want:
            im = cap.retrieve()[1]
            for key, i in want[n]:
                x1, y1, x2, y2 = B[i, 2:6]
                m = im[max(0, int(y1 + (y2 - y1) * .08)):int(y1 + (y2 - y1) * .62), max(0, int(x1 - 3)):int(x2 + 3)]
                if m.size:
                    wait.append((key, m.copy()))
            if len(wait) >= 32:
                flush()
        n += 1
    if wait:
        flush()
    out = []
    for key, w in votes.items():
        no, weight, share = vote(w[None])
        if weight > MIN_VOTE and share > MIN_SHARE:
            out.append([int(B[groups[key][0], 0]), int(B[groups[key][-1], 0]), key[0], no, round(share, 2)])
    Path(a.out).write_text(json.dumps(sorted(out)))
    print(f"{len(votes)} runs looked at, {len(out)} with a clear number")


if __name__ == "__main__":
    main()
