# Third overnight report

Branch codex/overnight-3 is based on codex/overnight-2. All verification uses generated data. No model weights, datasets, hardware files, tuned slot logic or balltrack.py were changed.

## Delivered

- hauk report reads calibrated positions and session pitch dimensions, produces report.json and an offline HTML report with estimate markers, and separates halves. It reports interval distance, top sampled speed, sprint episodes, high-intensity distance/time and team shape. Keeper positions infer defended ends per half. Optional calibrated ground-ball samples provide proximity counts.
- hauk eval adapts existing player pixel keys through calibration, scores ball candidates with the existing tracker, supports a documented persistent ID key and converter, filters held-out scored frames and saves unique JSON runs with key hashes. Tests cover known matches, extras and an ID change. The existing pixel projection adapter still needs validation with real geometry.
- Player-tile and correction scripts use reviewed XYXY boxes from any clip, 1280 tiles with 1024 stride, grey copies and hue variants. Tests verify label coordinates and deterministic augmented output. Identity decisions are provenance. The existing ball label tool supplies ball clicks, so player rectangle correction still requires a box annotation tool or explicit JSON.
- Experimental calibration proposes a fully visible boundary, reusing white-line extraction and pitch landmark geometry. Camera-aware refinement can invoke pitchmap.calibrate. All proposals require confirmation. Generated mean corner errors were 0.318, 0.585 and 0.340 metres. Missing boundaries return a manual fallback. The camera-aware refinement itself remains unverified.
- A ten-minute generated video benchmark and an arithmetic ONNX batching/parallel experiment are included. See docs/PERFORMANCE.md for results and limits. Production stage ordering and inference behavior were kept intact.
- A short field guide and one-page printable HTML/PDF checklist cover setup, recording, rain and uploads. Chromium PDF output was confirmed as one A4 page.
- Optional ball_physics flags turns without nearby detected players, excessive calibrated speed and probable bounces when height observations exist. Synthetic checks verify flags and that inputs are unchanged.

## Measurements and tests

The initial full Python 3.11 run passed 28 tests in 16.847 seconds. An additional deterministic augmentation test passed separately. The final Python 3.11 regression run passed 29 tests in 17.284 seconds, and pitchmap.py compiled successfully. The known report motion fixture gives 14 metres, 7 m/s top sampled speed and one sprint. Shape tests verify a 20-metre width, 30-metre depth and reversal of defended ends between halves. Evaluation tests verify one ID switch and isolate held-out observations.

The ten-minute processing attempt completed 15,000 panorama frames and 7,500 fixture detection records in 351.162 seconds before requesting points.json. OS child RSS high-water mark was 128.66 MiB. Full per-stage performance is incomplete because kits, render and heatmap require usable calibration and labels. The arithmetic batching experiment produced exactly equal arrays for batch sizes one and eight, and for sequential/parallel independent jobs. No production speed-up was introduced.

## What real footage must confirm

Distance and speed depend on calibration, smooth positions, correct scale and persistent player identities. Synthetic interval motion cannot establish fitness measurement accuracy. Missing spans are omitted and estimates are explicitly marked. Pitch shape is an extremum-based description and can be distorted by false detections. Keeper inference can fail during advanced keeper positioning.

Balltrack outputs panorama pixels. Ground-plane projection and airborne handling are still required before metre-based proximity or physics checks. The module refuses a raw pixel coordinate system. Bounce flags require measured z_m. A 2D trajectory alone cannot verify a bounce or a touch.

The pitch prototype assumes the complete boundary and an upright view. Worn paint, shadows, advertising, turf seams, 3G markings, cropped corners and stitch distortion can break it. Confidence is capped at 0.6 and manual confirmation is always required.

The training exporter was checked on synthetic frames. A real annotation batch must verify box completeness, provenance, match-independent splits and actual model improvement after retraining. The scripts do not themselves train or download anything.

The benchmark uses small synthetic frames and parameter-free graphs. It cannot estimate a real detector's GPU throughput or full-match accuracy. Kit grouping, calibrated rendering and full end-to-end timings require suitable pitch landmarks, real kit labels and the owner's models.

## Next steps

Run a calibrated real match through report and compare hand-measured movement and identity continuity. Build a small persistent-ID key around meetings and occlusions. Review a new match's corrected boxes, retrain once, then compare held-out evaluation runs with identical tracking settings. Benchmark the actual ONNX exports on the intended GPU before choosing batch size or pricing a 90-minute job.
