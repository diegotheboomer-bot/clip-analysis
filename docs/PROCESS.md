# Process a Hauk Cam match

Use Python 3.11 or newer, ffmpeg and ffprobe. From the repository root install the command in an active virtual environment.

```sh
python -m pip install .
hauk process /path/to/match
```

A recorder match folder contains cam0.mp4, cam1.mp4, cam0_pts.txt, cam1_pts.txt and session.json. Keep them together. The stitcher picks the nearest recorded exposure on each camera for each output time. A long gap can show a held frame on the missing side. The two sides align again as soon as matching exposures exist. Older videos can use a first-frame offset, audio sync, or an explicit offset.

Copy pitchcam/process.json to MATCH/hauk.json to customise a match. A partial JSON object overrides just those defaults. Paths are relative to the match or absolute. For external videos set left and right to their filenames. The stitch list accepts the stitch.py flags, for example ["--width","1920","--seconds","10"]. The optional --config PATH selects a different options file.

```json
{
  "player": "/models/player_v2.onnx",
  "ball": "/models/ball.onnx",
  "every": 2,
  "groups": 7,
  "stitch": ["--width", "1920"]
}
```

| Stage | What to provide or expect |
|---|---|
| Stitch | Produces pano.mp4, pano.geometry.npz and pano.background.jpg. Camera views need textured overlap. |
| Detect | Mount your own player ONNX file. The optional ball model takes 640 px panorama tiles enlarged to 1280. Produces player tracks and optional pano.ball.json candidate boxes compatible with balltrack.py. |
| Kits | Supply match-specific points.json. Use pano.background.jpg to mark landmarks on both camera views. The example crops in pano.kits/group*.jpg let you identify the colour groups. |
| Render | Supply kits.json with groups mapped to roles. Produces boxes and map MP4s, positions CSV, pitch dimensions and identity review JSON. |
| Heatmap | Writes heatmap.json using the measured pitch dimensions and panorama FPS. Optional pitch_length and pitch_width overrides use metres. |
| Plugins | Discovers MATCH/plugins/*/plugin.json. Each analysis produces its own JSONL file. |

For the points and kit file formats see the calibration and kit instructions in [the recorder guide](../pitchcam/README.md). Pause after generating the background or group images to supply missing match-specific inputs, then repeat the same command. Check process.log for progress. Completed steps have receipts in .hauk-progress.json. A changed input, option or missing output triggers a rerun of the affected stage and downstream stages. Only one invocation may process a match folder at a time.

## On a rented NVIDIA GPU

Use a host with Docker, an NVIDIA driver and NVIDIA Container Toolkit. From the repository root run

```sh
docker build -t hauk-cam .
docker run --rm --gpus all \
  -v "$PWD/models:/models:ro" \
  -v "$PWD/match:/match" \
  hauk-cam process /match
```

The mount must contain the local model files named in hauk.json. The image includes CUDA, cuDNN, ffmpeg and the pinned processing dependencies. Check the detector provider line in process.log for CUDAExecutionProvider. CPU fallback is possible. The separate legacy pitchmap.py detect command still requires its original dependencies. Review training and weight licences independently before commercial distribution.

## Identity review

Open pitchcam/web/review/index.html in a browser or serve its folder with `python -m http.server --directory pitchcam/web/review`. Choose pano.review.json and pano.boxes.mp4 and enter the actual video FPS. Review the three-second windows around each unclear frame. Swap and Keep are editable until export. Exported JSON contains the reviewed decisions and slot names. Applying decisions to a new render is a separate operation.
