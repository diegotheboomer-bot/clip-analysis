# Custom ONNX analysis

Copy `pitchcam/plugins/mean_rgb/` into `MATCH/plugins/mean_rgb/`. The example includes a tiny arithmetic graph that reports mean RGB on a 0–1 scale. It can be regenerated with the adjacent Python script and the onnx package. Each child folder containing plugin.json runs alphabetically after heatmap generation. Set the plugins directory in hauk.json to use a shared collection.

Each manifest declares a local model filename, input size [width,height], and sampling interval in original frames. The runner resizes the full panorama directly to this size and supplies one float32 RGB NCHW tensor in [0,1]. Outputs must be finite numeric tensors suitable for JSON. Their ONNX names are preserved. Models requiring different preprocessing need a compatible export. The frame number is zero-based. Results are written to MATCH/plugin-NAME.jsonl, separately from standard player and ball data.

Run just the example on any local video

```sh
python pitchcam/plugin_runner.py clip.mp4 pitchcam/plugins/mean_rgb/plugin.json mean.jsonl
```
