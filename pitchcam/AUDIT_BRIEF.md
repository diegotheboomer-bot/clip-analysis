# PitchCam — audit brief

Please audit this system: find bugs, wrong assumptions, weak methods and better approaches. Be specific (file, function, line) and say how you'd verify each point.

## What it is

A low-cost alternative to Veo for amateur football: two wide-angle cameras on a pole record the whole pitch, and software turns the video into a stitched panorama, player positions on a 2D pitch, heatmaps and stats. Prototype hardware: Raspberry Pi 5 (2 GB) + 2× Raspberry Pi Camera Module 3 Wide in a 3D-printed case, power bank, on a borrowed Veo stand. The test footage so far is a 30-second clip from two other wide-angle (fisheye) cameras at one pitch, not yet from the Pi rig.

## Pipeline (files in this folder)

| Stage | File | Method |
|---|---|---|
| Record | `recorder.py`, `server.py`, `static/index.html`, `setup.sh` | Picamera2, two cameras, H.264 (libx264 on Pi 5), sensor timestamps for sync, phone control page over the Pi's own Wi-Fi hotspot, safety stop on heat (82 °C) and low storage, power-cut recovery. Tested only in a simulator, not on real hardware yet. |
| Stitch | `stitch.py` | Audio (or sensor timestamp) sync → median "empty pitch" background → automatic fisheye focal estimate (maximise RANSAC-homography inliers between the two views) → OpenCV Stitcher (spherical) on the corrected backgrounds → one remap per frame → per-frame dynamic-programming seam through low-difference pixels (goes around players) → gain match. Saves geometry + background for later stages. |
| Pitch calibration | `pitchmap.py` `calibrate()` | User taps known landmarks (corners, penalty-box corners, spots) on the background; per-camera ground-plane homography + unknown pitch length/width fitted by least squares using fixed 11v11 box dimensions; refined by tracing white lines (touchlines, halfway line) near where the first fit predicts them. |
| Detect | `pitchmap.py` `detect()` | Our own YOLO11s trained on SoccerTrack v2 + our clip's first 15 s (ONNX), run on the full panorama at native resolution, BoT-SORT (no re-ID for ONNX). The general COCO YOLO11s fills gaps — used only for the referee (our model was trained without referee labels). |
| Who is who | `pitchmap.py` `kits()`, `label_detections()` | Per-match: shirt-colour descriptor (hue × saturation histogram + dark/mid/bright shares of upper-body pixels that differ from the empty-pitch background), k-means into groups, the user labels groups (Team A/B, keepers, referee, not a player). A track piece votes on its role. Tracks with low average detector confidence (<0.55; players ~0.85) are dropped as non-players. |
| Track | `pitchmap.py` `slot_tracking()` | Fixed head count: 10 outfield slots per team + 1 keeper each + 1 referee. Hungarian matching in pitch metres with motion prediction and a physical gate (max 9 m/s). Unseen slots coast. Occlusion: if a slot's last box overlaps someone in front of it in the picture, it is "behind" them — moves with them and can only be re-found next to them. Lost slots re-find only someone within running reach. Kalman (RTS) smoothing with distance-dependent noise, sprint-speed clamp. |
| Output | `pitchmap.py` `render()`, `heatmap_data.py`, `web/heatmap/index.html` | Boxes-on-footage video (dashed boxes = estimated hidden players), 2D pitch video, positions CSV, heatmap page (player tracks, distance, top speed, team width/depth/line height). |
| Train | `training/*.ipynb` | Kaggle/Colab notebooks: player model (SoccerTrack v2 MOT clips as 1280 px full-res tiles, grey copies + strong hue/saturation augmentation, our clip's auto-labelled tiles ×3) and ball model (TeamTrack football side view, ball boxed every frame, 640 px tiles trained at 1280). |

## Data and licences

- SoccerTrack v2 (Scott et al. 2025): CC BY 4.0 data, MIT code. Used: MOT subset (10 four-minute panoramic clips, all 22 players boxed every frame; no referee, no ball).
- TeamTrack (Scott et al. 2024): MIT. Used: football side-view clips with per-frame ball boxes.
- Ultralytics YOLO: AGPL-3.0 — a closed commercial product needs an Enterprise licence or a switch to a permissive detector (e.g. RT-DETR / RF-DETR / YOLOX). Open question.

## Test data (`testdata/`)

- `pano5_answer_key.json`: 31 hand-checked frames of the test clip (708 people, feet position + role, panorama pixels).
- `pano5_ball_key.json`: 41 frames with the ball clicked (or null = not visible).
- `pano5_points.json` (pitch landmarks), `pano5_kits.json` (colour-group labels).
- Scoring: `pitchmap.py score` — Hungarian match within 2 m on the pitch; found / extra / role accuracy / position error.

## Results so far (last 15 s of the clip — never used in training)

| Version | Found | Extra dots | Right role |
|---|---|---|---|
| General COCO model + piece tracking | 92% | 16 | 95% |
| Our model round 1 (SoccerTrack only) | ~58% (missed black kits: 7%) | — | — |
| Our model round 2 + referee filler | 96% | 13 | 99% |
| + fixed slots, non-player filter, occlusion reasoning | 96% | 15 | 100% |
| + momentum smoothing, occlusion needs real overlap within 4 m (current) | 97% | 12 | 98% |

Detector alone on those frames: general model finds 94.8% with 43 false boxes; ours 91.6% with 4 (the difference is the referee, which ours ignores by design). Ball model: training; not yet scored.

## Known weaknesses / please check

1. Everything is measured on ONE 30-second clip from ONE match; 15 s of it was in training. How to evaluate generalisation properly with little data?
2. Identity: slots can swap when players cross; no re-ID, no jersey numbers. Best affordable approach for amateur footage (players ~30–60 px tall)?
3. Occlusion logic (`slot_tracking`): picture-overlap "behind" rule, constant pitch offset while hidden — failure modes?
4. Kit grouping needs per-match manual labels; colour histogram on upper body. Better automatic team split (e.g. embeddings + clustering)?
5. Calibration: single homography per camera on fisheye-corrected images; residual 0.1–1.3 m at landmarks. Is the fisheye model (equidistant, f estimated from inlier count) sound?
6. Stitching parallax: players crossing the seam look slightly distorted.
7. Ball: planned physics — straight/decelerating paths between touches, direction changes only near a player or a bounce, reject impossible detections, fill gaps. Suggested method (e.g. TrackNet/WASB-style heatmaps, Kalman with touch events)?
8. Speed/compute: detection ~1 s/frame on CPU; a 90-minute match needs a GPU. Cheapest reliable deployment?
9. Pi 5 cannot hardware-encode H.264; two 1080p streams in software — risks?
10. Licensing for a commercial product (AGPL YOLO, CC BY data).
