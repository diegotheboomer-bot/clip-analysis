# ARC • simulated steady states

All outputs below are **simulated** with reduced airflow. All conditions and limits are **assumed**. No hardware test. Click a case for all four plots. [CSV](results.csv) includes full precision and residuals. [Method and caveats](README.md).

## Simulated temperatures in °C

Flags use assumed limits above 85 °C RK, 70 °C SSD, 60 °C pack discharge and 45 °C charge. Charge flags compare a recording temperature to a limit. Charging was never simulated. Reported temperatures have been rounded after flagging.

Simulated case | Assumed W | RK peak | SSD peak | Pack face peak | Pack mean | Air mean | Lid peak | Shell peak | Over limit
---|---:|---:|---:|---:|---:|---:|---:|---:|---
[Sun](images/sun0_0.webp) | 8.4 | 89.2 | 83.1 | 63.8 | 61.9 | 58.3 | 74.6 | 62.2 | RK SSD discharge charge
[Sun](images/sun0_1.webp) | 12.1 | 102.2 | 94.4 | 70.2 | 67.8 | 61.8 | 80.0 | 64.4 | RK SSD discharge charge
[Sun](images/sun0_2.webp) | 16.6 | 116.0 | 107.2 | 78.9 | 76.0 | 66.2 | 86.0 | 70.9 | RK SSD discharge charge
[Front wind](images/front0_0.webp) | 8.4 | 79.6 | 74.2 | 57.0 | 55.3 | 51.6 | 63.5 | 54.7 | SSD charge
[Front wind](images/front0_1.webp) | 12.1 | 91.6 | 84.8 | 62.4 | 60.2 | 54.3 | 67.8 | 56.2 | RK SSD discharge charge
[Front wind](images/front0_2.webp) | 16.6 | 104.6 | 97.2 | 70.0 | 67.4 | 57.6 | 72.5 | 59.0 | RK SSD discharge charge
[Side wind](images/side0_0.webp) | 8.4 | 79.5 | 74.1 | 56.9 | 55.2 | 51.6 | 63.4 | 54.8 | SSD charge
[Side wind](images/side0_1.webp) | 12.1 | 91.6 | 84.7 | 62.3 | 60.1 | 54.3 | 67.7 | 56.3 | RK SSD discharge charge
[Side wind](images/side0_2.webp) | 16.6 | 104.5 | 97.2 | 70.0 | 67.3 | 57.7 | 72.4 | 59.0 | RK SSD discharge charge
[White shade](images/canopy0_0.webp) | 8.4 | 86.3 | 80.4 | 62.3 | 60.5 | 56.6 | 70.9 | 58.6 | RK SSD discharge charge
[White shade](images/canopy0_1.webp) | 12.1 | 101.1 | 93.5 | 69.6 | 67.2 | 61.1 | 78.7 | 62.4 | RK SSD discharge charge
[White shade](images/canopy0_2.webp) | 16.6 | 116.9 | 107.8 | 79.3 | 76.3 | 66.5 | 87.1 | 71.2 | RK SSD discharge charge
[No sun](images/dark0_0.webp) | 8.4 | 74.6 | 70.2 | 56.6 | 55.2 | 50.6 | 56.4 | 53.3 | SSD charge
[No sun](images/dark0_1.webp) | 12.1 | 88.5 | 82.7 | 63.4 | 61.5 | 54.5 | 62.8 | 57.3 | RK SSD discharge charge
[No sun](images/dark0_2.webp) | 16.6 | 103.3 | 97.2 | 72.5 | 70.1 | 59.2 | 69.6 | 65.9 | RK SSD discharge charge
[10 mm fins](images/fin100_0.webp) | 8.4 | 87.2 | 81.6 | 63.1 | 61.2 | 57.7 | 73.0 | 61.5 | RK SSD discharge charge
[10 mm fins](images/fin100_1.webp) | 12.1 | 99.6 | 92.7 | 69.3 | 67.0 | 61.1 | 78.1 | 63.7 | RK SSD discharge charge
[10 mm fins](images/fin100_2.webp) | 16.6 | 113.0 | 105.3 | 77.8 | 75.0 | 65.3 | 83.7 | 70.1 | RK SSD discharge charge
[15 mm fins](images/fin150_0.webp) | 8.4 | 86.0 | 80.6 | 62.6 | 60.7 | 57.1 | 71.5 | 61.0 | RK SSD discharge charge
[15 mm fins](images/fin150_1.webp) | 12.1 | 98.3 | 91.6 | 68.7 | 66.4 | 60.4 | 76.4 | 63.0 | RK SSD discharge charge
[15 mm fins](images/fin150_2.webp) | 16.6 | 111.4 | 104.1 | 77.1 | 74.3 | 64.6 | 81.7 | 69.5 | RK SSD discharge charge
[Insulation](images/sheet0_0.webp) | 8.4 | 89.6 | 83.8 | 61.5 | 60.1 | 58.2 | 74.7 | 62.2 | RK SSD discharge charge
[Insulation](images/sheet0_1.webp) | 12.1 | 102.6 | 95.4 | 67.3 | 65.5 | 61.7 | 80.1 | 64.4 | RK SSD discharge charge
[Insulation](images/sheet0_2.webp) | 16.6 | 116.6 | 108.1 | 75.8 | 73.3 | 66.1 | 86.1 | 70.8 | RK SSD discharge charge
[Sun · far refinement](images/sun1_0.webp) | 8.4 | 89.3 | 83.1 | 63.9 | 61.9 | 58.4 | 74.6 | 62.3 | RK SSD discharge charge
[Sun · far refinement](images/sun1_1.webp) | 12.1 | 102.2 | 94.5 | 70.3 | 67.9 | 61.9 | 80.0 | 64.5 | RK SSD discharge charge
[Sun · far refinement](images/sun1_2.webp) | 16.6 | 116.1 | 107.3 | 79.0 | 76.1 | 66.3 | 86.0 | 71.1 | RK SSD discharge charge
[Sun · local refinement](images/sun3_0.webp) | 8.4 | 88.1 | 82.6 | 63.9 | 61.9 | 58.4 | 74.8 | 62.4 | RK SSD discharge charge
[Sun · local refinement](images/sun3_1.webp) | 12.1 | 100.2 | 93.8 | 70.2 | 67.8 | 62.0 | 80.2 | 64.6 | RK SSD discharge charge
[Sun · local refinement](images/sun3_2.webp) | 16.6 | 113.2 | 106.6 | 78.8 | 76.0 | 66.3 | 86.3 | 71.9 | RK SSD discharge charge
[Sun · finer chip](images/sun4_0.webp) | 8.4 | 87.0 | 82.4 | 63.8 | 61.9 | 58.4 | 74.8 | 62.4 | RK SSD discharge charge
[Sun · finer chip](images/sun4_1.webp) | 12.1 | 98.9 | 93.4 | 70.1 | 67.7 | 61.9 | 80.3 | 64.6 | RK SSD discharge charge
[Sun · finer chip](images/sun4_2.webp) | 16.6 | 111.6 | 106.2 | 78.6 | 75.8 | 66.3 | 86.3 | 71.6 | RK SSD discharge charge

## Simulated heat paths in watts

Positive values leave each body. Sun is absorbed power. Total input includes electronics and sun. Lid includes fins. Shade exchanges with the lid cancel in the total. These paths include sunlight and do not isolate chip heat.

Simulated log | Assumed W | Sun | Total in | Lid | Tub | Glass | Shade | Total out at domain | Error % | Heat residual | Step K
---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:
[Sun](logs/sun0.log) | 8.4 | 11.922 | 20.322 | 10.426 | 9.717 | 0.178 | 0.000 | 20.322 | 0.00073 | 4.53e-04 | 0.0274
[Sun](logs/sun0.log) | 12.1 | 11.922 | 24.022 | 12.301 | 11.510 | 0.211 | 0.000 | 24.022 | 0.00015 | 3.27e-04 | 0.0247
[Sun](logs/sun0.log) | 16.6 | 11.922 | 28.522 | 14.445 | 13.822 | 0.254 | 0.000 | 28.522 | 0.00100 | 4.83e-04 | 0.0257
[Front wind](logs/front0.log) | 8.4 | 11.922 | 20.322 | 11.884 | 8.278 | 0.161 | 0.000 | 20.321 | 0.00215 | 5.56e-04 | 0.0133
[Front wind](logs/front0.log) | 12.1 | 11.922 | 24.022 | 13.942 | 9.890 | 0.189 | 0.000 | 24.021 | 0.00364 | 4.61e-04 | 0.0275
[Front wind](logs/front0.log) | 16.6 | 11.922 | 28.522 | 16.274 | 12.021 | 0.227 | 0.000 | 28.522 | 0.00104 | 9.25e-05 | 0.0228
[Side wind](logs/side0.log) | 8.4 | 11.922 | 20.322 | 11.886 | 8.278 | 0.161 | 0.000 | 20.321 | 0.00216 | 5.68e-04 | 0.0126
[Side wind](logs/side0.log) | 12.1 | 11.922 | 24.022 | 13.942 | 9.891 | 0.188 | 0.000 | 24.021 | 0.00351 | 4.56e-04 | 0.0261
[Side wind](logs/side0.log) | 16.6 | 11.922 | 28.522 | 16.273 | 12.023 | 0.226 | 0.000 | 28.522 | 0.00082 | 8.74e-05 | 0.0240
[White shade](logs/canopy0.log) | 8.4 | 9.216 | 17.616 | 1.560 | 6.675 | 0.165 | 9.216 | 17.616 | 0.00001 | 8.74e-06 | 0.0295
[White shade](logs/canopy0.log) | 12.1 | 9.216 | 21.316 | 2.982 | 8.913 | 0.205 | 9.216 | 21.316 | 0.00001 | 1.91e-05 | 0.0273
[White shade](logs/canopy0.log) | 16.6 | 9.216 | 25.816 | 4.606 | 11.737 | 0.257 | 9.216 | 25.816 | 0.00002 | 1.74e-05 | 0.0294
[No sun](logs/dark0.log) | 8.4 | 0.000 | 8.400 | 4.155 | 4.125 | 0.120 | 0.000 | 8.400 | 0.00001 | 7.98e-04 | 0.0138
[No sun](logs/dark0.log) | 12.1 | 0.000 | 12.100 | 6.021 | 5.928 | 0.152 | 0.000 | 12.100 | 0.00036 | 2.90e-04 | 0.0190
[No sun](logs/dark0.log) | 16.6 | 0.000 | 16.600 | 8.162 | 8.243 | 0.194 | 0.000 | 16.600 | 0.00013 | 3.15e-04 | 0.0261
[10 mm fins](logs/fin100.log) | 8.4 | 11.922 | 20.322 | 10.787 | 9.362 | 0.173 | 0.000 | 20.322 | 0.00092 | 2.38e-04 | 0.0133
[10 mm fins](logs/fin100.log) | 12.1 | 11.922 | 24.022 | 12.746 | 11.071 | 0.204 | 0.000 | 24.022 | 0.00051 | 1.48e-04 | 0.0222
[10 mm fins](logs/fin100.log) | 16.6 | 11.922 | 28.522 | 14.993 | 13.283 | 0.247 | 0.000 | 28.522 | 0.00013 | 8.32e-05 | 0.0133
[15 mm fins](logs/fin150.log) | 8.4 | 11.922 | 20.322 | 11.096 | 9.058 | 0.169 | 0.000 | 20.321 | 0.00413 | 9.12e-04 | 0.0143
[15 mm fins](logs/fin150.log) | 12.1 | 11.922 | 24.022 | 13.122 | 10.701 | 0.199 | 0.000 | 24.022 | 0.00009 | 7.33e-04 | 0.0235
[15 mm fins](logs/fin150.log) | 16.6 | 11.922 | 28.522 | 15.448 | 12.834 | 0.240 | 0.000 | 28.522 | 0.00006 | 5.46e-04 | 0.0285
[Insulation](logs/sheet0.log) | 8.4 | 11.922 | 20.322 | 10.453 | 9.691 | 0.178 | 0.000 | 20.322 | 0.00025 | 4.85e-04 | 0.0206
[Insulation](logs/sheet0.log) | 12.1 | 11.922 | 24.022 | 12.336 | 11.476 | 0.210 | 0.000 | 24.022 | 0.00026 | 3.40e-04 | 0.0212
[Insulation](logs/sheet0.log) | 16.6 | 11.922 | 28.522 | 14.485 | 13.784 | 0.253 | 0.000 | 28.522 | 0.00111 | 5.32e-04 | 0.0259
[Sun · far refinement](logs/sun1.log) | 8.4 | 11.922 | 20.322 | 10.439 | 9.704 | 0.179 | 0.000 | 20.322 | 0.00058 | 2.64e-04 | 0.0221
[Sun · far refinement](logs/sun1.log) | 12.1 | 11.922 | 24.022 | 12.318 | 11.493 | 0.211 | 0.000 | 24.022 | 0.00022 | 2.38e-04 | 0.0253
[Sun · far refinement](logs/sun1.log) | 16.6 | 11.922 | 28.522 | 14.467 | 13.800 | 0.255 | 0.000 | 28.522 | 0.00066 | 2.86e-04 | 0.0245
[Sun · local refinement](logs/sun3.log) | 8.4 | 11.922 | 20.322 | 10.485 | 9.658 | 0.179 | 0.000 | 20.322 | 0.00002 | 7.10e-04 | 0.0278
[Sun · local refinement](logs/sun3.log) | 12.1 | 11.922 | 24.022 | 12.383 | 11.427 | 0.211 | 0.000 | 24.022 | 0.00011 | 4.64e-04 | 0.0255
[Sun · local refinement](logs/sun3.log) | 16.6 | 11.922 | 28.522 | 14.556 | 13.711 | 0.255 | 0.000 | 28.522 | 0.00028 | 4.58e-04 | 0.0269
[Sun · finer chip](logs/sun4.log) | 8.4 | 11.922 | 20.322 | 10.493 | 9.650 | 0.178 | 0.000 | 20.322 | 0.00092 | 4.67e-04 | 0.0162
[Sun · finer chip](logs/sun4.log) | 12.1 | 11.922 | 24.022 | 12.399 | 11.412 | 0.211 | 0.000 | 24.022 | 0.00047 | 4.09e-04 | 0.0186
[Sun · finer chip](logs/sun4.log) | 16.6 | 11.922 | 28.522 | 14.582 | 13.686 | 0.254 | 0.000 | 28.522 | 0.00019 | 4.93e-04 | 0.0276

## Simulated reduction relative to still sun in °C

Positive means cooler. Each cell gives RK / battery face. Environmental changes are separate runs, never additive.

Simulated change | Assumed 8.4 W | Assumed 12.1 W | Assumed 16.6 W
---|---:|---:|---:
Front wind | +9.61 / +6.88 | +10.53 / +7.82 | +11.48 / +8.86
Side wind | +9.69 / +6.96 | +10.61 / +7.88 | +11.56 / +8.92
White shade | +2.99 / +1.52 | +1.07 / +0.58 | -0.83 / -0.37
No sun | +14.68 / +7.25 | +13.69 / +6.81 | +12.73 / +6.37
10 mm fins | +2.04 / +0.72 | +2.55 / +0.88 | +3.08 / +1.09
15 mm fins | +3.21 / +1.28 | +3.91 / +1.54 | +4.63 / +1.83
Insulation | -0.37 / +2.37 | -0.48 / +2.92 | -0.55 / +3.10
Sun · far refinement | -0.04 / -0.07 | -0.04 / -0.08 | -0.04 / -0.09
Sun · local refinement | +1.14 / -0.02 | +1.92 / +0.02 | +2.85 / +0.05
Sun · finer chip | +2.22 / +0.07 | +3.31 / +0.16 | +4.40 / +0.25
