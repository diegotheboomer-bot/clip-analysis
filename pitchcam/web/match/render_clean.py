# Re-render the dashboard's clean videos at higher quality from the panorama.
# usage: render_clean.py pano.mp4 follow.path.json outdir
import sys, json, subprocess, cv2
pano, path, out = sys.argv[1:4]
P = json.load(open(path)); cap = cv2.VideoCapture(pano); fps = cap.get(cv2.CAP_PROP_FPS)
enc = lambda name, w, h, crf: subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-",
    "-c:v", "libx264", "-preset", "slow", "-crf", str(crf), "-pix_fmt", "yuv420p", "-movflags", "+faststart", f"{out}/{name}"], stdin=subprocess.PIPE)
fo, wo = enc("follow_clean.mp4", 1920, 1080, 19), None
i = 0
while True:
    ok, fr = cap.read()
    if not ok: break
    H, W = fr.shape[:2]
    if wo is None: ww = 3584; hh = round(H * ww / W / 2) * 2; wo = enc("footage_clean.mp4", ww, hh, 21)
    x, y, w, h = P[min(i, len(P) - 1)]; x0, y0 = int(round(x)), int(round(y)); x1, y1 = min(W, int(round(x + w))), min(H, int(round(y + h)))
    fo.stdin.write(cv2.resize(fr[max(0, y0):y1, max(0, x0):x1], (1920, 1080), interpolation=cv2.INTER_LANCZOS4).tobytes())
    wo.stdin.write(cv2.resize(fr, (ww, hh), interpolation=cv2.INTER_AREA).tobytes()); i += 1
for e in (fo, wo): e.stdin.close(); e.wait()
print(i, "frames")
