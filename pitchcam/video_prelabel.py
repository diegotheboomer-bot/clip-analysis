# Usage: python3 pitchcam/video_prelabel.py MODEL.onnx OUTDIR   (OUTDIR needs frames/ and an empty boxes.jsonl; resumes where it stopped)
# Whole 36 min video: one frame per second at 3584 px wide -> JPEG + player boxes (pre-labels for annotation).
import sys, json, subprocess, numpy as np, cv2
sys.path.insert(0, "/home/user/clip-analysis/pitchcam"); from vision_bench import session, detect
W, H = 3584, round(2500 * 3584 / 7500)
sess = session(sys.argv[1]); out = open(sys.argv[2] + "/boxes.jsonl", "a")
done = sum(1 for _ in open(sys.argv[2] + "/boxes.jsonl"))
p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(done), "-i", "https://download.actionstitch.com/full-demo.mp4", "-vf", f"fps=1,scale={W}:{H}",
                      "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
t = done
while True:
    buf = p.stdout.read(W * H * 3)
    if len(buf) < W * H * 3: break
    img = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
    cv2.imwrite(f"{sys.argv[2]}/frames/{t:05d}.jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 90])
    b, dt = detect(sess, img, W)
    out.write(json.dumps({"t": t, "boxes": [[round(float(v), 1) for v in q[:4]] + [round(float(q[4]), 3)] for q in b]}) + "\n"); out.flush()
    if t % 60 == 0: print(t, len(b), round(dt, 2), flush=True)
    t += 1
print("done", t)
