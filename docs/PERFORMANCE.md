# Synthetic performance measurements

A two-CPU-quota cloud workspace processed a generated 600-second, 25-fps, 320 × 180 pair of videos. Both cameras used the same test pattern. The panorama was 510 × 380. The detector was a parameter-free constant ONNX graph with a fixed 64 × 64 input and detections sampled every second frame. These results measure small-frame pipeline overhead. Real model throughput remains unmeasured.

| Stage | Wall seconds | Seconds per footage minute | Memory observation |
|---|---|---|---|
| Stitch | approximately 343 | approximately 34.3 | approximately 95 MiB stitch-process RSS sampled late in the run |
| Panorama fixture detection | approximately 9 | approximately 0.9 | approximately 128 MiB sampled process RSS |
| hauk process through missing calibration input | 351.162 | 35.116 | 128.66 MiB maximum child RSS reported by the OS |
| Direct fixture detection on one raw camera | 3.170 | 0.317 | overall child high-water mark remained 128.66 MiB |
| Kit grouping | unavailable | unavailable | Requires pitch landmarks on a real usable pitch |
| Render | unavailable | unavailable | Requires calibrated geometry and kit role labels |
| Heatmap from rendered output | unavailable | unavailable | The render was blocked |

The real command completed stitching and wrote 7,500 sampled detection records. It stopped with a request for points.json. Stage times were observed from process lifetimes with roughly one-second uncertainty. The command's aggregate time is measured by a monotonic clock. RSS is a process high-water mark, not a simultaneous sum of the recorder, encoder and all descendants. The workspace also ran small synthetic tests during this run, so repeat the benchmark on an idle intended host for a pricing measurement.

Reproduce with python -m pitchcam.profile_synthetic /tmp/hauk-profile. This generates video and a tiny arithmetic fixture locally and writes profile.json. It fetches no models or datasets. The supplied profile command records aggregate timings, exit status, OS child memory high-water mark and output. Use an external process observer to separate individual stages.

## Batching and parallelism

python -m pitchcam.benchmark_execution measures a generated elementwise-square ONNX graph over 64 RGB tiles of 64 × 64 repeated 50 times on CPU.

| Execution | Wall seconds |
|---|---|
| Batch one | 0.0609 |
| Batch eight | 0.0255 |
| Two independent batch-eight jobs sequentially | 0.0364 |
| Two independent batch-eight jobs in parallel | 0.0724 |

All compared arrays were exactly equal. The graph has no trained parameters. It isolates dispatch and array overhead. Fixed-batch exported detectors can reject batches larger than one. Real tiled models require their own output-equivalence test, including NMS order and floating-point thresholds.

The dependent process stages consume the preceding stage's outputs. Running them concurrently needs a streaming redesign and cannot be justified by this small experiment. Production batching and stage ordering remain as before. No production speed-up was claimed from the arithmetic result. On this run parallel independent work was slower.

## GPU cost formula

Let r_stitch, r_detect, r_kits, r_render and r_heatmap be measured GPU-host wall seconds per minute of footage, and P the hourly rental price.

compute_cost = P × 90 × (r_stitch + r_detect + r_kits + r_render + r_heatmap) / 3600

Add instance startup time, transfer time while the instance is billed, storage and egress charges. Fill in the rates from the actual exported models and intended video size. Human calibration and kit review can leave a rented instance idle, so schedule these steps before a long billed run. The synthetic CPU rates above are unsuitable for a GPU quote.
