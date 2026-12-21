# HAUK · Two custom RK3588 enclosure concepts

**Prototype Arc first.** Its smaller lens separation reduces near-field disparity, and the battery stays behind one workshop seal. Prototype Ridge first if a dry battery swap between games is essential. Both need real sensor, seal, board and heat tests. IP66 and IP67 are separate unverified objectives.

| | [Arc](arc/README.md) | [Ridge](ridge/README.md) |
|---|---|---|
| CAD envelope, mm | 172.5 × 155.2 × 64.4 | 218.6 × 146 × 78.5 |
| Main service | Workshop split | Top lid and rear pack door |
| Heat rejection | Bonded metal island | Finned spreader with seal |
| Optical baseline | 58.67 mm | 91.31 mm |
| Modelled groups / pair checks | 94 / 4,371 | 98 / 4,753 |
| Imported STEP solids | 97 | 100 |
| Print meshes | 2 | 8 |

## What to send for quotation

Send the chosen STEP, [board brief](engineering/BOARD.md), [BOM framework](engineering/board-bom.csv), [sealing spec](engineering/SEALING.md), [test checklist](engineering/ingress-checklist.csv), [power scenarios](engineering/POWER.md) and [optics report](engineering/OPTICS.md). Request a priced engineering prototype, tooling review and full validation plan separately. Do not release tooling. Both designs assume a 90 × 62 mm PCB and four centred 80 × 52 mm pitch holes. Envelopes only. No routed PCB, fabrication data or validated harness. Resolve accessible storage, pack protection, dual-camera timing and charger interlock before freezing the shell.

Start with dummy components and water indicators. Then test real dual-stream recording on a bench, followed by hot and cold logging inside a closed prototype. Qualify impact and mount loads separately. Do not install over people without a validated mount and independent safety tether. Only a representative tested build can support an ingress claim.

## Build and verification

Run below from hardware/production, preserving the pitchcam/brand SVG in the archive. Python 3.12 with CadQuery 2.7.0. All dimensions in mm. Each assembly is checked for positive common CAD volume above 0.00001 mm³, STL closure and STEP round-trip integrity. A clean overlap table does not establish retention, working clearance, wiring fit, gasket pressure or a watertight physical assembly. The views show CAD with simulated material finishes. The exploded view separates components for identification.

```sh
python -m pip install cadquery==2.7.0 numpy shapely svgpathtools trimesh embreex scipy pillow
export OPENBLAS_NUM_THREADS=1
for d in arc ridge; do
  (cd "$d" && PYTHONPATH=.. python model.py) || exit 1
  python render.py "$d" 1650 front rear exploded bottom
done
python engineering/optics.py --self-test
python engineering/optics.py
python -m unittest discover -s engineering
python viewer.py HAUK-Compare.html
```

Open the generated HTML in a current WebGL 2 browser with DecompressionStream support. The template viewer.html needs the build step above. All model data stays local.
