"""Train the Hauk Cam ball model (round 2) on a rented GPU (RunPod / Vast.ai / any Linux box with an NVIDIA GPU).

Setup on the rented machine (a PyTorch template, Jupyter terminal):
  1. Upload hauk_ball_tiles.zip to /workspace (drag it into the Jupyter file list).
     Optional: upload the earlier model's best.pt to /workspace too (training then continues from it).
  2. pip install -q ultralytics onnx onnxslim kaggle gdown
  3. Put your Kaggle API token (kaggle.json) in ~/.kaggle/ (Kaggle -> Settings -> Create New Token). Never paste it in a chat.
  4. python train_ball_rented.py
Result: /workspace/runs/ball/weights/best.onnx (download it from the Jupyter file list, then STOP THE MACHINE so it stops charging).
TeamTrack (MIT, credit Scott et al.) is downloaded from Kaggle: atomscott/teamtrack.
"""
import os, subprocess, glob
TT = "/workspace/teamtrack"
if not glob.glob(f"{TT}/**/soccer_side", recursive=True):
    os.makedirs(TT, exist_ok=True)
    subprocess.run(["kaggle", "datasets", "download", "atomscott/teamtrack", "-p", TT, "--unzip"], check=True)
import os, csv, glob, random, shutil, cv2, numpy as np, torch
WORK, OUT = "/workspace/pc", "/workspace/runs"; os.makedirs(WORK, exist_ok=True); os.makedirs(OUT, exist_ok=True)

# Football side-view clips from the TeamTrack dataset added as Kaggle input (no download limits).
def clips(split):
    out = []
    for c in sorted(glob.glob(f"{TT}/**/soccer_side/{split}/annotations/*.csv", recursive=True)):
        stem = os.path.basename(c)[:-4]
        v = glob.glob(os.path.join(os.path.dirname(os.path.dirname(c)), "videos", stem + ".*"))
        if v: out.append((c, v[0]))
    return out
train, val = clips("train"), clips("val")
if not train:   # fallback: TeamTrack's public Google Drive (can hit Google's download limit)
    import gdown
    gdown.download_folder(id="1sw6jl04bycq4LvFJhemEUqJpMvtVWTti", output=f"{WORK}/tt/train", quiet=True)
    train = [(c, glob.glob(c.replace("annotations", "videos")[:-4] + ".*")[0]) for c in sorted(glob.glob(f"{WORK}/tt/train/annotations/*.csv"))
             if glob.glob(c.replace("annotations", "videos")[:-4] + ".*")]
if not val:     # no separate check clips: keep the last 5 training clips aside
    train, val = train[:-5], train[-5:]
print(len(train), "training clips,", len(val), "check clips")
assert train, "TeamTrack not found: add it with + Add Input (search 'teamtrack')"

def ball_boxes(path):
    rows = list(csv.reader(open(path))); team, attr = rows[0], rows[2]
    cols = {attr[i]: i for i in range(len(team)) if team[i] == "BALL"}; out = {}
    for r in rows:
        if not r or not r[0].strip().isdigit(): continue
        try: x, y, w, h = (float(r[cols[k]]) for k in ("bb_left", "bb_top", "bb_width", "bb_height"))
        except (ValueError, KeyError): continue
        out[int(r[0]) - 1] = (x, y, w, h)   # CSV frames count from 1, video frames from 0 (checked)
    return out

T, STEP, B = 640, 5, f"{WORK}/yb"; random.seed(0)
for split, items in (("train", train), ("val", val)):
    os.makedirs(f"{B}/images/{split}", exist_ok=True); os.makedirs(f"{B}/labels/{split}", exist_ok=True); npos = nneg = 0
    for c, v in items:
        bb = ball_boxes(c); cap = cv2.VideoCapture(v); stem = os.path.basename(c)[:-4]
        for f in range(int(cap.get(cv2.CAP_PROP_FRAME_COUNT))):
            if f % STEP: cap.grab(); continue
            ok, img = cap.read()
            if not ok: break
            if f not in bb: continue
            H, W = img.shape[:2]; x, y, w, h = bb[f]
            x0 = int(np.clip(x + w / 2 - random.uniform(0.15, 0.85) * T, 0, W - T)); y0 = int(np.clip(y + h / 2 - random.uniform(0.15, 0.85) * T, 0, H - T))
            cv2.imwrite(f"{B}/images/{split}/{stem}_{f}_b.jpg", img[y0:y0 + T, x0:x0 + T], [cv2.IMWRITE_JPEG_QUALITY, 95])
            open(f"{B}/labels/{split}/{stem}_{f}_b.txt", "w").write(f"0 {(x + w / 2 - x0) / T:.6f} {(y + h / 2 - y0) / T:.6f} {(w + 2) / T:.6f} {(h + 2) / T:.6f}\n"); npos += 1
            if random.random() < 0.7:   # a tile without the ball: heads, boots and lines must not count
                for _ in range(10):
                    x0 = random.randint(0, W - T); y0 = random.randint(0, H - T)
                    if not (x0 - w < x < x0 + T and y0 - h < y < y0 + T): break
                cv2.imwrite(f"{B}/images/{split}/{stem}_{f}_n.jpg", img[y0:y0 + T, x0:x0 + T], [cv2.IMWRITE_JPEG_QUALITY, 95])
                open(f"{B}/labels/{split}/{stem}_{f}_n.txt", "w").write(""); nneg += 1
    print(split, npos, "ball tiles,", nneg, "empty tiles", flush=True)
# Our own labelled tiles from the match footage (balls labelled by hand + hard negatives): repeated so they count.
import zipfile
zips = glob.glob("/workspace/hauk_ball_tiles*.zip") + glob.glob("/workspace/**/hauk_ball_tiles*.zip", recursive=True)
if zips:
    zipfile.ZipFile(zips[0]).extractall(f"{WORK}/ours")
    imgs = glob.glob(f"{WORK}/ours/images/train/*.jpg"); npos = nneg = 0
    for p in imgs:
        lab = p.replace("/images/", "/labels/")[:-4] + ".txt"; stem = os.path.basename(p)[:-4]; txt = open(lab).read()
        for k in range(4):
            shutil.copy(p, f"{B}/images/train/{stem}_r{k}.jpg"); open(f"{B}/labels/train/{stem}_r{k}.txt", "w").write(txt)
        if txt.strip(): npos += 1
        else: nneg += 1
    print("our tiles:", npos, "with the ball,", nneg, "hard negatives (each used 4 times)", flush=True)
else:
    raise SystemExit("STOP: upload hauk_ball_tiles.zip to /workspace first. Nothing was trained.")
open(f"{B}/data.yaml", "w").write(f"path: {B}\ntrain: images/train\nval: images/val\nnames:\n  0: ball\n")

from ultralytics import YOLO
prev = [p for p in glob.glob("/workspace/**/best.pt", recursive=True) if "/runs/" not in p]
init, epochs = (prev[0], 15) if prev else ("yolo11s.pt", 25)
print("starting from", init, "for", epochs, "epochs", flush=True)
YOLO(init).train(data=f"{B}/data.yaml", imgsz=1280, epochs=epochs, batch=8, workers=2, cache=False, patience=8,
                 scale=0.3, hsv_h=0.1, project=OUT, name="ball", exist_ok=True, plots=True, device=0)
YOLO(f"{OUT}/ball/weights/best.pt").export(format="onnx", dynamic=True, simplify=True)
print("BALL DONE")
