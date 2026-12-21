# HAUK dual-camera fit and alignment

Both options assume a **75° rectilinear horizontal field per camera**, a 16:9 active crop, ±32.5° yaw, no pitch offset and a 3 mm entrance-pupil radius. These are lens-selection targets. The sensor name alone cannot establish them. The calculated vertical field is 46.69°. Horizontal coverage at infinity is 140° with 10° overlap, before rectification, stabilization or seam cropping.

## Near-field trade-off

| Derived from nominal CAD | Arc | Ridge |
|---|---:|---:|
| Pupil baseline | 58.67 mm | 91.31 mm |
| First centreline overlap ahead of the pupils | 0.335 m | 0.522 m |
| Centreline disparity at 2 m | 1.68° | 2.62° |
| Centreline disparity at 10 m | 0.34° | 0.52° |

For a target directly ahead at horizontal depth D, the difference between viewing directions is 2 atan(baseline / (2D)). The two inner edges cross at baseline / (2 tan(5°)). **Prefer Arc for a tighter stitch near the touchline.** Neither geometry removes depth-dependent parallax. Use a seam that avoids cutting through players, retain both raw views and test with players at several distances.

## Mechanical ray check

After building both variants, run from the production directory with NumPy and embreex installed.

```sh
python engineering/optics.py --self-test
python engineering/optics.py
```

The test uses the freshly generated mesh.npz files. It traces the pupil centre and 24 equally spaced rim samples through a 61 × 35 rectilinear grid including corners. Each eye gets 53,375 rays per condition. Every component except the clear windows and internal lens bodies is treated as opaque. An additional 4 mm radius run probes sensitivity to decentring. Only nominal obstructions fail the CLI. This finite sample cannot certify illumination, distortion, real-world field coverage or tolerances. The synthetic test uses clear, fully blocked and partially masked paths.

| Blocked rays per eye | Arc L | Arc R | Ridge L | Ridge R |
|---|---:|---:|---:|---:|
| Nominal 3 mm pupil radius | 0 | 0 | 0 | 0 |
| 4 mm stress radius | 0 | 0 | 0 | 0 |

## Prototype gates

1. Measure the supplier module with its actual lens and active sensor crop. Verify the entrance pupil, barrel travel, lens-to-window clearance and focus lock. The test derives centre lines from the current CAD windows. Replace the assumed pupil offsets behind the inner window (Arc 2 mm, Ridge 2.5 mm) and lens parameters in optics.py with measured values.
2. On each assembled pair calibrate lens distortion, optical centres and relative pose with the window fitted. Record calibration against both module IDs. Recheck after seal compression, hot soak, cold soak, vibration and window replacement.
3. Confirm simultaneous exposure on both modules with a common flashing target and rolling-shutter chart. Measure skew and drift over a full match. Check frame counters and timestamps after a deliberate dropped frame. Match exposure and white balance across the seam.
4. Check cable pinout, bend radius, clamp clearance and strain relief with real MIPI flexes installed. Run simultaneous video and radio under thermal load and log CSI errors and frame drops.
5. Check full-resolution corner falloff on a flat field, then rain, condensation, direct sun and floodlights. Check the installed mast view includes the required pitch corners and near sideline. Verify overlap after all production crops.
