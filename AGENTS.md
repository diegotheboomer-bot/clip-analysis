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

## Where things stand (Dec 2026): read this first

- **Product:** Hauk Cam (renamed from PitchCam). Prototype = Raspberry Pi 5 + 2 Camera Module 3 Wide in a printed case. Plan: prove the AI on the prototype, then one commercial-grade unit on a chip with a hardware encoder and built-in AI engine, then raise money. Model names ideas ("DC1" = Dual Camera gen 1) and the "own your data + stats you can trust" wedge against Veo are decided only as ideas.
- **Players:** `player_v2.onnx` (ours) + slot tracking works well on the one test clip (see Scoring). Needs footage from other matches before any accuracy claim.
- **Ball:** model v1 trained (TeamTrack; on the owner's Drive as "best (2).onnx"). Tracker `pitchcam/balltrack.py` exists. Round 2 (v2b, trained 2 Dec on TeamTrack + our first-14 s tiles) is done and scored: held-out 14/18 tracker, 16/18 with the feet rule (see Scoring). No ball training is pending; the next gain needs more labelled footage (ball between feet).
- **Phone app** (`pitchcam/static/index.html`): redesigned (black/white glass, orange accent `#f28c28`, tap to record, hold to stop, High/Standard presets). An interactive copy with a simulated camera is published as an artifact; the ball label helper page is also an artifact.
- **Case (4 Dec):** printing **`hardware/camera_case_v4.*` (design B)**. All parts are ordered (2x Camera Module 3 **Wide** still arriving). Measured by the owner: Pi 5 87.8 x 56.3 x 18.0 (no heatsink), power bank 104.7 x 68.4 x **19.3** (listing said 13.1, so the body is 62 mm tall and everything above the bank moved up 6 mm), USB-C socket body 20.6 / flange 27.7 (hole 21.2). Camera holes 21 x 12.5 and lens offset 6.15 mm above the hole-pattern middle come from the official Camera Module 3 Wide drawing. Still unmeasured: Pi height with the passive heatsink (~4 mm spare above the Pi), acrylic disc (assumed 25 x 2). Screws M2.5 (Pi/tray), M2 (cameras), M3 self-tapping, pilot 2.6 (lid, no heat-set inserts). Seal: cure-in-place silicone (bead in the groove, cling film on the lid tongue, 24 h, cut the nozzle to ~2 mm). Mount: SmallRig ball head + Arca plate on the 1/4" nut. Printed by a paid print service (not the A1 mini any more), ASA preferred, PETG fallback: current files `HaukCam_case_v7_print_service.zip` on the owner's school Drive (https://drive.google.com/file/d/1OAOyggxDd-hdq6NPERzpq72sJB3FHZGh/view, public link; lid face-down, not rotated, needs a 195 mm bed; PRINT_SPEC.txt inside; earlier Drive zips v1-v6 are wrong or superseded (v4 Pi hit the side wall, v5 cameras upside down, v6 same STLs but print notes missed supports; v5-v7 A1 mini zips trashed); Pi USB/Ethernet end goes on the USB-C socket side; inside the socket use a 90-degree USB-C plug, owner to delete). Rebuild: export STLs with OpenSCAD, lid face-down = `rotate([180,0,0]) import(lid.stl)`. Specs in `hardware/MEASUREMENTS.md`, `PRINT_SPEC_v4.md`. The Blender "Hauk Cam R4" design stays outside the repo (owner's choice).
- **Not in git (rebuild if missing):** the test panorama. Source clips are "Video Project.mp4" (left) and "Video Project 1.mp4" (right) on the owner's Drive. `python3 pitchcam/stitch.py left.mp4 right.mp4 -o pano5.mp4` with default options reproduces it (sync +1.035 s, lens f=984, 3590x962, ~862 frames; verified against the ball clicks). Working files in the cloud session scratch space are wiped between sessions.

## Session handoff (21 Dec 2026): 12 Dec "final game" stitch, lens model fixed

- **Lens:** Camera Module 3 Wide at 1080p (full-width binned 2304 mode, scaled) is a normal (rectilinear) lens, f ~818 px
  (2.75 mm / 3.36 um effective pixel); straight-edge test finds no extra distortion (k1 = 0). The old fisheye f=1181 model
  bent straight walls into a V at the join. `pitchcam/stitch_rot/` (cyl.py, rotfit2.py, k1fit.py) now uses f=818.
- **Rig geometry (measured):** cameras 91.5 deg apart, ~99 deg each = only ~8 deg overlap; ground right in front of the
  case between the two views is seen by neither camera (black wedge). Next rig: angle between cameras <= ~80-84 deg
  (15-20 deg overlap) and lenses as close together as possible.
- **Follow cam:** `stitch_rot/follow2.py` renders a virtual pinhole camera (straight lines) kept inside the recorded area.
  Sharpness limit is the 1080p cameras (median player 37 px tall); record at High, 4K sensors on the next rig.
- 12 Dec recording (Drive folder "final game"): cam1 = left, sync k = -35 frames at 1800 s, drifts 48 frames over the match.

## Session handoff (20 Dec 2026): hardware v2 direction, Veo teardown facts

- **Veo Cam 3 (verified):** Veo's certification plan PDF (support.veo.com article attachment 46891682311569) lists Jetson
  TX2 NX (4 GB Wi-Fi model, "8 GB" 5G model, unresolved), 4S1P / 4S2P (<100 Wh) Li-ion with BMS, Telit FN990 5G,
  Silex SX-PCEAC2 Wi-Fi, 65 W USB-PD charger. Teardown photo (everpc.net) ribbons read "CamFlex-334-v4" (likely Sony
  IMX334, 1/1.8", 2.0 um); both cameras on one machined aluminium block, ~40-45 deg outward each; lens bezel reportedly
  "100 deg FOV, 4K HDR, 30 FPS"; 5G battery reportedly INR18650-30Q 4S2P ~86 Wh. Job ads: stitching runs on the camera
  (GStreamer, CUDA/Vulkan), AI in the cloud. Veo has no FCC ID filings (grantee 2A3GW only).
- **Our direction:** RK3588 (prototype ROCK 5B+ 4 GB, ~EUR 99 on AliExpress, out of stock 20 Dec; 8 GB at EUR 244 is
  too much). Cameras: Radxa Camera 4K (IMX415, 75 deg stock lens, M12) with ~100 deg horizontal M12 lenses for the
  prototype; product target IMX678 (STARVIS 2, same size/pixel as Veo's IMX334). No IMX678 MIPI module with confirmed
  ROCK 5B+ support found; only Khadas Edge2 (US$339) + Khadas K-CM678-1 (~EUR 59, lens 151 deg H, needs a swap) is
  official. Final product: RK3588 compute module on our own carrier, IMX678 boards with a vendor RK3588 driver,
  moulded case; unit cost estimate ~EUR 290-500 at 1k units (estimate, no quotes yet).
- **Coverage geometry (own calc, 105x68 m, camera on halfway line):** 2x100 deg needs the camera ~5+ m back to see
  the near touchline fully; 1 m from the touchline at 6-8 m height needs ~120 deg per camera tilted ~35-40 deg down.
  The v6 case (codex/case-v6, latest 5730906) aims +-32.5 deg (140 deg total): must change to ~+-40 deg for 100 deg lenses.
- **Product goal (owner, 21 Dec):** a cheaper, more competitive Veo: retail ~EUR 999. Good low light is a must
  (evening games under floodlights), both in the prototype and the final product. The prototype may cost more than one
  final unit, but keep it lean. Prototype cameras should be the final product's sensor family so training footage matches.
- **Camera findings (21 Dec, kernel sources cloned and checked):** imx678 driver is in rockchip develop-6.1,
  friendlyarm nanopi6-v6.1.y and khadas edges-6.1.y; imx585 only in khadas. Only Khadas Edge2 (and VIM4) has ready
  device trees for IMX678/IMX585 (two cameras at 4K on CAM2+CAM3). Khadas IMX585 module: 1/1.2", F1.0, 102 deg H as
  shipped, US$215. Khadas IMX678: US$67.50, 151 deg H lens (too wide; lens mount not stated in specs/STEP).
  NanoPC-T6 + CAM415 (IMX415, 106.9 deg, US$41) is fine in daylight, weaker than Veo at night. USB IMX678 cameras
  rejected (4K only at 15 fps or MJPEG, no sync between two cameras). Power: NanoPC-T6 takes 5-20 V DC; Ansmann
  2447-3035-60 4S2P 75.6 Wh pack (IEC 62133-2, bare leads, EUR 77.40 at Reichelt) fits a 4S direct feed.
- **Case v6 (Codex):** 6 STLs, ~350 g solid ASA, owner prints in white SUNLU ASA on an Elegoo Centauri Carbon 2 (no
  CANVAS, so orange accents = separate parts). Straight USB-C into the board does not fit (needs 90 deg plug).

## Session handoff (19 Dec 2026, night): customer page, seam fix, full-quality video

- **Customer page** `pitchcam/web/watch/view.html` (live: `watch/view.html` on gh-pages; full HTML document, Pages adds no skeleton): clean video only (no boxes), ball-following Follow / Wide, pinch/drag zoom, landscape = full screen with Fill/Fit, clip editor + "Your clips" (localStorage `hauk.clips.v1`), export records the zoomed picture + Hauk logo with MediaRecorder (MP4 if the browser can, else WebM). Real-iPhone export not tested yet.
- **Seam:** `stitch.py --fast` now fades brightness across the whole overlap (low-res difference, smoothed over time, capped +-90) while detail keeps the sharp per-frame seam; the vertical line through the pitch is gone. A faint shadow in the top-left sky is inside the left camera's own picture (lens-hole vignetting: hardware). New `--crf` option.
- **Full quality (live):** both halves re-stitched at crf 14 (same geometry as `h1/h2.geometry.npz`, checked), then `build_chunks.py VIDEO x x --ball-dets x -o OUT --from-chunks chunks_hN --follow 1920x1080 --wide-w 1920 --crf 25,24 --maxrate 2500k,1500k` with `PRESET = "slow"` (re-encodes from the saved follow path, no re-track). Follow 1080p (was 720p), videos 662 MB total (site ~840 MB of the 1 GB Pages limit). New pieces are exactly 3600 frames, so `media.json` `starts` are now k*3600 (the old first piece was 3660); overlay files `c/` are independent of video piece cuts. Quality is now capped by the cameras: this match was recorded at Standard 1080p, use High next time.
- The watch page `index.html` was reverted to the earlier version (the "cards / Report tab / #f deep link" notes below are stale); `watch/report/` is live but not linked.

## Session handoff (19 Dec 2026, later): steadier boxes, old report back

- **Boxes:** `pitchcam/gapfill.py VIDEO chunks_hN -o chunks_hN_fix` post-processes build_chunks output (no re-track): seen boxes averaged over +-4 frames; a guessed (missed) player is searched for in the picture (template match forwards from the last sighting and backwards from the next; both agree = drawn solid), else kept behind the player in front (gaps >= 20 frames), all joined by an RTS smoother with an ~11 m/s cap. h1: wobble p90 0.066 -> 0.039 box heights, jumps 416 -> 385, guessed spans 8659 -> 6024; `--test` (hide real sightings, compare) 60-frame gaps off the player 4% -> 2%, 16-frame gaps p90 0.06 -> 0.11 (template offset). ~3 min per half. Map dots (pitch positions) are unchanged. Remaining: slot identity jumps (a slot re-attached to another player) need re-ID.
- **Report:** `pitchcam/web/watch/make_report.py summary.json -o site/report --names White Red --title ...` makes the old match report (Analysis chapters, players, events) for a full match, kit colours as on the watch page, every clip/Watch button opens the watch page at `#f<frame>` (frames over both halves). Copy `match.json` (16.7 MB) next to it. Live: `watch/report/`. Watch page: cards like the report, Report tab, player rows link to `report/#player/<slot>`.

## Session handoff (19 Dec 2026): phone match page with full video

- **New page** `pitchcam/web/watch/index.html` (owner: old page "boring, cluttered"; phone first). Sticky video with boxes + ball drawn live from data, possession strip as the scrubber (shots marked), Follow / Wide (swipe, auto-pans) / Whole views, double-tap sides = 10 s, landscape = full-screen video; tabs Summary (headline from the numbers, head-to-head, ball by thirds, team shape), Moments (tap = watch), Map (live 2D synced, heatmaps), Players (slot stats with the slots caveat). Dark only; kit colours measured, lightness scaled so the lighter kit reads white.
- **Video:** `pitchcam/web/match/build_chunks.py` re-runs `pitchmap.track` (same output as before, checked) and writes 2-min pieces: follow cam 1280x720 crf 21 (~16 MB), wide 1920x490 crf 23 (~10 MB), plus `chunk_NNN.json` (boxes per slot, ball px, follow crop per frame). `pitchcam/web/watch/build_site.py match.json chunks_h1 chunks_h2 -o site --names White Red --title ...` adds pitch positions per piece (`c/h1_000.json`) and `summary.json`. Encoding both halves on the 4-core box took ~1.5 h.
- **Hosting (owner, 19 Dec: not in an artifact):** public GitHub Pages, branch `gh-pages`, folder `watch/` (wrapped page, `summary.json`, `c/`, `media.json` with relative `v1/` `v2/` paths + `starts`, videos in `watch/v1|v2/`; ~680 MB, Pages limit 1 GB per site), opened from a "Full match analysed" card on the Hauk club page (`app/`, `realMatch()` in `club.js`): https://diegotheboomer-bot.github.io/clip-analysis/app/dashboard.html. `publish_pages.sh` does not build `watch/` yet (pushed by hand in batches of 8 pieces). Earlier copy: artifact https://claude.ai/artifact/XA5tMLgbVdkWuoyFdzt7Rg (same link as before; declares `assets`). Videos are artifact assets (1 GiB / 5000 files per artifact; 32 MB each), listed in `media.json`; overlay files are published files (256 MB per version). Local test: serve with HTTP range support and wrap the page in a doctype + viewport skeleton (the host adds it; without it phones lay out at 980 px).
- Follow cam is fairly wide (crop 1010-1525 px of a 3368 px panorama, often the full height, so lots of sky): `MAX_W_FRAC` in `followcam.py` is the knob, not tuned.

## Session handoff (18 Dec 2026, evening): 11 Dec match analysed

- **GPU (Runpod, secure RTX 4090, pod deleted after):** `pitchmap.py detect --every 2` + ball model on h1/h2 (~1 h for both halves, ~$1). `onnxruntime-gpu==1.22.0` (CUDA 12) with torch imported first; community 4090 hosts had broken CUDA.
- **Calibration:** lens-free per-camera homography (`pitch_lens_f=0` stored in h1/h2.geometry.npz), points `testdata/2026-12-11_points.json`: 107.1 x 71.6 m, median 0.20 m. Far-side lines are a few px wide next to ad boards: automatic snapping picks the boards, so far side may be 1-2 m off.
- **Kits:** 13 groups from h1 (`testdata/2026-12-11_kits_h1.json`, `_h2.json`; centres stored). White = A, red = B, lime = referees, light blue = keeper A, dark = keeper B but shared with officials/bench, so labelled `keeper_b@right` (h1) / `@left` (h2) (new: a label limited to one end). Teams switch ends at half-time.
- **Fixes for full halves:** `nearest_gap` replaces a frames x sightings table (~9 GB, OOM); keepers use `MIN_KEEPER_CONF` 0.3; `balltrack.track_long` (1 min windows, overlap 150, chains before/after the best one).
- **Results (no answer key):** outfield seen 83-89% of frames, keepers only 21-35% (held in place otherwise); ball path on ~52% of scans; ~6 km per outfield slot; events heavily undercounted (85 passes + 89 interceptions in 50 min, 0 shots: no goals.json for this match); top speed 35.8 km/h is probably a slot jump. Slots are not fixed people over a half.
- **Ball re-scan (19 Dec):** `balldetect.scan` started at x=1300 (fixed for pano5), so the left third of the 11 Dec pitch was never scanned. Fixed (full width default); left band re-scanned on GPU (`--x-to 1600`) and merged: ball samples 52% -> 68%, ball now seen over the whole pitch; events 98 passes, 107 interceptions, 2 shots (still undercounted). Second GPU run ~$0.90, $6.47 credit left.
- **Page:** private artifact https://claude.ai/artifact/XA5tMLgbVdkWuoyFdzt7Rg (site copy with White/Red names, no demo score, no video: map only; `match.json` = both halves merged with `halves`). Video is not in the page: halves are 275/332 MB, artifact files max 32 MB.

## Session handoff (18 Dec 2026): 11 Dec match stitch, cameras drift in time

- **Cause of vanishing/doubled players at the join:** the two cameras are not frame-locked. The recorder wraps the raw H.264 at a constant 30 fps (`_finalise`, `-fflags +genpts -r fps`), so dropped frames shift the pairing: on the 11 Dec match the right camera (cam0) is -3 to +9 frames off the left over the match (checked by eye: same player seen 8 frames later in cam0 at 18:00). Not parallax, not the seam.
- **Fix used:** offset curve measured from counts of clearly moving pixels in the overlap (counts ignore position errors; faint compression flicker lines up by frame number and fooled the first two methods), smoothed into steps: `pitchcam/testdata/2026-12-11_sync.txt` (times in s120 seconds = recording + 120 s). `stitch.py --sync FILE` re-pairs frames; checked at 10:02 (player that vanished is whole).
- **Proper fix for new recordings:** `stitch.py --pts cam1_pts.txt cam0_pts.txt` pairs frames by real capture time (picamera2 pts files: seconds since that camera's first frame, 3 decimals, no header). Download them from the Pi with the videos (`/files/<folder>/camN_pts.txt?dl=1`). The 11 Dec pts files are still only on the Pi.
- Stitch settings for 11 Dec: `--offset 0 --lens 1181 --calib-at 780 --calib-seconds 60 --fast`, 120 s pieces, halves joined with ffmpeg concat (first half 0-1395 s, second 1605-3240 s, s120 time).

## Session handoff (11-12 Dec 2026): recorder page, case fitted, first stitch try

- **Recorder (all on branch `claude/ball-boxes-bench`):** 30 fps default; phone page redesigned (watch recordings inline with Cam 1/Cam 2 + Download `?dl=1`, HTTP Range in `server.py`); live view is MJPEG `/api/live/<i>.mjpg` at 10 fps idle / 2 fps while recording, off by default, auto-off after 2 min and at record start (can be switched back on). Cameras sleep after `CAM_IDLE_S` = 20 s idle (`wake()`/`sleep()` under a lock). Status now has `power.volts` (`vcgencmd pmic_read_adc EXT5V_V`), `power.max_ma` (`/proc/device-tree/chosen/power/max_current`) and `cam_errors`; the page shows the voltage and "CAM n · not working". Voltage/max_ma readers are untested on the Pi.
- **Pi facts:** Starlink IP 192.168.1.246 (page http://192.168.1.246:8080 or haukcam65.local:8080); HaukCam hotspot (10.42.0.1:8080, pass `Haukcam2026`) appears only when Starlink is not reachable (auto-fallback seen working once). Update: `cd ~/clip-analysis && git pull && sudo systemctl restart pitchcam`. `rpicam-hello --list-cameras` while the service holds the cameras can leave them stuck: restart the service after.
- **Power:** measured 4.82 V on the 5 V 1 A bank (brown-out edge ~4.8 V): grey live views, crashes, red LED all traced to it. Needs 5 V 3 A+ USB-C PD (27 W official PSU at home); owner to send a power-bank link for checking.
- **Case (printed v7 service files) as built:** Active Cooler fitted (case assumed ~4 mm above the Pi: check the lid clears the fan); camera ribbons too short (buy 300 mm Pi 5 22-to-15-pin); power bank too snug, no room for its charge plug, a vent piece blocks cables; owner runs the bank outside and put the Pi under the tray. Nut-trap slot was full of support (cleared). The plate's 1/4" screw only reaches ~1-2 mm into the nut (3.2 mm floor + 0.4 gap): owner glued the plate with Pattex "Não Mais Pregos" (rubber pad removed); a 10 mm 1/4"-20 screw is the proper fix. Both images show dark top corners: lens holes probably vignette. **Next case:** thinner floor at the mount, room for bank + plug, cable channels, longer-cable routing, check vent piece and lens-hole size, fan clearance.
- **First stitch try (scratch only):** 20 s indoor clip, Standard 1080p, 796 frames each, in sync. Cam 2 (`cam1`) is the LEFT view. `stitch.py` found too little overlap (only ~12° overlap by design, objects 1-3 m away = parallax). Not a fair test: redo outdoors, high up, far scene, High preset.
- **Match site:** phone-first declutter on all pages (intro paragraphs removed, one-line footer, chapter tabs and event filters scroll sideways, report stats one per row, page-width overflow fixed with `minmax(0,1fr)` columns).

## Session handoff (10 Dec 2026): first real Pi rig test

- Pi 5 + 2x Camera Module 3 Wide, no case yet. Pi OS 64-bit, host `haukcam65`, user `hauk`, SSH on, home Wi-Fi = Starlink (the Deco "Saltymesh" stopped working; cause not found). Recorder installed with a sparse clone (`--depth 1 --filter=blob:none --sparse`, `sparse-checkout set --no-cone` on the recorder files; the full clone is too slow) and `sudo ./setup.sh "<hotspot pass>"`; service runs, both cameras found.
- First recording (High preset, 23.6 s): cam0 590 / cam1 591 frames, 0 gaps > 60 ms, 34 MB each.
- Power: the owner's power bank is 5 V 1 A (5 W). Far below the Pi 5's 5 V 3 A minimum. It froze/shut down the Pi under load and probably corrupted one SD card; one recording later worked on a fresh charge (throttle flags not yet confirmed). Needs a USB-C PD supply with 5 V 3 A+ (official 27 W PSU at home) before any longer test.
- Next: `vcgencmd get_throttled` + temperature during a 10 min recording, then 2-5 min of real footage through `stitch.py`.

## Session handoff (9 Dec 2026)

- **Goals traced + shots on goal:** `pitchcam/goals.py pano5.mp4 pitchcam/testdata/pano5_points.json` finds both goal frames in the panorama (thin-bright-line mask around the posts predicted from the pitch calibration), fits a full 3D camera per lens to the ground homography and checks it on the crossbar (left 3.5 px, right 3.4 px; ground 0.0 px), writes `pano5.goals.json`. `place_shot()` puts a shot on the goal face: flight fitted as a parabola for timing, then the ball pixel seen at that moment intersected with the goal-line plane. Synthetic test (300 shots, 2 px noise, 10 Hz): across median 0.69 m / p90 1.92 m, height median 0.13 m / p90 0.45 m (across is weaker: the camera looks along the goal line). **Not checked on real shots: the test clip has none** (matches the owner's marks). `build_data.py` adds `goals` (traced corners, check px) and `placement` per shot; `events.ball_on_pitch` keeps the ball pixels for this.
- **Analysis page = match report** (`#analysis/<chapter>`): chapters Summary, Shape, Possession, Passing, Shots, Defending, Physical; chapter bar, prev/next, arrow keys, "Save as PDF" (print shows all chapters). Formations per team with/without the ball from average positions (`formation()`, 3 lines or 4 if that halves the error). Shots: shot map, goal face (as the shooter sees it) and the two traced goal stills.
- **Design v3 (owner: "too many boxes"):** panels have no box, numbers sit in hairline-divided rows, pitches fill exactly the pitch outline (the old padded slab showed as a second line). Filters: the pill stretches across old + new button then lets go, and can be dragged to another option (`pill()` / `dragSeg()` in the motion block). Events page has a filter bar (All, Passes, Into final third, Interceptions, Challenges, Shots). Passing: straight lines (no curves), "Zones" view (6x4 grid, one arrow per area, mplsoccer-style flow), research note on how pass networks are made (completed passes, pairs with < ~3 passes hidden). Player pass map zooms (wheel, drag, +/-, double-click resets). Profile stats: 4 headline numbers, then one line per stat (bar vs best team-mate, tick = team average, rank); zeros folded into one line. Distance everywhere = the jump-filtered speed-zone metres.
- **Club dashboard v3:** open stat strip (Form, Record, Goals, Season), Coming up as a plain row, all matches as a 2-column grid of big cards; match view stat row and Moments list without boxes.
- **Higgsfield** (owner's account, lite plan) is set up in the session container only (CLI + 9 skills in `~/.agents/skills`); gone when the container resets. Costs checked 9 Dec: Seedance 2.5 7 credits/s at 720p, 16/s at 1080p; Kling 3.0 Turbo 2/s at 1080p; music ~9 per 60 s.

## Session handoff (5 Dec 2026)

- **Labelling round on the 36 min video (5 Dec):** `pitchcam/video_prelabel.py` ran F2-P over the whole video at 1 fps (2,143 frames, 3584 px, ~1.5 s/frame incl. streaming decode; median 22 on pitch, 14-29). 136 tiles 640x640 picked (110 where two boxes overlap, 26 from frames with few players, >= 12 s apart) with model boxes as pre-labels. Owner corrects them on the private artifact https://claude.ai/artifact/EKvzvhq4P8UFzdTHVPcPfR (db collection `labels`, doc per tile id `tSSSSS_x0_y0` = second, tile origin in the 3584 px frame; boxes in tile px). Frames/tiles live in scratch only (video licence unknown, not published).
- **Vision benchmark (5 Dec):** `python3 pitchcam/vision_bench.py MODEL.onnx --name ... --key-video pano5.mp4 --new-video <segment of the 36 min video> --new-cam pitchcam/testdata/actionstitch_cam.json` (runs the model like the browser page; appends to `testdata/vision_bench.jsonl`). F2-P at 3584 px: answer key recall 92.2% (held-out 91.6%), 8 extra boxes in 31 frames; far/mid/near 91/88/97.5%; **crowded (another player within 40 px) 85.7% vs alone 95.0% = biggest weakness**; referee skipped by design. Unseen match (10 s, 0.2 s steps): 19 on pitch per frame (real count not keyed), 0.2 boxes off pitch, found again 0.2 s later 93-98%. Speed, 4-core CPU, Python onnxruntime: 1920 px 0.19 s, 3584 px 0.65 s, 5024 px 1.42 s per frame; the browser WebAssembly build took ~9 s at 3584 px (~14x slower). 36 min video calibration: `pitchcam/panocal.py` (cylindrical camera, 99x59 m, median 0.46 m, leave-one-out median 0.7 m; near goal lines up to ~1-2 m off under the camera).
- **Hauk Vision (5 Dec):** model naming: **Hauk Vision F2** (F = football, number = generation); F2-P = `player_v2.onnx`, ball model gets -B. `pitchcam/web/vision/index.html` (sidebar "Analyse a clip") runs F2-P in the browser with onnxruntime-web 1.20.1 (WebGPU, else WebAssembly): upload a clip, pick detail/step/range, boxes drawn over the video, JSON download. Step 1 of 3 (next: pitch taps + kit groups + slot tracking, then ball/events/stats). Measured in headless Chromium on CPU: ~9 s per 3584 px frame, 20 players median on the test segment; boxes checked exactly on the frame. Publish with `HAUK_MODEL=<player_v2.onnx> publish_pages.sh ...` (the model becomes public). New test footage: a 36 min 7500x2500 panorama of the same pitch, https://download.actionstitch.com/full-demo.mp4 (licence unknown: private testing only, never publish).
- **Clips in a pop-up, toolbar (5 Dec, last):** clicking a pass/highlight on any page other than Overview plays it in a pop-up (`#clipDlg`, `dlgClip`), "Open with 2D map" jumps to Overview. Video toolbar = "Draw: Boxes | Shape" and "View: Follow | Wide"; the Mark button is hidden (mark-mode code kept).
- **Shape hold, compare page, events map (5 Dec, last):** Shape overlay keeps a player in their line (last good spot, last line) for up to 30 s without a box; a box flagged as sitting on another player keeps the last good spot, and lines are never broken (crossing check removed). Crests are a plain shield (A) and circle (B) in kit colours, no text. Compare is its own page `#compare/<a>~<b>` (profile "Compare" button or "Compare two players" on Players, then pick from a card grid). Events page: pitch with every pass/interception/challenge, click one = it plays inline with Replay / Download clip / Open with 2D map. Intensity simplified (3 tiles, one bar row per speed zone, top 5 fastest). Pass network: no circle outlines, numbers only; typed player names were cleared once (`hauk.namesReset1`).
- **Shape overlay on the video (5 Dec):** "Shape" button next to Boxes draws one team in one colour: rings at the feet (GK ring only), each line of players joined across the pitch in its current order (no links between lines; crossing edges dropped), white dashed arrows = position 1 s later, names placed where they overlap nothing, only players on screen, chip with formation + back-line height/width. Line detection ("Auto"): at each moment, outfield players grouped by mean depth over +-4 s with an exact 1D k-means split (>= 2 per line); 3 lines, or 4 if that halves the whole-clip error; line per player = majority vote over +-1 s. On the test clip shapes hold for seconds and change with play (A: 5-3-2 early, 3-4-3 attacking). A coach-picked formation replaces the k-means split. Uses `boxes.json` + `follow.path.json` via `window.vidMap`; switches to the clean video. Testing video seeks needs a server with HTTP range support (`python3 -m http.server` has none).
- **Box accuracy (5 Dec):** `boxes.json` has every player on even frames but only a few hidden-player rows on odd frames; the old frame-to-frame blend made most boxes vanish on odd frames and slide. `vidMap.boxesLerp` now blends each player between their own nearest samples (no sliding across gaps > 6 frames). Boxes are thin full rectangles exactly on the detector box (1.1 px kit colour over a dark hairline), and during playback they follow the frame actually on screen (`requestVideoFrameCallback`), so they don't trail the picture.
- **One team filter + phone layout (5 Dec):** "Showing Both / A / B" (kit-colour dots) is the only team filter; the map follows it (its menu is now just "Layers"). On phones (< 700 px) the filter floats at the bottom in thumb reach, video/map controls are one scrollable row, video zoom buttons are hidden (pinch instead), the mark bar sits at the bottom of the video, tooltips close on scroll / after a tap. Phone landscape: nav not sticky, video max 78vh. Map direction icons are SVG (iOS turned the arrow characters into emoji). Live boxes are hidden in mark mode (it draws its own).
- **Boxes live + sharper video (5 Dec, late night):** the page no longer uses the burned-in `follow.mp4`/`footage.mp4`; it plays the clean videos and draws boxes itself (corner brackets in the measured kit colour, small dark name tag, referee not boxed, estimated boxes faint). Clean videos re-rendered from a rebuilt `pano5.mp4` with `web/match/render_clean.py pano5.mp4 follow.path.json outdir` (follow 1920x1080 crf 19, wide 3584x960 crf 21; the old ones were 720p at ~1.5 Mbps). The follow crop is ~1110 px of panorama, so it is upscaled: the real limit is the source cameras. Shape overlay restyled (thin lines with a shadow, flat rings, names in dark tags, no outlined text). Presentation copy shortened.
- **Colours, sync, fuller stats (5 Dec, night):** Colour rule (CSS comment in `index.html`): controls neutral glass, teams in measured kit colours (`--tA`/`--tB`, set from `TA()`/`TB()`), orange only for play/playhead/ball/higher value/selection/shape drawing/Record, red only for a lost ball. Map header is one row (direction + "Show" menu with teams and layers); Wide stacks panorama over map (no letterbox). Timeline has a possession band; the Possession flow card has its own video sharing time with the replay (click the chart = that moment). Intensity: head-to-head tiles (distance, m/min, high speed, high-speed runs, sprints = >= 1 s above the line, top speed), zone table, fastest players. Passing: pitch per team with arrows (forward orange, lost dashed red) + accuracy, length, final third, metres gained. Team shape is drawn in the map's direction (no 180 degree flip; second halves flipped onto the first-half direction). Players: "Compare two players" (all stats + heatmaps) and profile stats grouped (Physical, On the ball, Passing, Winning the ball, Position) from `pstats()`. **Owner's marks are off by default** (software's own detection; marks stay a learning/answer key, toggle `hauk.marks.v2.use3`). `web/match/kit_check.py boxes.json footage_clean.mp4` flags boxes whose shirt lightness doesn't match their team (7th field per row); the overlay draws no lines/names on flagged or estimated boxes. Known **tracker identity error**: A9 sits on a dark-shirted player around frames 172-220 (also short overlaps B3 ~462, A5 494-508); fix in the tracker (`pitchmap.py` swap fixing), not the page.
- **Overlay + analysis polish (5 Dec, late):** Shape overlay now draws in screen pixels (size constant when zoomed; `toScreen` applies object-fit + `vz`), boxes blended between stored frames (`vidMap.boxesLerp`), positions eased, players fade in/out, names keep their spot, lines have a glow and a light pulse (own rAF loop while on). 2D map: team filter All/A/B (follows "Show stats for") and a Lines layer (`window.teamLines`). Analysis: Intensity + Passing side by side (greys for walk/jog/run, orange for high speed/sprint); Team shape = two pitches, average positions with vs without the ball joined into lines (`window.splitDepth`), with width / length / back-line numbers.
- **Match page split into pages (later 5 Dec):** hash routes `#match` (scoreboard, match stats, video + map), `#analysis`, `#players`, `#player/<id>`, `#events`; browser Back and the Back buttons work; picking a clip anywhere jumps to the video with "Back to ..." (`goWatch()`). "Show stats for" (Both / Team A / Team B, kept in the browser) filters stats, charts, squad and events. Match stats = head-to-head rows (one accent colour for the higher value) or tiles for one team. Work rate replaced by Intensity (distance per speed zone 7.2/14.4/19.8/25.2 km/h, professional conventions with no consensus; > 36 km/h treated as tracking jumps; speeds over 1 s windows in `speeds()`), Team shape (width / length / deepest outfield player, with vs without the ball) and Passing (forward/sideways/back within 45 degrees, length, final third). Player pass map uses white (made) / grey (received) / dashed (lost) instead of colours.
- **Match page** (`pitchcam/web/match/index.html`) regrouped: sidebar groups "This match" (Overview, Watch, Team analysis, Players, Events) and "About Hauk" (Presentation, Phone app); numbered section heads 01-04; scoreboard with **made-up demo teams** (Northvale FC 2-1 Brookfield Athletic, `TN`/`TF` in the page, crests drawn in the measured kit colours) and a note saying names/score are invented. Ids in data stay A/B. Player comparison moved to Players. The play bar is no longer sticky (it covered the video).
- **Pass network**: Shape view follows mplsoccer/Soccermatics practice (nodes at the average spot where a player passed/received, one line per pair, width/opacity by count, pairs below a minimum hidden; minimum auto = smallest that keeps <= 14 lines, or picked 1/2/3/5; overlapping circles nudged apart; hover a player to isolate). All passes: few passes = player circles + curves; > 20 passes = faint comets + a player picker. Checked with 220 synthetic passes.
- **Presentation in the site**: `pitchcam/web/match/pitch.html` + images in `pres/` (same content as the investor artifact, regrouped around hardware vs software, plus "software only: bring your own camera" and sport packs as later ideas). `publish_pages.sh` now copies it; the site is public, so the budget and prices become public when published.

## Session handoff (3 Dec 2026)

- **Match dashboard** (`pitchcam/web/match/`, artifact https://claude.ai/artifact/EJQM7ouR1MJnSP25uUHr4C): follow cam / panorama video, 2D map, squad strip (round photos cropped by `build_data.py`, names editable, kept in the browser only), player profile (stats, heatmap, passes given/received, highlights that play just that moment). `follow.mp4`, `footage.mp4` and the box-free `follow_clean.mp4` / `footage_clean.mp4` are not in git (rebuild with `followcam.py`, on `pano5.boxes.mp4` or the clean `pano5.mp4`). Known wrong Team B spells on the map (11.0-12.0 s and 21.0-21.9 s): the possession step, not the map; B3/B2 dots are nearer the ball than the white player there, not tuned on one clip.
- **Websites / pages (4 Dec):**
  - Public dashboard: **https://diegotheboomer-bot.github.io/clip-analysis/** (GitHub Pages, branch `gh-pages`; `record/` = phone app preview with a simulated camera, `record/mock.js`).
  - Private artifacts (owner's account): dashboard copy https://claude.ai/artifact/EJQM7ouR1MJnSP25uUHr4C; possession marking page https://claude.ai/artifact/U5dXPdqysNCbe8boHj64MX (`pitchcam/web/annotate/`, marks in db `answers/possession`); event marking page https://claude.ai/artifact/PL8uZRchKxCGqrLE7WbSeg; Hauk Studio concept https://claude.ai/artifact/MqUnUihr1JQZYZ79y5k3kF (`pitchcam/web/studio/`, mock only: label clips, train, rules, Pro plan; owner's idea = "sport packs" so users make models for other sports like basketball, on a subscription; not before football works and the commercial chip is chosen); phone app prototype https://claude.ai/artifact/9tzsMQzq9ffx6GCKXQB6G9.
  - Dashboard features added 3-4 Dec: liquid-glass Analysis section (possession flow with playhead, pass network with Shape view = average positions + lines thicker by passes, and All passes view = arrows, red = lost; ball zones; player comparison; work rate), squad row + See all dialog, profile with ranked stat bars and side-by-side heatmap/pass map, click passes to watch. 2D map: ball is an orange plus; the player with the ball has an orange ring and is drawn on top. **Owner's possession marks are the default** (`web/match/marks.json`, toggle "Use my marks"): with marks on, possession, passes, touches and stats come from the marks, and the 2D ball = detector position kept within 1.5 m of the marked holder, straight line between marked players. Mark mode on the video (`boxes.json` from `build_boxes.py`, `follow.path.json`) lets you click a player box -> Received / Passed (browser storage key `hauk.marks.v2`).
- **GitHub Pages:** the dashboard is published from branch `gh-pages` (site files + the four videos only) with `pitchcam/web/publish_pages.sh <folder with the 4 videos>`; Pages must be switched on once in the repo settings (Source: Deploy from a branch, `gh-pages`, `/ (root)`). The site is public, including the player photos. The header has a Record button that opens the Pi's page (http://10.42.0.1:8080, phone on the HaukCam Wi-Fi).
- **Events:** passes played out of or into a duel now count (found A3 -> A1 at 0:19.0). Answer key: the owner marks events on the marking page (`pitchcam/web/mark/`, artifact https://claude.ai/artifact/PL8uZRchKxCGqrLE7WbSeg; marks are saved in its database, read them with the artifact data tool, collection `answers`, doc `events`), then `python3 pitchcam/score_events.py pano5.events.json event_marks.json`.
- **Skeletons (pose) test, 3 Dec:** official RTMPose-m Halpe26 (Apache-2.0, feet points) via `pitchcam/posecheck.py` on 4 frames, 107 players. Mean keypoint score by box height: <40 px 0.21 (no usable skeleton; about 1/3 of players, far side), 40-60 px 0.46, 60-90 px 0.54, >90 px 0.63. From ~45 px tall the legs and feet land on the player in the sheet. So: usable for touches / foot positions on the near and middle pitch only; far side needs the sharper Pi footage. Wired in (3 Dec): `pitchcam/pose.py` poses players within 200 px of the ball (4 passes each: 2 crop sizes x mirrored, best score per point; feet still missing are put at the box bottom and marked estimated, never used as touch evidence; feet found on the test players 147/214 -> 169/214; ~2.5 min for the clip) -> `pano.pose.jsonl`. `events.py` uses a seen foot on the ball (2+ samples, so a ball rolling past doesn't count) as the holder, and both teams' feet within 1.5 s as a duel. Score vs owner marks: passes 7/10, 0 wrong (unchanged); duels 2/2 (was 1/2). Challenges are now 3 kinds (owner, 3 Dec): shielding (holder keeps it while an opponent is within 1.5 m for 0.5 s+), tackle (an opponent gets a foot in on the holder; won if the ball changes team), loose-ball duel (nobody had it). Owner marked them (3 Dec, key updated): 2 shielding (18.1, 22.6 s), 3 loose-ball duels (12.4, 27.0, 27.7 s), 0 tackles. Score after adding "had it = controlled 0.5 s+" and shield distance 2 m: every marked challenge is found as some challenge; right kind: shielding 1/2, loose 2/3; 3 tackles detected that the owner did not mark (12.1, 20.8, 21.9 s). The 22.6 s miss: an opponent foot seen at 21.9 s makes the spell a tackle won by B; the owner sees A1 shielding. Not tuned further on one clip.
- **Control-based possession (owner, 3 Dec: possession = feet on the ball or dribbling, not just being near it):** `events.control()` behind `CONTROL` in `events.py` (seen foot; dribbling = ball within 1.5 m and moving with the player, velocities over ~0.4 s because the ball jitters ~0.4 m per sample; a touch = ball velocity jump next to the nearest player; both teams on it -> the clearly nearer one). Vs owner marks: challenges improve (shielding 2/2, loose 3/3, unmarked tackles 3 -> 0, possession A 70% / B 23%) but passes drop 7/10 -> 5/10 and wrong 'lost' 2 -> 5, so it is **off by default**. Seen causes: one-touch passes are 1 ball sample; a marker moving alongside also 'moves with the ball'. Next: steadier ball positions (round-2 model, tracker) before switching it on. Later (owner): possession when a player is the only one going to a loose ball.
- **Ball false alarms checked (v2b, 3 Dec):** only 34 confident candidates away from the track in the whole clip; 30 are one fixed object behind the far fence (removed by `remove_static`), the rest are a sock, a bird and a spot in the goal. Wrong boxes are no longer the main problem: the misses (ball between feet) need more labelled footage.

## Session handoff (2 Dec 2026): things that live outside the repo or are still in flight

- **Kaggle round 2 ball training**: done (v2b, scored 2 Dec, see Scoring). For future models: owner uploads `best.onnx` to Drive and sends the link. Download with `curl -L "https://drive.usercontent.google.com/download?id=<ID>&export=download&confirm=t"` (worked in the sandbox). Score on frames >= 451 (baseline in Scoring).
- **Published artifacts** (private, owner's account): Hauk Cam app prototype https://claude.ai/artifact/9tzsMQzq9ffx6GCKXQB6G9 (simulated camera, source = `pitchcam/static/index.html` plus a fake-API script) and the Ball Label Helper https://claude.ai/artifact/8KcuaGkjM8JuKc2jNoa6fG (source not in the repo; Codex round 2 task 5 moves a version into `pitchcam/web/label/`).
- **Codex work:** branches `codex/overnight` (done, tests 11/12 pass here, 12th needs Python Playwright; not merged into main), then `codex/overnight-2` and `-3` prompts were handed to the owner (uploader, match details, API pairing token, Pi setup + status LED, labelling tools, Clip Analysis passcode/rate limit/spend cap, CI; then match report, eval/ID-switch metric, player training loop, auto pitch calibration (experimental), performance, field guide, ball physics flags). Review those branches before merging; Codex also built its own case `camera_case_v5` that overlaps the owner's R4 design (owner chooses).
- **Owner to-dos (4 Dec):** measure the Pi 5 height with the heatsink and the acrylic disc, then print v4 (A1 mini, PETG). Record real matches as soon as the rig runs.
- **Business notes already discussed** (see Decisions): commercial unit cost/certification, funding stages, differentiation vs Veo, dev kit idea, AI accelerator boards not needed now.

## How the owner wants you to work

- Don't cut corners, research properly, never make things up. If something is unverified, say so.
- Don't over-engineer or over-explain. Short, plain answers.
- **Top priority: player and ball detection/tracking quality.** UI and 2D views come second.
- Measure before and after every tracking change (see "Scoring") and look at the actual video frames, not just numbers.
- Physics rules the owner cares about: players never vanish or teleport (11 v 11 + 1 referee, fixed slots); a hidden
  player is behind whoever is in front of them; the ball only changes direction when kicked, touched or bouncing.
- Kit colours differ per match, so nothing about kit colours may be hard-coded.
- **Every recommendation must be the best path to the final commercial product** (hardware, software, services). Give the
  full cost up front: every part needed to make it actually work (cooling, storage, cables, power, mounts, tools,
  subscriptions), not just the headline item. If a cheaper prototype choice differs from the final product, say so and
  what switching later costs. Never reveal a required extra cost afterwards.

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
| `pitchcam/events.py`, `pitchcam/web/match/` | Possession / passes / interceptions / duels / shots from ball + player tracks (test version, no answer key yet). `web/match/build_data.py` writes `match.json` for the replay dashboard `index.html` (2D pitch, player slots, pass arrows, per-player stats). |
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
python3 pitchcam/pitchmap.py track pano5.mp4 pitchcam/testdata/pano5_points.json pitchcam/testdata/pano5_kits_v2.json   # positions only, ~10 s
python3 pitchcam/pitchmap.py score pano5.mp4 pitchcam/testdata/pano5_points.json pitchcam/testdata/pano5_answer_key.json
python3 pitchcam/events.py pano5.mp4 pitchcam/testdata/pano5_points.json dets.json   # possession/passes/shots (test version, unverified)
python3 pitchcam/followcam.py pano5.boxes.mp4 --ball-dets dets.json --tracks pano5.tracks.jsonl -o follow.mp4   # Veo-style digital pan/zoom following the ball
python3 pitchcam/bench.py LABEL --video pano5.mp4 --ball-dets dets.json   # players + ball, logged to testdata/bench_history.jsonl

# Case: export printable parts (OpenSCAD 2021+, headless needs xvfb-run)
xvfb-run -a openscad -D 'part="body"' -o hardware/camera_case_v4_body.stl hardware/camera_case_v4.scad
```

## Scoring

- `score` matches our positions to the answer key within 2 m on the pitch: found %, extra dots, right role %, median error.
- The first 15 s of the test clip were used in training. Judge generalisation on frames ≥ 450 only
  (filter `pano5_answer_key.json` to `frame >= 450`; that subset is 15 frames / 345 people).
- Current results on the rebuilt panorama (player_v2 + referee filler + slots + occlusion + kit split + swap fixing,
  kits from `pano5_kits_v2.json`), 3 Dec 2026: held-out found 95.7% (330/345), 15 extra, right role 99.1%,
  median 0.32 m. Whole clip: 92.7%, 56 extra, 99.4%, 0.36 m. (The older 97% was measured on the first panorama.)
  Most remaining misses are two players overlapping in one detector box, plus 3 true detector misses on the far side.
- Known issue with the key itself: several far-side clicks are on players' waists, not feet, which counts some
  correct dots as "extra". Don't tune tracking to those.
- **Events** (`pano5_event_marks.json`, owner's marks 3 Dec: 10 passes, 2 duels, no shots; owner: Team A had the ball almost the whole clip, duels are just disputed balls): `python3 pitchcam/score_events.py pano5.events.json pitchcam/testdata/pano5_event_marks.json`, match within 0.7 s and same team. Before 3 Dec fixes: 5/10 passes, 2 wrong. After (fly-by rule: a player the ball runs straight past did not touch it; pass length from passer to receiver): **7/10, 0 wrong**; possession = team of the last real touch: A 68%, B 27% (B only 10.9-16.3 s and 20.9-22.0 s), duel 5%; 2 "lost" not marked by the owner (15.2 s B->A is plausible since B had passes before). Misses: 9.2 s (ball goes back to the same player), 10.5 s / 13.7 s (around a B spell the owner marks as A).
- **Possession marks** (`pano5_possession_marks.json`, owner 3 Dec: 17 Received/Passed marks by player, from the marking page `pitchcam/web/annotate/`, artifact https://claude.ai/artifact/U5dXPdqysNCbe8boHj64MX, db doc `answers/possession`): `python3 pitchcam/score_possession.py pano5.mp4 pitchcam/testdata/pano5_points.json dets.json pitchcam/testdata/pano5_possession_marks.json [--sweep]`. Before: 5/9 passes (same passer and receiver), 4 extra; after the fly-past speed rule (`FLY_V`, ball never below 8 m/s = it flew past): **6/9, 2 extra**, team agreement 89.7%. Threshold sweeps (POSS_R, HOLD_MARGIN, ...) gave no clear win. Remaining misses: 4.0 s passer A8 vs marked A10; 7.5 s A6->A1 then A1 one-touch to A3 (ball projects ~1 m nearer B2 than A1; long pass likely in the air). The dashboard uses these marks by default (`web/match/marks.json`). On the older event key this costs the 14.8 s B pass, which the newer marks say was B3 clearing to A6.
- **Ball** (`pano5_ball_key.json`: 36 frames with the ball, 5 not visible; run `python3 pitchcam/balltrack.py dets.json pitchcam/testdata/pano5_ball_key.json`, dets from the ONNX model on 640 px tiles upscaled to 1280):
  v1 model, whole key: tracker 26/36 found, 1 wrong, 1 false ball on a not-visible frame (best per-frame rule 19/36).
  Held-out frames >= 451 (18 with the ball, 2 not visible): v1 tracker 9/18 (1 wrong); v2b tracker 14/18 (1 wrong);
  **v2b + "turns only at a player's feet" rule (balltrack.py, needs pano.tracks.jsonl): 16/18, 0 wrong.** The one
  "false ball" (frame 703) is the ball hidden behind a player's legs: the key says not visible, the estimate is right.
  The 2 misses (787, 808) are the ball between players' feet, barely detected: needs training examples of that.
  The detector is sensitive to where the tile grid falls (19-27/36 depending on the offset): another sign it needs more training on this camera.
- Ball labels for retraining: `pitchcam/testdata/pano5_ball_labels_first14s.json` (frames 1-430; read its `note`: some labels are only ~10 px accurate and must not be used as positions).

## Open work (in priority order)

1. **Ball**: (a) done: round-2 model v2b scored; (b) player-proximity rule in `balltrack.py` (direction changes only near a player or bounce; needs player positions, which means re-running the player pipeline on the rebuilt panorama); (c) ground vs air handling and projecting to pitch metres only at ground contact; (d) draw the ball in the boxes video; (e) a continuous every-frame ball key for a proper tracker test; (f) look at what the wrong boxes are (fixed spots, socks, heads) and add them as hard negatives. `remove_static` in `balltrack.py` is tuned for a 30 s clip: on a full match apply it per ~1 minute window.
2. **Identity**: a review page for `pano.review.json` (show each unclear meeting as two short clips, Swap/Keep);
   an ID-swap metric needs a short persistent-ID answer key from the owner.
3. **Real Pi rig** (when built): test dropped frames at High quality; make `stitch.py` align frames by the per-frame
   pts files (currently only the first-frame timestamp is used, so a dropped frame desyncs the cameras); write
   fragmented MP4 directly or reserve disk for muxing; lock AWB/exposure on both cameras; calibrate the Pi lens once
   with a ChArUco board (it is not an equidistant fisheye); check the lens hole doesn't vignette the corners.
4. Data: ~1,000–1,500 corrected frames from 10+ matches of our own footage (pre-label with our model, correct in
   CVAT), plus ~10–20 min of ball footage labelled by clicking direction changes and interpolating.

## Decisions and context from the owner conversations

- Brand: HAUK / Hauk Cam; logo in `pitchcam/brand/` (hawk-head A, orange eye). Colours for the printed case: white ASA lid, light grey ASA body (black is too hot in sun, battery is inside), black lens surrounds (no glare), orange inlay logo, no paint or stickers.
- Budget: the owner has about 500 EUR for prototypes. Funding path: prototype -> one commercial-grade unit -> raise. Do not propose spending that needs more than that without saying so.
- Commercial version cost, certification and chip options were researched in conversation only; nothing is committed. Chips to compare on dev boards later: Rockchip RK3588S, NXP i.MX 8M Plus (need hardware video encoder, two camera inputs, built-in AI engine). AI add-on boards (Hailo) are not needed now.
- Licensing reminder: replace Ultralytics (AGPL) before selling; datasets are CC BY / MIT.
- Final-product feature plan (owner, 6 Dec; own board + better chip, not the Pi): swappable battery packs and a clip-on solar panel (panel size unchecked), replaceable lens cover, removable storage, offline halftime replay on the chip, synced second camera later. Software: plain MP4 export always (no lock-in), dead-time auto-cut, drill tagging in the phone app, follow-one-player view, event icons on the timeline, parent highlights only with consent (later). Listed as plans in `web/match/pitch.html` (Hardware section).
- Veo reference (owner screenshot, 7 Dec; Veo "Player Moments" on a 77 min youth match): pick a shirt number from a jersey row -> all that player's moments (GK: 31 moments, 5:44 total), step 1/31 with arrows; settings sliders Distance to ball (near-far), Time on ball (short-long), Add time before/after (0-10 s); moments as dots above the timeline; small 2D mini-map top right; scoreboard overlay; Speedrun toggle (skips dead time); Share link, Download, Assign in Lineup; drawing tool. Our match page already has per-player highlights: copy the useful bits (coach-tunable moment rules, total time, step through, share one player's reel, mini-map), and beat it on stats you can trust. How Veo decides a moment is not known (looks like distance + time near the ball).

## Style

- Python: plain functions, constants at the top of `pitchmap.py` with a comment saying what they mean and why the
  value. Comments explain *why*, in plain English.
- Phone page (`pitchcam/static/index.html`): single self-contained file, black and white "liquid glass", red only
  for recording, no external assets. Test it in a phone-sized browser against `server.py --simulate`.
