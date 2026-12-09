"""Benchmark a Hauk Vision player model (ONNX): accuracy, speed and where it fails.

Runs the model exactly like the browser page (onnxruntime, resize to width S, grey padding, conf 0.25, NMS 0.5) so the
numbers match what users get. Three parts:
  A. Answer key (pano5_answer_key.json, clicked feet): recall, extras, recall by player size / crowding / role.
     Held-out = frames >= 450 (the first 15 s were used in training).
  B. Unseen match (a calibrated panorama with no key): players on the pitch per frame, boxes off the pitch, and how often
     a player found in one frame is found again 0.2 s later within 1.5 m (flicker), split far / middle / near.
  C. Speed: seconds per frame at each detail on this machine's CPU.
Every run is appended to testdata/vision_bench.jsonl so future models can be compared.

Usage: python3 pitchcam/vision_bench.py MODEL.onnx --key-video pano5.mp4 --new-video seg.mp4 --new-cam testdata/actionstitch_cam.json
"""
import argparse, hashlib, json, os, time
from pathlib import Path
import cv2, numpy as np, onnxruntime as ort
from scipy.optimize import linear_sum_assignment

HERE = Path(__file__).parent
CONF, NMS = 0.25, 0.5          # same thresholds as the browser page
HELD_OUT = 450                 # answer-key frames from here on were not used in training
SIZES = (1920, 3584, 5024)     # detail settings offered on the page


def session(path):
    o = ort.SessionOptions(); o.intra_op_num_threads = os.cpu_count()
    return ort.InferenceSession(str(path), o, providers=["CPUExecutionProvider"])


def detect(sess, img, W):
    """Boxes [x0, y0, x1, y1, score] in image pixels."""
    k = W / img.shape[1]; h = round(img.shape[0] * k); H = -(-h // 32) * 32
    x = np.full((H, W, 3), 114, np.uint8); x[:h] = cv2.resize(img, (W, h), interpolation=cv2.INTER_AREA)
    x = x[..., ::-1].transpose(2, 0, 1)[None].astype(np.float32) / 255
    t = time.perf_counter(); out = sess.run(None, {sess.get_inputs()[0].name: x})[0][0]; dt = time.perf_counter() - t
    s = out[4]; keep = s >= CONF; cx, cy, w, hh = out[:4, keep]; s = s[keep]
    b = np.stack([cx - w / 2, cy - hh / 2, cx + w / 2, cy + hh / 2], 1) / k
    idx = cv2.dnn.NMSBoxes([[float(q[0]), float(q[1]), float(q[2] - q[0]), float(q[3] - q[1])] for q in b], s.tolist(), CONF, NMS)
    idx = np.array(idx).reshape(-1)
    return np.c_[b[idx], s[idx]] if len(idx) else np.zeros((0, 5)), dt


def frames_at(video, wanted):
    cap = cv2.VideoCapture(str(video)); out = {}
    for f in sorted(wanted):
        cap.set(cv2.CAP_PROP_POS_FRAMES, f); ok, img = cap.read()
        if ok: out[f] = img
    return out


def part_a(sess, video, key, W):
    """Match clicked feet to boxes: a dot counts as found if it lies inside a box widened by 20 % and within its lower third."""
    K = json.load(open(key))["frames"]; imgs = frames_at(video, [k["frame"] for k in K])
    rows = []; extra = {"all": 0, "held": 0}; times = []
    for k in K:
        if k["frame"] not in imgs: continue
        boxes, dt = detect(sess, imgs[k["frame"]], W); times.append(dt)
        dots = k["dots"]
        # one-to-one assignment (closest box bottom-centre), so in a crowd one dot can't take its neighbour's only box
        fits = np.full((len(dots), len(boxes)), 1e9)
        for i, (x, y, _) in enumerate(dots):
            for j, (x0, y0, x1, y1, _) in enumerate(boxes):
                m = 0.2 * (x1 - x0)
                if x0 - m <= x <= x1 + m and y1 - (y1 - y0) / 3 - 4 <= y <= y1 + 0.25 * (y1 - y0):
                    fits[i, j] = np.hypot(x - (x0 + x1) / 2, y - y1)
        match = {}
        if len(dots) and len(boxes):
            for i, j in zip(*linear_sum_assignment(fits)):
                if fits[i, j] < 1e9: match[i] = j
        used = set(match.values())
        for i, (x, y, role) in enumerate(dots):
            crowd = any(j != i and np.hypot(x - a, y - b) < 40 for j, (a, b, _) in enumerate(dots))
            hit = match.get(i)
            rows.append(dict(frame=k["frame"], role=role, crowd=crowd, y=y, found=hit is not None,
                             h=float(boxes[hit][3] - boxes[hit][1]) if hit is not None else None))
        n = len(boxes) - len(used); extra["all"] += n
        if k["frame"] >= HELD_OUT: extra["held"] += n
    def rate(sel): sel = list(sel); return (round(100 * sum(r["found"] for r in sel) / len(sel), 1), len(sel)) if sel else (None, 0)
    ys = sorted(r["y"] for r in rows); t1, t2 = ys[len(ys) // 3], ys[2 * len(ys) // 3]   # far / middle / near by image row
    out = {"recall": rate(rows), "recall_held_out": rate(r for r in rows if r["frame"] >= HELD_OUT),
           "extras": extra, "recall_far": rate(r for r in rows if r["y"] < t1), "recall_mid": rate(r for r in rows if t1 <= r["y"] < t2),
           "recall_near": rate(r for r in rows if r["y"] >= t2), "recall_crowded": rate(r for r in rows if r["crowd"]),
           "recall_alone": rate(r for r in rows if not r["crowd"])}
    for role in sorted({r["role"] for r in rows}): out["recall_" + role] = rate(r for r in rows if r["role"] == role)
    out["sec_per_frame"] = round(float(np.median(times)), 2)
    return out


def ground(p, uv):
    """Pixel -> pitch metres for a cylindrical panorama camera (panocal.py)."""
    X, Y, H, yaw, tilt, roll, f, fy, cx, cy = p
    lon = (uv[:, 0] - cx) / f; lat = np.arctan((uv[:, 1] - cy) / fy)
    c = np.cos; s = np.sin
    Rz = np.array([[c(yaw), -s(yaw), 0], [s(yaw), c(yaw), 0], [0, 0, 1]]); Rx = np.array([[1, 0, 0], [0, c(tilt), -s(tilt)], [0, s(tilt), c(tilt)]])
    Ry = np.array([[c(roll), 0, s(roll)], [0, 1, 0], [-s(roll), 0, c(roll)]])
    d = np.stack([s(lon) * c(lat), c(lon) * c(lat), -s(lat)], 1) @ (Rz @ Rx @ Ry).T
    t = -H / np.minimum(d[:, 2], -1e-6); return np.stack([X + t * d[:, 0], Y + t * d[:, 1]], 1)


def part_b(sess, video, cam, W, seconds=10, step=0.2):
    C = json.load(open(cam)); assert C["model"] == "cyl"; hl, hw = C["L"] / 2, C["W"] / 2
    cap = cv2.VideoCapture(str(video)); fps = cap.get(cv2.CAP_PROP_FPS); sx = C["size"][0] / cap.get(cv2.CAP_PROP_FRAME_WIDTH)
    frames = []; times = []; f = 0; want = 0
    while f < seconds * fps:
        ok, img = cap.read()
        if not ok: break
        if f >= want:
            boxes, dt = detect(sess, img, W); times.append(dt); want += step * fps
            feet = np.c_[(boxes[:, 0] + boxes[:, 2]) / 2, boxes[:, 3]] * sx if len(boxes) else np.zeros((0, 2))
            g = ground(C["params"], feet) if len(feet) else np.zeros((0, 2))
            on = (np.abs(g[:, 0]) < hl + 2) & (np.abs(g[:, 1]) < hw + 2)   # 2 m margin: players step over the lines
            frames.append(g[on]); frames[-1] = (frames[-1], int((~on).sum()))
        f += 1
    counts = [len(g) for g, _ in frames]; off = [o for _, o in frames]
    band = lambda y: "far" if y > hw / 3 else "near" if y < -hw / 3 else "mid"
    kept = {"far": [0, 0], "mid": [0, 0], "near": [0, 0]}
    for (a, _), (b, _) in zip(frames, frames[1:]):
        for p in a:
            k = kept[band(p[1])]; k[1] += 1
            if len(b) and np.min(np.hypot(*(b - p).T)) < 1.5: k[0] += 1
    return {"players_on_pitch_median": int(np.median(counts)), "players_on_pitch_min_max": [min(counts), max(counts)],
            "boxes_off_pitch_per_frame": round(float(np.mean(off)), 1),
            "found_again_0.2s_pct": {k: round(100 * v[0] / v[1], 1) if v[1] else None for k, v in kept.items()},
            "players_by_band": {k: v[1] for k, v in kept.items()}, "sec_per_frame": round(float(np.median(times)), 2), "frames": len(frames)}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("model"); ap.add_argument("--name", default=None)
    ap.add_argument("--key-video"); ap.add_argument("--key", default=str(HERE / "testdata/pano5_answer_key.json"))
    ap.add_argument("--new-video"); ap.add_argument("--new-cam"); ap.add_argument("--sizes", default=",".join(map(str, SIZES)))
    a = ap.parse_args(); sess = session(a.model)
    md5 = hashlib.md5(open(a.model, "rb").read()).hexdigest()[:10]
    res = {"model": a.name or Path(a.model).name, "md5": md5, "mb": round(os.path.getsize(a.model) / 1e6, 1),
           "cpu_threads": os.cpu_count(), "date": time.strftime("%Y-%m-%d"), "by_size": {}}
    for W in map(int, a.sizes.split(",")):
        r = {}
        if a.key_video: r["answer_key"] = part_a(sess, a.key_video, a.key, W)
        if a.new_video: r["unseen_match"] = part_b(sess, a.new_video, a.new_cam, W)
        res["by_size"][W] = r; print(W, json.dumps(r, indent=1), flush=True)
    with open(HERE / "testdata/vision_bench.jsonl", "a") as f: f.write(json.dumps(res) + "\n")


if __name__ == "__main__":
    main()
