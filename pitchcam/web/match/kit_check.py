"""Shirt check for boxes.json: mark boxes whose shirt clearly belongs to the other team.

Usage: python3 kit_check.py boxes.json footage_clean.mp4
Adds a 7th field to every box row: 1 = shirt looks like the other team's, 0 = fine or too small to tell.

Why: the tracker sometimes leaves a label on the wrong player (an estimated box for a hidden player lands on the
player in front, two players share one box, or an identity slips: A9 on a dark-shirted player at frames 172-220 of
the test clip). The page uses the flag so it never joins a line through, or names, a box that shows the wrong
shirt. The real fix belongs in the tracker (kit splitting in pitchmap.py); this only keeps the drawing honest.

Method: median lightness (CIELAB L) of the non-grass pixels in the upper body of each box, compared with each
team's own median over the clip (measured, so no kit colour is hard-coded). Lightness separates the test clip's
white and dark kits; two kits of similar lightness would need hue as well.
"""
import json, sys
import cv2, numpy as np

MIN_H = 14          # px in the video: smaller boxes are a few pixels of shirt, too few to judge
GREEN_A = 122       # CIELAB a* below this (128 = neutral) is grass
NEAR, FAR = .35, .65  # flag only when within 35% of the gap of the other team AND over 65% away from its own

def team(s):
    return "A" if s[0] == "A" or s == "GK A" else "B" if s[0] == "B" or s == "GK B" else "R"

def main(boxes_path, video_path):
    B = json.load(open(boxes_path)); cap = cv2.VideoCapture(video_path)
    sx = cap.get(3) / B["pano"][0]; sy = cap.get(4) / B["pano"][1]
    light = {}; i = 0
    while True:
        ok, im = cap.read()
        if not ok: break
        rows = B["frames"].get(str(i))
        if rows:
            lab = cv2.cvtColor(im, cv2.COLOR_BGR2LAB)
            for r in rows:
                x0, y0, x1, y1 = r[1] * sx, r[2] * sy, r[3] * sx, r[4] * sy; h, w = y1 - y0, x1 - x0
                if h < MIN_H or team(r[0]) == "R" or r[0].startswith("GK"): continue
                p = lab[int(y0 + .15 * h):int(y0 + .5 * h), int(x0 + .2 * w):int(x0 + .8 * w)].reshape(-1, 3).astype(float)
                q = p[p[:, 1] >= GREEN_A]
                if len(q) >= max(4, .25 * len(p)): light[(i, r[0])] = float(np.median(q[:, 0]))
        i += 1
    med = {t: float(np.median([l for (f, n), l in light.items() if team(n) == t])) for t in "AB"}
    gap = abs(med["A"] - med["B"]); n = 0
    for f, rows in B["frames"].items():
        for r in rows:
            l = light.get((int(f), r[0])); t = team(r[0]); bad = 0
            if l is not None and t in "AB":
                o = med["B" if t == "A" else "A"]
                bad = int(abs(l - o) < NEAR * gap and abs(l - med[t]) > FAR * gap)
            del r[6:]; r.append(bad); n += bad
    json.dump(B, open(boxes_path, "w"), separators=(",", ":"))
    print(f"team shirt lightness {med}; flagged {n} boxes of {len(light)} checked")

if __name__ == "__main__":
    main(*sys.argv[1:3])
