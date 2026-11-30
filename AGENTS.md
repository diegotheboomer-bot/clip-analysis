# AGENTS.md

Instructions for coding agents (Codex and others) working in this repository.

## What this repo is

Two related projects:

1. **Clip Analysis** (repo root: `src/`, `supabase/`): Next.js 14 app. Upload a short football clip, Gemini returns a
   timestamped coaching breakdown with telestration. See `README.md`. `npm install && npm run dev`.
2. **Hauk Cam** (`pitchcam/` + `hardware/`): a low-cost alternative to Veo for amateur football. A Raspberry Pi 5 with
   two Camera Module 3 Wide cameras records the whole pitch; software stitches the two videos, calibrates the pitch,
   detects and tracks players (and later the ball), and produces boxes-on-video, a 2D pitch view, heatmaps and stats.
   Most current work is here. The folder is still called `pitchcam/` (old name); the product name is **Hauk Cam**.

## How the owner wants you to work

- Don't cut corners, research properly, never make things up. If something is unverified, say so.
- Don't over-engineer or over-explain. Short, plain answers.
- **Top priority: player and ball detection/tracking quality.** UI and 2D views come second.
- Measure before and after every tracking change (see "Scoring") and look at the actual video frames, not just numbers.
- Physics rules the owner cares about: players never vanish or teleport (11 v 11 + 1 referee, fixed slots); a hidden
  player is behind whoever is in front of them; the ball only changes direction when kicked, touched or bouncing.
- Kit colours differ per match, so nothing about kit colours may be hard-coded.

## Hard rules

- Never commit secrets (`.env.local`, API keys, tokens). The Hugging Face token lives only in Kaggle/Colab secrets.
- Do not download or load third-party model weights (`.pt` etc.) from unvetted sources. Use our own trained ONNX
  exports (`player_v2.onnx`, the ball model when ready) or official Ultralytics base weights (`yolo11s.pt`).
- Licensing: Ultralytics YOLO is AGPL-3.0 (a closed commercial product needs an Enterprise licence or a switch to an
  Apache-2.0 detector such as RF-DETR / D-FINE / RT-DETRv2 / YOLOX). SoccerTrack v2 is CC BY 4.0, TeamTrack is MIT,
  SoccerTrack v1 is LGPL. Check licences before adding any dataset or model.
- Keep `pitchmap.py` compatible with Python 3.11 (Pi OS Bookworm): no nested same-type quotes in f-strings.
  Check with `python3.11 -m py_compile pitchcam/pitchmap.py`.
- Don't put AI model names/IDs in commit messages or code comments. Open pull requests only when asked.

## Layout (Hauk Cam)

| Path | What |
|---|---|
| `pitchcam/recorder.py`, `server.py`, `static/index.html`, `setup.sh`, `pitchcam.service` | Pi recorder: two cameras, H.264 (software on Pi 5), per-frame timestamps, phone control page over the `HaukCam` Wi-Fi hotspot (10.42.0.1:8080). Quality presets High (2304×1296, 12 Mbps, default) / Standard (1080p, 8 Mbps). Only tested in `--simulate` mode so far. |
| `pitchcam/stitch.py` | Audio or timestamp sync, fisheye focal auto-estimate, OpenCV stitcher, per-frame seam around players. Writes `pano.mp4`, `pano.geometry.npz`, `pano.background.jpg`. |
| `pitchcam/pitchmap.py` | Main pipeline. Subcommands: `detect`, `kits`, `render`, `score`. Calibration from tapped landmarks + line tracing; per-match kit groups; fixed-slot tracking (`slot_tracking`), occlusion ("behind") logic, kit-change splitting (`split_on_kit`), appearance-based swap fixing (`body_look`, `fix_swaps`, writes `pano.review.json`), Kalman/RTS smoothing. |
| `pitchcam/heatmap_data.py`, `pitchcam/web/heatmap/` | Positions CSV → heatmap page data (labels match the boxes video slots). |
| `pitchcam/training/*.ipynb` | Kaggle/Colab training notebooks: players (SoccerTrack v2 + our tiles) and ball (TeamTrack). |
| `pitchcam/testdata/` | Answer keys (players: 31 frames / 708 people; ball: 41 frames), pitch points, kit labels for the test clip. |
| `pitchcam/brand/` | Hauk logo: `hauk-wordmark.svg`, `hauk-icon.svg`, `hauk-wordmark-mono.svg` (single colour, used for CAD engraving). |
| `pitchcam/AUDIT_BRIEF.md` | Full pipeline description and open questions (used for an external audit). |
| `hardware/camera_case_v4.scad` (+ `_body/_lid/_tray.stl`) | Current case: v3 internals (power bank, Pi tray, 90° cameras, sealed lid, 1/4" nut, USB-C socket) in a hawk-styled shell: brow/beak lid overhang, rear nape hood, 45° rain louvres for exhaust, floor intake under baffles, finger grooves. Older versions v1–v3 kept for reference. |

## Commands

```bash
# Recorder without a Pi
python3 pitchcam/server.py --simulate --out /tmp/rec      # then open http://localhost:8080

# Pipeline (needs the test video and its stitch outputs, which are NOT in git: pano5.mp4,
# pano5.geometry.npz, pano5.background.jpg, pano5.tracks.jsonl, pano5.kits/ — ask the owner)
python3 pitchcam/pitchmap.py detect pano5.mp4 --model player_v2.onnx --extra-model yolo11s.pt
python3 pitchcam/pitchmap.py kits pano5.mp4 pitchcam/testdata/pano5_points.json --groups 9
python3 pitchcam/pitchmap.py render pano5.mp4 pitchcam/testdata/pano5_points.json pitchcam/testdata/pano5_kits.json
python3 pitchcam/pitchmap.py score pano5.mp4 pitchcam/testdata/pano5_points.json pitchcam/testdata/pano5_answer_key.json

# Case: export printable parts (OpenSCAD 2021+, headless needs xvfb-run)
xvfb-run -a openscad -D 'part="body"' -o hardware/camera_case_v4_body.stl hardware/camera_case_v4.scad
```

## Scoring

- `score` matches our positions to the answer key within 2 m on the pitch: found %, extra dots, right role %, median error.
- The first 15 s of the test clip were used in training. Judge generalisation on frames ≥ 450 only
  (filter `pano5_answer_key.json` to `frame >= 450`; that subset is 15 frames / 345 people).
- Current results (player_v2 + referee filler + slots + occlusion + kit split + swap fixing):
  last 15 s: found 97%, 11 extra, right role 100%, median 0.29 m. Whole clip: found 94%, 46 extra, 99%, 0.31 m.
- Known issue with the key itself: several far-side clicks are on players' waists, not feet, which counts some
  correct dots as "extra". Don't tune tracking to those.
- No ball scoring yet; `pano5_ball_key.json` is ready for it.

## Open work (in priority order)

1. **Ball**: score our TeamTrack-trained ball model against `pano5_ball_key.json`. Known risk: trained on 640 px tiles
   at imgsz 1280 (ball enlarged 2×), so it may need upscaled inference tiles or retraining at native scale. Then ball
   physics in **image** coordinates (straight/decelerating between touches; direction changes only near a player or
   at a bounce; reject impossible detections; fill gaps), project to the pitch only at ground contact, draw in the boxes video.
2. **Identity**: a review page for `pano.review.json` (show each unclear meeting as two short clips, Swap/Keep);
   an ID-swap metric needs a short persistent-ID answer key from the owner.
3. **Real Pi rig** (when built): test dropped frames at High quality; make `stitch.py` align frames by the per-frame
   pts files (currently only the first-frame timestamp is used, so a dropped frame desyncs the cameras); write
   fragmented MP4 directly or reserve disk for muxing; lock AWB/exposure on both cameras; calibrate the Pi lens once
   with a ChArUco board (it is not an equidistant fisheye); check the lens hole doesn't vignette the corners.
4. Data: ~1,000–1,500 corrected frames from 10+ matches of our own footage (pre-label with our model, correct in
   CVAT), plus ~10–20 min of ball footage labelled by clicking direction changes and interpolating.

## Style

- Python: plain functions, constants at the top of `pitchmap.py` with a comment saying what they mean and why the
  value. Comments explain *why*, in plain English.
- Phone page (`pitchcam/static/index.html`): single self-contained file, black and white "liquid glass", red only
  for recording, no external assets. Test it in a phone-sized browser against `server.py --simulate`.
