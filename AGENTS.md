# AGENTS.md

Instructions for coding agents (Codex and others) working in this repository.

## What this repo is

Two related projects:

1. **Clip Analysis** (repo root: `src/`, `supabase/`): Next.js 14 web app. A coach uploads a short football
   clip (e.g. a goal conceded, exported from Veo) and gets an AI coaching breakdown with clickable timestamps and
   telestration drawn over the video. Full details in "Clip Analysis app" below.
2. **Hauk Cam** (`pitchcam/` + `hardware/`): a low-cost alternative to Veo for amateur football. A Raspberry Pi 5 with
   two Camera Module 3 Wide cameras records the whole pitch; software stitches the two videos, calibrates the pitch,
   detects and tracks players (and later the ball), and produces boxes-on-video, a 2D pitch view, heatmaps and stats.
   Most current work is here. The folder is still called `pitchcam/` (old name); the product name is **Hauk Cam**.

The two share no code. The web app uses Gemini for everything; Hauk Cam uses our own trained detector.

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

## Clip Analysis app

Next.js 14 (app router), React 18, TypeScript (strict, `noUnusedLocals/Parameters`), Tailwind 3, `@supabase/supabase-js`.
No database, no login, no Gemini SDK (plain `fetch` to the REST API). Built for Vercel (import the repo, preset: Next.js); limits below assume it.

### Flow (one run of `ClipAnalyzer.run()`)

1. **Pick clip** in the browser: MP4/MOV/WebM, ≤ 50 MB, ≤ 120 s (checked client-side via the `<video>` duration and
   again on the server). User gives their team's kit colour (required), opponent colour, format (11v11/9v9/7v7/5v5)
   and optional notes.
2. **Upload** (`stage = "uploading"`): `POST /api/upload-url` returns a one-off signed upload path + token; the browser
   uploads the file straight to the private Supabase Storage bucket `clips` with `uploadToSignedUrl`. This exists
   because Vercel caps request bodies at ~4.5 MB, so video can't go through our API routes.
3. **Analyse** (`stage = "watching"`): `POST /api/analyse` downloads the clip from Storage, uploads it to the Gemini
   Files API (resumable upload), polls until the file is `ACTIVE`, then calls `generateContent` with a JSON schema.
   Video is sampled at 5 fps for clips ≤ 60 s, 2 fps otherwise (football is too fast for the 1 fps default). The clip
   is deleted from Gemini **and** Supabase in a `finally` block, success or failure. 429s become "busy, try again".
4. **Timeline**: `buildMoments()` flattens the analysis into moments (key moment, goal causes = errors, done-well =
   good), sorted by time, timestamps clamped to the clip length. `drawOrder()` picks up to 8 to draw: key, major
   errors, minor errors, good.
5. **Draw** (`stage = "drawing"`): for each chosen moment the browser grabs a still (`captureFrames`, hidden `<video>`,
   up to 1920 px wide so the small ball survives), then with 3 parallel workers:
   - `POST /api/detect` → ball + every person (boxes, team, optional pitch metres);
   - `markFrame()` draws a white number above each detected person (Set-of-Mark);
   - `POST /api/annotate` with the numbered frame + detection + the claim → the model first **checks** the claim
     (`supported` / `not_visible` / `contradicted`), then draws shapes that refer to players **by number**. The server
     turns numbers into coordinates from the detector (`resolveShapes`), so the model never guesses positions.
6. **Review**: claims the frame check `contradicted` are removed from the review and listed separately with the
   reason. The user steps through moments (← / →), toggles labels/lines, full screen (`F`, Esc).

### Files

| Path | What |
|---|---|
| `src/app/page.tsx`, `layout.tsx`, `globals.css` | Single page; renders `<ClipAnalyzer />`. Theme colour `#0e1014`. |
| `src/components/ClipAnalyzer.tsx` | All client UI and the run flow above: form + kit picker, upload/progress steps, video player with overlay, timeline, moment cards, removed-claims list, full screen, keyboard shortcuts. Ignores results from a stale run (`runId`). |
| `src/components/Telestration.tsx` | SVG overlay in pixels (measures itself): player boxes + glowing rings, tapered arrows, lines, gap markers, hatched zones; tones error `#ff4d5e` / good `#22e39a` / info `#ffd23f`. Labels are placed by trying positions around the target and picking the one covering the fewest players/ball/other labels (`avoid` boxes), with a leader line back. `compact` = thumbnail mode. |
| `src/app/api/upload-url/route.ts` | Validates type/size, returns `{path, token}` for `clips/<timestamp>-<uuid>.<ext>`. |
| `src/app/api/analyse/route.ts` | Node runtime, `maxDuration 300`. Validates path (`^[\w-]+\.(mp4|mov|webm)$`) and inputs (length-capped strings), runs the analysis, always deletes the clip. |
| `src/app/api/detect/route.ts` | `maxDuration 60`. One frame (data URL) → `Detection`. |
| `src/app/api/annotate/route.ts` | `maxDuration 120`. Numbered frame + echoed detection (re-validated by `parseDetection`) + moment → `Annotation`. |
| `src/lib/gemini.ts` | Server only. `analyseClip` (system prompt + `ANALYSIS_SCHEMA`), `detectFrame` (`DETECT_SCHEMA`), `annotateFrame` (`ANNOTATION_SCHEMA`, numbered-frame rules), `resolveShapes`, `zoneAround` (lens between 2 players / shrunk convex hull of 3+), `measuredFacts`, Files API helpers. `MAX_CLIP_SECONDS = 120`. |
| `src/lib/detect.ts` | Server only. `detectAll`: Gemini detection, plus Roboflow players and pitch keypoints when enabled; Roboflow boxes take team from the best-IoU Gemini box (> 0.25); projects feet to pitch metres when calibrated. |
| `src/lib/roboflow.ts` | Server only. Hosted Roboflow models (`football-players-detection-3zvbc/10`, `football-field-detection-f07vi/14`, overridable by env). **Opt-in** (see env vars) because on amateur 3G/Veo footage they did worse than Gemini: missed central players, double-counted others, misplaced pitch lines. |
| `src/lib/pitch.ts` | 32 pitch landmarks (Roboflow/`roboflow/sports` order) with Laws-of-the-Game box sizes on an assumed 105 × 68 m pitch; least-squares homography; refuses a calibration with < 4 points, landmarks on one line, or mean error > 2.5 m; `onPitch` rejects projections > 8 m off the pitch. |
| `src/lib/frames.ts` | Client. `captureFrames` (JPEG 0.85) and `markFrame` (Set-of-Mark numbers, JPEG 0.9). |
| `src/lib/frameRequest.ts` | Server only. `parseFrame` (data URL, jpeg/png/webp, ≤ 4,000,000 base64 chars ≈ 3 MB to stay under Vercel's body cap), `parseDetection` (clamps boxes to 0-1000, max 40 people, pitch coords \|v\| < 200). |
| `src/lib/moments.ts` | `toSeconds` ("01:23.4", "1:23", "0:01:23"), `formatTime`, `buildMoments`, `drawOrder`. |
| `src/lib/types.ts` | Shared types: `ClipContext`, `ClipAnalysis` (outcome, verdict, summary, key_moment, goal_causes, done_well, prevention, coaching_points, unclear), `Shape`, `Annotation`, `Detection`, `Moment`. Boxes are Gemini-style `[ymin, xmin, ymax, xmax]` on a 0-1000 grid. |
| `src/lib/supabaseClient.ts` / `supabaseAdmin.ts` | Browser client (anon key, uploads only) / server service-role client (`server-only`), `CLIPS_BUCKET = "clips"`, `MAX_CLIP_BYTES = 50 MB`. |
| `supabase/clips-storage.sql` | Creates the private `clips` bucket: 50 MB limit (Supabase free-tier per-file cap), mp4/quicktime/webm only. Run once in the SQL editor. |

### Accuracy rules built into the prompts (keep them)

The owner's priority is that the app never states wrong things. Don't weaken these without being asked:
- Only state what is visible; a wrong claim is worse than a missing one. Check a blamed player was close enough to
  matter at that moment (2D elevated view: depth is misleading; judge it from pitch markings).
- No invented shirt numbers or names (kit colour + position instead); never state distances in metres from vision.
- Every point has a `MM:SS.s` timestamp and an honest `confidence`; `low`-confidence causes/good points are moved
  to `unclear` by `analyseClip`, not shown as findings.
- Frame check before drawing; `contradicted` claims are hidden from the review. Shapes only if `supported`.
- Distances shown on drawings come only from calibration (`gap` labels are computed, any "Xm" in model labels is
  stripped). Without calibration the brief tells the model there are no measured distances.
- 2–4 shapes per frame, labels ≤ 3 words. The earlier 2D tactics board was removed on purpose ("accuracy first").

### Environment variables (`.env.example`; real values in `.env.local`, never committed)

| Var | Needed | Notes |
|---|---|---|
| `GEMINI_API_KEY` | yes | Server only, sent as `x-goog-api-key`. |
| `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY` | yes | Browser upload client. |
| `SUPABASE_SERVICE_ROLE_KEY` | yes | Server only (signed URLs, download, delete). |
| `GEMINI_ANALYSIS_MODEL` | no | Clip analysis + frame annotation model. Default is a paid-only model (see `gemini.ts`); the README names a free-tier alternative. |
| `GEMINI_DETECT_MODEL` | no | Spatial detection model for `/api/detect` (default in `gemini.ts`). |
| `ROBOFLOW_API_KEY` + `ROBOFLOW_PLAYERS=on` / `ROBOFLOW_CALIBRATION=on` | no | Experimental, off by default. Calibration feeds "measured" distances to the model, so a wrong calibration is worse than none. |
| `ROBOFLOW_PLAYERS_MODEL`, `ROBOFLOW_PITCH_MODEL` | no | Override the Roboflow model IDs. |

Model IDs change over time: check the current Gemini model list before changing defaults, and don't guess IDs.

### Commands and checks

```bash
npm install
npm run dev            # http://localhost:3000 (needs .env.local)
npx tsc --noEmit       # type check (passes as of this file)
npm run build          # production build
```

There are no automated tests and no linter config. Before committing app changes: run the type check, and test a
real clip end to end (upload → analysis → drawings) if the change touches the flow, prompts or schemas.

### Known limits / things to watch

- **No auth**: anyone who can reach a deployed URL spends the owner's Gemini credits. Add protection before sharing
  publicly (the old app password was removed in an earlier commit).
- Vercel limits: ~4.5 MB request bodies (hence signed uploads and the frame size cap), and function `maxDuration`
  values above depend on the Vercel plan.
- Supabase free tier: 50 MB per file. Clips are deleted after analysis; nothing else is stored.
- Prompts assume Veo-style footage (wide, elevated, auto-panning). Kit colours are user input, not hard-coded.
- Pitch calibration assumes 105 × 68 m; amateur pitches differ, so measured distances are approximate even when on.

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
| `hardware/camera_case_v4.scad` (+ `_body/_lid/_tray.stl`) | Current case: v3 internals (power bank, Pi tray, 90° cameras, sealed lid, 1/4" nut, USB-C socket) in a hawk-styled shell: brow/beak lid overhang, rear nape hood, 45° rain louvres for exhaust, floor intake under baffles, finger grooves. Older versions v1–v3 kept for reference. `hardware/README.md` (case notes v1/v2) and `PRINT_SPEC*.md` (print requests) describe the older versions. |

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

1. **Ball**: model trained (TeamTrack, Kaggle; `best.onnx` on the owner's Drive). Scored on `pano5_ball_key.json` (36 ball frames, 5 not-visible)
   run on 640 px tiles upscaled to 1280, as it was trained: frame by frame, the most confident box is the ball in about
   half the frames; the model's position is accurate (median 1.1 px) when it fires. `pitchcam/balltrack.py` links candidates
   into one path (Viterbi; velocity changes cost, kicks capped; fixed objects removed; short gaps filled): 26/36 found,
   1 wrong, 1 false ball on a not-visible frame, vs 19/36 for the best per-frame rule. Settings 26-30/36 depending on
   `CONF0`. Remaining: the player-proximity rule (direction changes only near a player or bounce), ground vs air handling,
   a continuous (every-frame) key, and checking what fools the model. Original text of this item follows.
   score our TeamTrack-trained ball model against `pano5_ball_key.json`. Known risk: trained on 640 px tiles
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
