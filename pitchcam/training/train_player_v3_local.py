"""Train the next player model (Hauk Vision F3-P) on your own PC (sized for an RTX 5060 Ti 8 GB; not run there yet).

Same recipe as train_player_v3_kaggle.ipynb, batch 4 so it fits in 8 GB.
Setup (once, in a fresh Python 3.11/3.12 environment):
  pip install torch torchvision --index-url https://download.pytorch.org/whl/cu128   (50-series cards need CUDA 12.8 builds)
  pip install ultralytics huggingface_hub onnx onnxslim opencv-python
Run (Windows PowerShell: $env:HF_TOKEN="..."; Linux: export HF_TOKEN=...):
  python train_player_v3_local.py hauk_f3_tiles.zip [--init player_v2_best.pt] [--old pitchcam_our_tiles.zip]
Result: runs/player_v3/weights/best.onnx
"""
import argparse, os, glob, random, shutil, zipfile, cv2, numpy as np, torch

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("tiles"); ap.add_argument("--init"); ap.add_argument("--old")
    ap.add_argument("--batch", type=int, default=4); ap.add_argument("--work", default="hauk_work")
    a = ap.parse_args()
    assert torch.cuda.is_available(), "No CUDA GPU found: install the cu128 PyTorch build (see the top of this file)"
    print("GPU:", torch.cuda.get_device_name(0))
    assert os.environ.get("HF_TOKEN"), "Set HF_TOKEN (your Hugging Face read token) first"
    WORK, OUT = os.path.abspath(a.work), os.path.abspath("runs"); Y = f"{WORK}/yolo"; random.seed(0)
    shutil.rmtree(Y, ignore_errors=True)
    for s in ("train", "val"):
        os.makedirs(f"{Y}/images/{s}", exist_ok=True); os.makedirs(f"{Y}/labels/{s}", exist_ok=True)
    zipfile.ZipFile(a.tiles).extractall(f"{WORK}/f3"); F3 = f"{WORK}/f3"
    # SoccerTrack v2 (same recipe as F2-P) so the model doesn't forget other footage
    from huggingface_hub import snapshot_download
    snapshot_download("atomscott/soccertrack-v2", repo_type="dataset", allow_patterns=["mot/*.txt", "mot/clips/*.mp4"], local_dir=f"{WORK}/st")
    TRAIN = ["117092","117093","118575","118576","118577","118578","128057","128058","132831"]; VAL = ["132877"]
    STEP, TILE, STRIDE = 30, 1280, 1024
    def tiles(W, H):
        xs = list(range(0, max(1, W - TILE), STRIDE)) + [max(0, W - TILE)]
        ys = list(range(0, max(1, H - TILE), STRIDE)) + [max(0, H - TILE)]
        return [(x, y) for y in sorted(set(ys)) for x in sorted(set(xs))]
    for split, ms in (("train", TRAIN), ("val", VAL)):
        for m in ms:
            rows = np.loadtxt(f"{WORK}/st/mot/{m}.txt", delimiter=",", ndmin=2); by = {}
            for r in rows: by.setdefault(int(r[0]), []).append(r[2:6])
            cap = cv2.VideoCapture(f"{WORK}/st/mot/clips/{m}.mp4"); W, H = int(cap.get(3)), int(cap.get(4))
            step = STEP if split == "train" else STEP * 3; n = 0
            for f in range(int(cap.get(7))):
                if f % step: cap.grab(); continue
                ok, img = cap.read()
                if not ok or f not in by: continue
                for (x0, y0) in tiles(W, H):
                    tw, th = min(TILE, W - x0), min(TILE, H - y0); lines = []
                    for x, y, w, h in by[f]:
                        ax, ay, bx, by_ = max(x, x0), max(y, y0), min(x + w, x0 + tw), min(y + h, y0 + th)
                        if bx <= ax or by_ <= ay or (bx - ax) * (by_ - ay) < 0.5 * w * h: continue
                        lines.append(f"0 {((ax + bx) / 2 - x0) / tw:.6f} {((ay + by_) / 2 - y0) / th:.6f} {(bx - ax) / tw:.6f} {(by_ - ay) / th:.6f}")
                    if not lines and random.random() > 0.15: continue
                    crop = img[y0:y0 + th, x0:x0 + tw]; name = f"{m}_{f}_{x0}_{y0}"; label = "\n".join(lines) + ("\n" if lines else "")
                    cv2.imwrite(f"{Y}/images/{split}/{name}.jpg", crop, [cv2.IMWRITE_JPEG_QUALITY, 92]); open(f"{Y}/labels/{split}/{name}.txt", "w").write(label); n += 1
                    if split == "train" and random.random() < 0.25:   # grey copy: kit colour can't be the cue
                        g = cv2.cvtColor(cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR)
                        cv2.imwrite(f"{Y}/images/train/{name}_g.jpg", g, [cv2.IMWRITE_JPEG_QUALITY, 92]); open(f"{Y}/labels/train/{name}_g.txt", "w").write(label)
            print(split, m, n, "tiles", flush=True)
    shutil.rmtree(f"{WORK}/st", ignore_errors=True)
    # Our tiles are 640 px at full detail. Training runs at 1280, so 4 tiles are pasted into one 1280 picture
    # instead of each being blown up 2x (players keep the size they have when the model runs on a 3584 px frame).
    def grids(items, split, tag, copies):
        n = 0
        for k in range(copies):
            random.shuffle(items)
            for g in range(0, len(items), 4):
                canvas = np.full((1280, 1280, 3), 114, np.uint8); lines = []
                for j, (img, lab) in enumerate(items[g:g + 4]):
                    im = cv2.imread(img); h, w = im.shape[:2]; ox, oy = (j % 2) * 640, (j // 2) * 640
                    canvas[oy:oy + h, ox:ox + w] = im
                    for ln in open(lab).read().split("\n"):
                        if not ln.strip(): continue
                        c, x, y, bw, bh = ln.split(); x, y, bw, bh = float(x) * w, float(y) * h, float(bw) * w, float(bh) * h
                        lines.append(f"0 {(x + ox) / 1280:.6f} {(y + oy) / 1280:.6f} {bw / 1280:.6f} {bh / 1280:.6f}")
                name = f"{tag}_{k}_{g}"; cv2.imwrite(f"{Y}/images/{split}/{name}.jpg", canvas, [cv2.IMWRITE_JPEG_QUALITY, 95])
                open(f"{Y}/labels/{split}/{name}.txt", "w").write("\n".join(lines) + "\n"); n += 1
        print(split, tag, n, "pictures", flush=True)
    TEST_FROM = 1960   # seconds: last 3 minutes of the 36 min video = check set only
    tr, va = [], []
    for img in sorted(glob.glob(f"{F3}/images/*.jpg")):
        b = os.path.basename(img)[:-4]; item = (img, f"{F3}/labels/{b}.txt")
        (va if int(b[1:6]) >= TEST_FROM else tr).append(item)
    print(len(tr), "training tiles,", len(va), "check tiles")
    grids(tr, "train", "f3", 4)      # 4 shuffled copies so ~400 tiles weigh against thousands of SoccerTrack tiles
    grids(va, "val", "f3val", 1)
    old = [a.old] if a.old else []
    if old:
        zipfile.ZipFile(old[0]).extractall(f"{WORK}/old")
        for im in glob.glob(f"{WORK}/old/images/*.jpg"):
            b = os.path.basename(im)[:-4]; shutil.copy(im, f"{Y}/images/train/{b}.jpg"); shutil.copy(f"{WORK}/old/labels/{b}.txt", f"{Y}/labels/train/{b}.txt")
        print("added the old short-clip tiles", flush=True)
    print("train pictures:", len(os.listdir(f"{Y}/images/train")), " check pictures:", len(os.listdir(f"{Y}/images/val")))
    open(f"{Y}/data.yaml", "w").write(f"path: {Y}\ntrain: images/train\nval: images/val\nnames:\n  0: player\n")
    from ultralytics import YOLO
    init, epochs = (a.init, 12) if a.init else ("yolo11s.pt", 20)
    print("starting from", init, "for", epochs, "epochs", flush=True)
    YOLO(init).train(data=f"{Y}/data.yaml", imgsz=1280, epochs=epochs, batch=a.batch, workers=4, cache=False, patience=6,
                     hsv_h=0.5, hsv_s=0.9, hsv_v=0.6, project=OUT, name="player_v3", exist_ok=True, plots=True, device=0)
    YOLO(f"{OUT}/player_v3/weights/best.pt").export(format="onnx", dynamic=True, simplify=True)
    print("F3-P DONE:", f"{OUT}/player_v3/weights/best.onnx")

if __name__ == "__main__":   # needed on Windows (data loader workers re-import this file)
    main()
