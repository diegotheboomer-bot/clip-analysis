"""Adds the real shirt colours to a match file of the club app: kit_colour.py WATCH_DIR FILE.json [FILE.json ...]

Measured on the shirts in the follow video (middle of the upper body of clear, big boxes, median of all). Uses the pieces that
are in WATCH_DIR/v1 and v2; two or three are enough. The page brightens the colour for the dark background, see ink() in rings.js."""
import json, sys
from pathlib import Path
import cv2
import numpy as np

W = Path(sys.argv[1]); slots = json.load(open(W / "summary.json"))["slots"]; px = {"A": [], "B": []}
for video in sorted(W.glob("v[12]/follow_*.mp4")):
    c = json.load(open(W / "c" / f"h{video.parent.name[1]}_{video.stem[-3:]}.json")); path = np.array(c["path"]).reshape(-1, 3); v = cv2.VideoCapture(str(video))
    for off, row in list(zip(c["bf"], c["b"]))[::150]:
        v.set(cv2.CAP_PROP_POS_FRAMES, off); ok, im = v.read()
        if not ok: continue
        x0, y0, w = path[min(off, len(path) - 1)]; z = im.shape[1] / w
        for q in np.array(row).reshape(-1, 6):
            s = slots[int(q[0])] if q[0] < len(slots) else "REF"
            if s[0] not in px or q[5]: continue        # keepers, the referee and guessed boxes say nothing about the kit
            a, b, r, d = (int(t) for t in ((q[1] - x0) * z, (q[2] - y0) * z, (q[3] - x0) * z, (q[4] - y0) * z))
            if d - b < 110 or a < 0 or b < 0 or r > im.shape[1] or d > im.shape[0]: continue
            shirt = im[b + int((d - b) * .22):b + int((d - b) * .42), a + int((r - a) * .35):a + int((r - a) * .65)]
            if shirt.size: px[s[0]].append(np.median(shirt.reshape(-1, 3), 0)[::-1])
kit = {t: "#%02x%02x%02x" % tuple(int(q) for q in np.median(np.array(l), 0)) for t, l in px.items() if len(l) >= 10}
print(kit, {t: len(l) for t, l in px.items()})
for f in map(Path, sys.argv[2:]):
    d = json.loads(f.read_text()); d["kit"] = kit; f.write_text(json.dumps(d, separators=(",", ":")))
