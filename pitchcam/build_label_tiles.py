"""Turn the owner's corrected tiles (labelling artifact, collection `labels`) into a YOLO training set.

Bench players, subs warming up and coaches stand just outside the lines. The owner removed some of those boxes and
kept others, so as labels they contradict each other. We don't want them as players or as background, so the
ground just outside the pitch (OUT_BAND metres past the lines) is filled with grey 114 (the detector's padding value)
and every box whose feet are past the line is dropped. Pixels inside a kept player's box are never greyed, so a
far-side player whose head sticks up over the fence keeps it. Sky and buildings are left alone (their pixels do not
project onto the ground near the pitch), so the background still looks like real footage.

Usage: python3 pitchcam/build_label_tiles.py LABELS_DIR FRAMES_DIR CAM.json OUT_DIR
  LABELS_DIR: one JSON per tile (id tSSSSS_x0_y0, fields boxes/x0/y0, boxes in tile px)
  FRAMES_DIR: the 3584 px frames from video_prelabel.py (SSSSS.jpg)
"""
import glob, json, os, sys
import cv2, numpy as np
from vision_bench import ground

TILE = 640
OUT_BAND = 15.0   # metres past the lines that get greyed: covers benches and warm-up areas, not the sky
LINE = 0.0        # feet past a line = off the pitch (calibration median error ~0.5 m); throw-in takers get greyed, the tracker keeps them


def main(labels, frames, cam, out):
    C = json.load(open(cam)); hl, hw = C["L"] / 2, C["W"] / 2
    for d in ("images", "labels", "preview"): os.makedirs(os.path.join(out, d), exist_ok=True)
    dropped = kept = 0
    for f in sorted(glob.glob(os.path.join(labels, "*.json"))):
        tid = os.path.basename(f)[:-5]; d = json.load(open(f)); d = d.get("data", d)
        sec, x0, y0 = int(tid[1:6]), d["x0"], d["y0"]
        frame = cv2.imread(os.path.join(frames, f"{sec:05d}.jpg"))
        s = C["size"][0] / frame.shape[1]; img = frame[y0:y0 + TILE, x0:x0 + TILE].copy()
        # ground position of every tile pixel
        yy, xx = np.mgrid[0:img.shape[0], 0:img.shape[1]]
        g = ground(C["params"], np.c_[(xx.ravel() + x0) * s, (yy.ravel() + y0) * s]).reshape(*xx.shape, 2)
        past = np.maximum(np.abs(g[..., 0]) - hl, np.abs(g[..., 1]) - hw)
        mask = (past > LINE) & (past < OUT_BAND)
        boxes = []
        for b in d["boxes"]:
            # clamp to the tile: training pastes 4 tiles side by side, so a box past the edge would label the next tile
            b = [min(max(v, 0), TILE) for v in b[:4]]
            if b[2] - b[0] < 2 or b[3] - b[1] < 2: continue
            foot = ground(C["params"], np.array([[(x0 + (b[0] + b[2]) / 2) * s, (y0 + b[3]) * s]]))[0]
            if max(abs(foot[0]) - hl, abs(foot[1]) - hw) > LINE: dropped += 1; continue
            boxes.append(b); kept += 1
        for b in boxes:
            mask[max(0, int(b[1])):int(b[3]) + 1, max(0, int(b[0])):int(b[2]) + 1] = False
        img[mask] = 114
        cv2.imwrite(os.path.join(out, "images", tid + ".jpg"), img, [cv2.IMWRITE_JPEG_QUALITY, 95])
        H, W = img.shape[:2]
        with open(os.path.join(out, "labels", tid + ".txt"), "w") as o:
            for b in boxes:
                o.write(f"0 {(b[0]+b[2])/2/W:.6f} {(b[1]+b[3])/2/H:.6f} {(b[2]-b[0])/W:.6f} {(b[3]-b[1])/H:.6f}\n")
        pv = img.copy()
        for b in boxes: cv2.rectangle(pv, (int(b[0]), int(b[1])), (int(b[2]), int(b[3])), (0, 255, 0), 1)
        cv2.imwrite(os.path.join(out, "preview", tid + ".jpg"), pv)
    print(f"{len(glob.glob(os.path.join(out, 'images', '*.jpg')))} tiles, {kept} boxes kept, {dropped} off-pitch boxes dropped")


if __name__ == "__main__":
    main(*sys.argv[1:5])
