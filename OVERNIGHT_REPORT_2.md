# Second overnight report

Work is on codex/overnight-2, based on codex/overnight. Existing enclosure geometry was used to render four views outside the repository. No hardware files were edited.

## Delivered and checked

- Multipart uploader with persistent upload IDs and part receipts, per-part MD5, final read-back SHA-256, bandwidth pacing, home connection allowlist and local file retention. Tests cover interruption, home-network refusal and a separate moto HTTP server with a subprocess killed after its first checkpoint. Upload state appears quietly in the recorder page.
- Match names, kit names, adjustable 11v11/9v9/7v7 pitch presets and half are saved in session.json. Processing reads the dimensions. Team names and kit names remain descriptive metadata. Mapping colour groups to player roles and landmark calibration still require human input.
- Persistent first-boot pairing token, mode 0600, shown locally and required on POST requests. The browser remembers pairing and clears a rejected token. Simulator HTTP tests cover rejection and authenticated operation. There is no delete endpoint.
- Repeatable hotspot configuration, a status API watchdog timer, bounded system journal configuration, a setup checklist, GPIO17 ready/recording/problem states, and a pi-gen stage that copies and enables the recorder. Setup passed ShellCheck 0.10.0 and shell syntax checks. LED behavior was tested using a mock object.
- Local ball correction page with crop navigation, click correction, wheel zoom, drag pan and JSON export, plus uncertain-frame queue selection. Browser export and synthetic candidate selection passed. The training importer already accepts the page's frames/ball schema. Tile bounds were adjusted for small videos.
- Optional shared app passcode, per-IP minute limit and atomic daily reservation budget using a Redis REST service. A Node test exercised disabled controls, pairing, missing storage and rate/budget denials through mocked store responses.
- Push workflow for Python 3.11 tests, ShellCheck, TypeScript checking and the guard tests.

## Verification limits and remaining work

The Python suite uses synthetic video and generated ONNX graphs. The original dropped-frame integration continues to report 101/71 recorded frames and zero timestamp error in its 46 post-gap pairs. The final Python run passed 18 tests in 14.076 seconds on Python 3.11.18. Python 3.11 also compiled pitchmap.py.

Three attempts to install the full Next.js dependency tree exhausted the workspace disk, including an attempt omitting optional packages and cleanup of task caches. Therefore npx tsc --noEmit could not be completed. The guard Node test passed using Node's type stripping. CI execution on GitHub remains unverified.

Real Pi camera capture, GPIO electrical behavior, thermal load, repeated setup on Raspberry Pi OS, watchdog recovery from a real hang, home/hotspot transitions and image boot remain unverified. The pi-gen recipe installs the recorder and dependencies. First-boot setup is still required for the chosen hotspot credentials and auxiliary services. No image build was attempted.

The uploader is invoked as a command and may be scheduled by the operator. Production S3 provider compatibility and encrypted multipart ETags need integration testing. A Wi-Fi check occurs between parts, so a connection change during an in-flight part is detected at the next boundary. Final verification downloads every uploaded file. Bucket lifecycle cleanup should expire abandoned multipart uploads.

The daily dollar cap reserves a configured upper bound per request. It requires a defensible reservation amount for the selected models and request sizes. It does not reconcile vendor billing. Live Redis execution and trusted proxy IP handling require deployment testing.

Labelling crop gestures were implemented, but only the export path received a browser test. No accuracy improvement was measured, and the trained ball model was not run. The make_ball_tiles full training export on a real review file remains unverified.

## Recommended next work

Run CI with sufficient disk before deploying the app changes. Configure a test Redis store and validate the Lua budget under concurrent requests. Run the recorder and uploader on the Pi across a home Wi-Fi disconnect and reboot. Test the first-boot image and GPIO17 LED on the actual wiring. Review the rendered latch close-up before choosing the enclosure.

Usage is documented in docs/UPLOAD.md, docs/APP_LIMITS.md and docs/API.md.
