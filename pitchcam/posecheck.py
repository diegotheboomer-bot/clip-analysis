"""Skeleton (pose) test: does RTMPose find players' feet at our panorama resolution? (experiment, 3 Dec 2026)

    python3 pitchcam/posecheck.py rtmpose.onnx pano5.mp4 pano5.tracks.jsonl sheet.jpg

Model: official RTMPose-m Halpe26 ONNX (26 points incl. heels and toes), Apache-2.0, from
https://download.openmmlab.com/mmpose/v1/projects/rtmposev1/onnx_sdk/rtmpose-m_simcc-body7_pt-body7-halpe26_700e-256x192-4d3e73dd_20230605.zip
(not in git). Prints the mean keypoint score by player box height and writes a contact sheet.
"""
import json, sys, glob, cv2, numpy as np, onnxruntime as ort
MODEL, VIDEO, TRACKS, OUT = sys.argv[1:5]
sess = ort.InferenceSession(MODEL, providers=["CPUExecutionProvider"])
MEAN, STD = np.array([123.675, 116.28, 103.53]), np.array([58.395, 57.12, 57.375])
EDGES = [(5,7),(7,9),(6,8),(8,10),(5,6),(5,11),(6,12),(11,12),(11,13),(13,15),(12,14),(14,16),(15,24),(15,20),(20,22),(16,25),(16,21),(21,23),(17,18),(18,19)]
def pose(img, box):
    x0, y0, x1, y1 = box; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; w, h = (x1 - x0) * 1.25, (y1 - y0) * 1.25
    if w / h > 0.75: h = w / 0.75
    else: w = h * 0.75
    M = cv2.getAffineTransform(np.float32([[cx - w/2, cy - h/2], [cx + w/2, cy - h/2], [cx - w/2, cy + h/2]]), np.float32([[0, 0], [192, 0], [0, 256]]))
    crop = cv2.warpAffine(img, M, (192, 256), flags=cv2.INTER_LINEAR)
    x = ((crop[:, :, ::-1] - MEAN) / STD).transpose(2, 0, 1)[None].astype(np.float32)
    sx, sy = sess.run(None, {"input": x})
    kx, ky = sx[0].argmax(1) / 2.0, sy[0].argmax(1) / 2.0
    sc = np.minimum(sx[0].max(1), sy[0].max(1))
    Mi = cv2.invertAffineTransform(M)
    pts = np.c_[kx, ky, np.ones_like(kx)] @ Mi.T
    return pts, sc
trk = {}
for line in open(TRACKS):
    d = json.loads(line); trk[d["frame"]] = d["people"]
cap = cv2.VideoCapture(VIDEO); tiles = []; stats = []
for f in [300, 450, 600, 700]:
    cap.set(1, f); ok, img = cap.read()
    for p in trk[f]:
        b = p["box"]; h = b[3] - b[1]
        pts, sc = pose(img, b)
        feet = sc[[15, 16, 20, 21, 24, 25]].mean()
        stats.append((h, float(sc.mean()), float(feet)))
        if len(tiles) < 400:
            x0, y0 = int(b[0] - h * .3), int(b[1] - h * .15); s = 200 / (h * 1.3)
            M = np.float32([[s, 0, -x0 * s], [0, s, -y0 * s]])
            t = cv2.warpAffine(img, M, (int(h * .9 * s), 200), flags=cv2.INTER_CUBIC)
            q = (pts[:, :2] - [x0, y0]) * s
            for a, c in EDGES:
                if sc[a] > .3 and sc[c] > .3: cv2.line(t, tuple(map(int, q[a])), tuple(map(int, q[c])), (0, 200, 255) if a >= 15 or c >= 20 else (255, 255, 255), 2)
            for i in (20, 21, 24, 25):
                if sc[i] > .3: cv2.circle(t, tuple(map(int, q[i])), 3, (0, 0, 255), -1)
            cv2.putText(t, f"{int(h)}px {feet:.2f}", (2, 14), 0, .45, (0, 255, 255), 1)
            tiles.append((h, cv2.resize(t, (140, 200))))
st = np.array(stats)
for lo, hi in [(0, 40), (40, 60), (60, 90), (90, 300)]:
    m = (st[:, 0] >= lo) & (st[:, 0] < hi)
    if m.any(): print(f"box {lo}-{hi}px: {m.sum():3d} players, mean score {st[m,1].mean():.2f}, feet score {st[m,2].mean():.2f}")
tiles.sort(key=lambda t: t[0])
pick = [tiles[i][1] for i in np.linspace(0, len(tiles) - 1, 24).astype(int)]
cv2.imwrite(OUT, np.vstack([np.hstack(pick[r * 8:(r + 1) * 8]) for r in range(3)]))
