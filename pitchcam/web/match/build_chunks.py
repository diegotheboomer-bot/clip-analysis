"""Phone-friendly video for the match page: the half cut into 2-minute pieces (follow cam + wide view), plus one
small data file per piece with everything the page draws over the video (player boxes, ball, follow-cam crop).

    python3 pitchcam/web/match/build_chunks.py h1.mp4 points.json kits.json --ball-dets h1.balldets.json -o outdir

Why pieces: the page host takes files up to 32 MB, a full half is ~300 MB. Why boxes as data, not burned in: they
stay sharp, can be switched off, and the same numbers drive the 2D map.
Writes outdir/follow_000.mp4..., wide_000.mp4..., chunk_000.json..., info.json.
"""
import argparse
import bisect
import json
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import balltrack  # noqa: E402
import pitchmap  # noqa: E402
from followcam import gauss_smooth, MIN_W_FRAC, MAX_W_FRAC, CONTEXT_R, SMOOTH_S, MAX_PAN, LOOK_UP  # noqa: E402

PRESET = "medium"            # x264 speed/size trade-off; "slow" packs ~10% more picture into the same size
CHUNK_S = 120                 # s per piece: at the follow cam's top bitrate this stays under the 32 MB file cap
FOLLOW = (1280, 720)          # follow cam size: the crop is ~1000-1500 px of panorama, so more would only upscale
WIDE_W = 1920                 # wide view width (height keeps the panorama's shape)
SLOTS = [f"A{i}" for i in range(1, 11)] + [f"B{i}" for i in range(1, 11)] + ["GK A", "GK B", "REF"]


def label(slot):
    team, num = slot.rsplit("_", 1)
    if team in ("team_a", "team_b"):
        return ("A" if team == "team_a" else "B") + num
    return {"keeper_a": "GK A", "keeper_b": "GK B", "referee": "REF"}[team]


def camera_path(n, fps, pw, ph, ball, feet):
    """followcam.camera_path with the ball lookup done by bisect (the original scans every ball frame for every
    video frame, which is fine for 30 s and hours for a half)."""
    cx, cy, cw = np.zeros(n), np.zeros(n), np.zeros(n)
    bf = sorted(ball)
    last = None
    for f in range(n):
        i = bisect.bisect_right(bf, f) - 1          # latest ball sighting at or before f, held for up to 1 s
        if i >= 0 and f - bf[i] <= fps:
            last = ball[bf[i]][:2]
        ps = feet.get(f) or feet.get(f - 1) or []
        if last is not None:
            tx, ty = last
        elif ps:
            tx, ty = np.median([p[0] for p in ps]), np.median([p[1] for p in ps])
        else:
            tx, ty = pw / 2, ph / 2
        close = [p for p in ps if abs(p[0] - tx) < CONTEXT_R * pw]
        span = (max(p[0] for p in close) - min(p[0] for p in close)) * 1.5 if len(close) >= 2 else 0
        cw[f] = np.clip(span, MIN_W_FRAC * pw, MAX_W_FRAC * pw)
        cx[f], cy[f] = tx, ty
    sig = SMOOTH_S * fps
    cx, cy, cw = gauss_smooth(cx, sig), gauss_smooth(cy, sig), gauss_smooth(cw, 1.5 * sig)
    step = MAX_PAN * pw / fps
    for f in range(1, n):
        cx[f] = cx[f - 1] + np.clip(cx[f] - cx[f - 1], -step, step)
    out = []
    for f in range(n):
        w = cw[f]; h = w * FOLLOW[1] / FOLLOW[0]
        if h > ph:                                   # the panorama is short: never crop taller than it
            h = ph; w = h * FOLLOW[0] / FOLLOW[1]
        out.append((float(np.clip(cx[f] - w / 2, 0, pw - w)), float(np.clip(cy[f] - h / 2 - LOOK_UP * h, 0, ph - h)), float(w)))
    return out


def encoder(name, w, h, fps, crf, maxrate, out):
    return subprocess.Popen([
        "ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-",
        "-c:v", "libx264", "-preset", PRESET, "-crf", str(crf), "-maxrate", maxrate, "-bufsize", f"{2 * int(maxrate[:-1])}k",
        "-pix_fmt", "yuv420p", "-g", str(int(2 * fps)),   # a keyframe every 2 s: quick seeking on phones
        "-force_key_frames", f"expr:gte(t,n_forced*{CHUNK_S})", "-f", "segment", "-segment_time", str(CHUNK_S),
        # without the delta, B-frame timestamps put the first cut one keyframe (2 s) late (checked 19 Dec)
        "-segment_time_delta", f"{0.5 / fps:.4f}",
        "-reset_timestamps", "1", "-segment_format", "mp4", "-segment_format_options", "movflags=+faststart",
        str(out / f"{name}_%03d.mp4")], stdin=subprocess.PIPE)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video"); ap.add_argument("points"); ap.add_argument("kits")
    ap.add_argument("--ball-dets", required=True); ap.add_argument("-o", required=True)
    ap.add_argument("--frames", type=int, default=0, help="only the first N frames (a quick test)")
    ap.add_argument("--no-video", action="store_true", help="data files only")
    ap.add_argument("--from-chunks", help="re-encode only: take the follow path from this earlier output (no re-tracking)")
    ap.add_argument("--follow", default=f"{FOLLOW[0]}x{FOLLOW[1]}", help="follow cam size WxH (keep 16:9: the path is cut for it)")
    ap.add_argument("--wide-w", type=int, default=WIDE_W, help="wide view width")
    ap.add_argument("--crf", default="21,23", help="quality follow,wide (lower = better, bigger)")
    ap.add_argument("--maxrate", default="2000k,1500k", help="bitrate caps follow,wide")
    a = ap.parse_args()
    out = Path(a.o); out.mkdir(parents=True, exist_ok=True)
    fsize = tuple(int(v) for v in a.follow.split("x"))
    crf_f, crf_w = (int(v) for v in a.crf.split(","))
    rate_f, rate_w = a.maxrate.split(",")
    if a.from_chunks:
        render(a.video, a.from_chunks, out, fsize, a.wide_w, crf_f, crf_w, rate_f, rate_w, a.frames)
        return

    base, L, W, rows, pos, hidden, fps = pitchmap.track(a.video, a.points, a.kits)
    cap = cv2.VideoCapture(a.video)
    pw, ph = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    if a.frames:
        n = min(n, a.frames)

    boxes, feet = {}, {}
    for r in rows:
        if r.get("slot") and r["role"] != "none":
            boxes.setdefault(r["frame"], []).append([SLOTS.index(label(r["slot"]))] + [int(round(v)) for v in r["box"]] + [0])
    for f, hs in hidden.items():
        for r in hs:
            if r.get("slot"):
                boxes.setdefault(f, []).append([SLOTS.index(label(r["slot"]))] + [int(round(v)) for v in r["box"]] + [1])
    for f, bs in boxes.items():
        feet[f] = [((b[1] + b[3]) / 2, b[4]) for b in bs if not b[5] and b[0] < 22]   # seen players, not the referee
    # kit colour per team as drawn on the page (median shirt colour of that role's detections, BGR -> hex)
    colours = {}
    for role, key in (("team_a", "A"), ("team_b", "B"), ("keeper_a", "GK A"), ("keeper_b", "GK B"), ("referee", "REF")):
        cs = [r["colour"] for r in rows if r["role"] == role]
        if cs:
            b, g, r_ = (int(c) for c in np.median(cs, axis=0))
            colours[key] = f"#{r_:02x}{g:02x}{b:02x}"

    dets = json.loads(Path(a.ball_dets).read_text())
    ball = balltrack.track_long(dets, players=balltrack.load_players(f"{base}.tracks.jsonl"))
    path = camera_path(n, fps, pw, ph, ball, feet)

    per = int(round(CHUNK_S * fps))
    chunks = (n + per - 1) // per
    for k in range(chunks):
        f0, f1 = k * per, min(n, (k + 1) * per)
        bf = [f for f in sorted(boxes) if f0 <= f < f1]
        d = {"k": k, "f0": f0, "n": f1 - f0,
             "path": [round(v, 1) for f in range(f0, f1) for v in path[f]],
             "bf": [f - f0 for f in bf], "b": [sum(boxes[f], []) for f in bf],
             "ball": sum(([f - f0, int(round(v[0])), int(round(v[1])), int(v[3])] for f, v in sorted(ball.items()) if f0 <= f < f1), [])}
        (out / f"chunk_{k:03d}.json").write_text(json.dumps(d, separators=(",", ":")))
    (out / "info.json").write_text(json.dumps({"fps": fps, "frames": n, "pano": [pw, ph], "chunk_frames": per, "chunks": chunks,
                                               "follow": FOLLOW, "wide": [WIDE_W, round(ph * WIDE_W / pw / 2) * 2],
                                               "slots": SLOTS, "colours": colours}, indent=1))
    print(f"data: {chunks} chunks, {len(boxes)} box frames, {len(ball)} ball frames", flush=True)
    if a.no_video:
        return

    encode(cap, path, n, fps, pw, ph, out, fsize, a.wide_w, crf_f, crf_w, rate_f, rate_w)


def encode(cap, path, n, fps, pw, ph, out, fsize, wide_w, crf_f, crf_w, rate_f, rate_w):
    ww, wh = wide_w, round(ph * wide_w / pw / 2) * 2
    fo = encoder("follow", *fsize, fps, crf_f, rate_f, out)
    wo = encoder("wide", ww, wh, fps, crf_w, rate_w, out)
    for f in range(n):
        ok, fr = cap.read()
        if not ok:
            break
        x0, y0, w = path[f]
        s = fsize[0] / w
        M = np.float32([[s, 0, -x0 * s], [0, s, -y0 * s]])
        # cubic: the crop is enlarged slightly at 1080p, linear would soften it
        fo.stdin.write(cv2.warpAffine(fr, M, fsize, flags=cv2.INTER_CUBIC if s > 1 else cv2.INTER_AREA).tobytes())
        wo.stdin.write((fr if (ww, wh) == (pw, ph) else cv2.resize(fr, (ww, wh), interpolation=cv2.INTER_AREA)).tobytes())
        if f % 3000 == 0:
            print(f"frame {f}/{n}", flush=True)
    for e in (fo, wo):
        e.stdin.close(); e.wait()
    print("done", flush=True)


def render(video, chunk_dir, out, fsize, wide_w, crf_f, crf_w, rate_f, rate_w, frames=0):
    """Re-encode the videos with the follow path saved in an earlier run (same crop, so the overlay data still fits)."""
    info = json.loads((Path(chunk_dir) / "info.json").read_text())
    path = []
    for k in range(info["chunks"]):
        p = json.loads((Path(chunk_dir) / f"chunk_{k:03d}.json").read_text())["path"]
        path += [p[i:i + 3] for i in range(0, len(p), 3)]
    cap = cv2.VideoCapture(video)
    pw, ph = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    n = min(len(path), frames or len(path))
    encode(cap, path, n, info["fps"], pw, ph, out, fsize, wide_w, crf_f, crf_w, rate_f, rate_w)


if __name__ == "__main__":
    main()
