# Hauk Cam overnight report

Branch `codex/overnight`, based on main revision `37f9476`. Work covered recording, processing, inference, identity review, the developer kit and a printable enclosure prototype.

## Results

| Area | Verification and outcome |
|---|---|
| Camera sync | At 25 fps the simulator recorded 101 left frames and 71 right frames. It omitted right-camera exposures 25–54 inclusive. ffprobe decoded exactly as many frames as each sidecar listed. Stitch's actual frame-selection streams produced 46 pairs after the gap. Maximum timestamp difference across those pairs was **0.00 ms** against a 40 ms frame period. The image comparison also passed. During the gap the missing camera can hold a neighbouring exposure. |
| Recording | Both MP4 files contained fragments. The recorder accounts for a five-second combined bitrate margin above its configured free-space floor. Tests checked the storage threshold and waited on a deliberately stalled finaliser while rejecting a new recording. In another test both simulator writers were killed after completed fragments existed. Reboot recovery preserved the file bytes, marked the session incomplete, and ffmpeg decoded the first frames. Actual Pi power loss, storage writeback and sustained High recording remain unverified. |
| CLI | Installed hauk and ran the real process command. On the recorder's test-pattern footage it paired all 101 frames and stopped at optical overlap calibration. On a second generated stereo scene with a known camera rotation it produced a 32-frame panorama and 16 sampled player records with a generated ONNX graph. A second invocation skipped stitch and detect and requested points.json. A separate retry test changed an input, failed a stage and resumed successfully. No real-match kit grouping, boxes render or heatmap quality evaluation was run. The empty-positions heatmap case produced valid JSON. |
| ONNX | CPU ONNX Runtime executed generated player and ball graphs. Tests checked letterbox scale and asymmetric padding, NMS suppression and retention, low-confidence ID association, output frame numbering, ID continuity, and ball coordinates after native 640 px tiles were enlarged to 1280. This checks compatibility and geometry. Detection accuracy, ID switches and throughput need the owner's exports and match footage. The legacy detector is available. The tuned slot and ball tracking algorithms were left intact. |
| GPU image | Docker build checks passed with zero warnings. A full CUDA build was attempted and cancelled when available workspace disk space reached zero during base-image extraction. CUDA execution and container throughput remain unverified. |
| Identity review | Playwright in Chromium at 390 × 844 opened the sample, filtered out an automatic swap, recorded both decisions, revisited one and downloaded the expected JSON. The page supports local before/after video windows. Match-video playback on a physical phone remains unverified. Decisions are exported for downstream use. |
| Recorder API and plugins | An HTTP integration test exercised status, quality, start, preview, stop, shutdown, listings and MP4 download in simulation. The bundled arithmetic ONNX plugin sampled a red video at frames 0 and 25 and returned mean RGB within 0.02 of [1,0,0]. |
| Enclosure | Exported body, crest lid and tray with OpenSCAD, rendered the white assembly in Blender and loaded the metre-scale GLB as three geometries. Mesh checks found one closed solid per part and zero positive-volume intersections between the assembled parts. Uniform-density printed geometry centroid was x −0.35, y −35.55, z 33.41 mm, horizontally 5.46 mm from the tripod axis. Component fit, loaded balance, latch retention, cooling, spray resistance and physical print quality require a prototype. |

The full Python suite passed **12 tests** under Python 3.11.18. Python 3.11 also compiled pitchmap.py. The Docker and mechanical checks were separate. All video and ONNX inputs used for verification were synthetic. No external weights or datasets were downloaded.

## Reproduce the checks

Install the CLI and its pinned runtime dependencies. For the test suite also install Pillow, onnx, Playwright and Chromium. Install ffmpeg and ffprobe on PATH. The CPU test environment used onnxruntime 1.22.0 in place of its GPU distribution. The CAD checks additionally used trimesh, manifold3d and networkx.

```sh
PYTHONPATH=pitchcam:. python -m unittest discover -s pitchcam/tests
python3.11 -m py_compile pitchcam/pitchmap.py
docker build --check .
python hardware/check_v5.py
```

[Processing instructions](docs/PROCESS.md) · [Recorder API](docs/API.md) · [Plugin contract](docs/PLUGINS.md) · [Enclosure render and print notes](hardware/PRINT_SPEC_v5.md)

## Next tests, in order

1. Record ten minutes on the Pi at High, including a deliberate stop and restart. Compare decoded counts to PTS counts and measure pair error and the duration of held frames. Repeat under low storage on a disposable recording volume.
2. Mount the owner's player and ball exports on a GPU host with enough image storage. Run the same calibrated match through both inference paths. Compare player coverage, ID switches, ball errors on held-out frames, seconds per processed minute and peak GPU memory. Review training and model licences separately before shipping.
3. Print a latch-and-keeper section before ordering a full white enclosure. Measure release force, gasket compression and wear. Assemble the actual bank, boards and lenses before measuring the balance point and approving the mount.
