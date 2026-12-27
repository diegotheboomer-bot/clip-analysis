"""Pictures for the phone app (app/phone.html): the preview strip under your finger and one picture per moment.

    python3 pitchcam/web/match/build_phone.py [BASE]      BASE: folder or web address that holds v1/ and v2/ (default: the public watch/ folder)

Everything comes from the follow camera, never from the whole-pitch video. Writes app/phone/.
"""
import json
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

APP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "app")
BASE = sys.argv[1] if len(sys.argv) > 1 else "https://diegotheboomer-bot.github.io/clip-analysis/watch"
STEP, COLS, W, H = 15, 14, 192, 108        # one preview picture every 15 s, 14 next to each other

d = json.load(open(os.path.join(APP, "shop/match11.json")))
fps = d["fps"]
parts = []
for h, (a, b) in enumerate(d["halves"]):
    s = d["starts"][f"h{h + 1}"]
    parts += [((a + x) / fps, f"{BASE}/v{h + 1}/follow_{k:03d}.mp4") for k, x in enumerate(s)]
length = d["halves"][-1][1] / fps


def grab(t, out, w, h, close=False):
    a, src = [p for p in parts if p[0] <= t][-1]
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t - a:.2f}", "-i", src, "-frames:v", "1", "-vf", ("crop=iw*.56:ih*.56:iw*.22:ih*.25," if close else "") + f"scale={w}:{h}:flags=area", out], check=True)


def moments():
    """Both shots and our six fastest runs by a player whose number was read, at least 20 s apart."""
    out = [dict(t=round(e[0] / fps, 1), k="shot", us=e[2][0] == "A") for e in d["events"] if e[1] == "shot"]
    runs = sorted(((r[5], r[0] / fps, p) for p, v in d["players"].items() if p[0] == "A" for r in v["runs"]), reverse=True)
    for v, t, p in runs:
        if len(out) < 8 and all(abs(t - m["t"]) > 20 for m in out):
            out.append(dict(t=round(t, 1), k="run", us=True, p=p, v=round(v)))
    return sorted(out, key=lambda m: m["t"])


if __name__ == "__main__":
    out, ms = os.path.join(APP, "phone"), moments()
    os.makedirs(out, exist_ok=True)
    with tempfile.TemporaryDirectory(dir="/dev/shm" if os.path.isdir("/dev/shm") else None) as tmp, ThreadPoolExecutor(6) as pool:
        n = int(length // STEP) + 1
        jobs = [(min(k * STEP, length - 1), f"{tmp}/{k:04d}.png", W, H) for k in range(n)]
        jobs += [(m["t"], f"{tmp}/m{i}.png", 400, 225, True) for i, m in enumerate(ms)]
        list(pool.map(lambda j: grab(*j), jobs))
        run = lambda src, name, q, *more: subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, *more, "-frames:v", "1", "-quality", str(q), os.path.join(out, name)], check=True)
        run(f"{tmp}/%04d.png", "strip.webp", 45, "-vf", f"tile={COLS}x{-(-n // COLS)}")
        for i, m in enumerate(ms):
            m["img"] = f"m{i}.webp"
            run(f"{tmp}/m{i}.png", m["img"], 72)
    json.dump(dict(step=STEP, cols=COLS, rows=-(-n // COLS), moments=ms), open(os.path.join(out, "phone.json"), "w"), separators=(",", ":"))
    print(n, "previews", ms)
