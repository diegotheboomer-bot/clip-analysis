# Compact ARC • CAD verification

**Selected envelope (calc)** 206.40 × 234.45 × 85.70 mm including tether and adhesive trim. Against the supplied 233.92 × 260.63 × 88.30 mm reference this saves 11.76% width, 10.04% depth, 2.94% height and 22.96% bounding volume (calc). This is not a weight estimate.

## Search

Dimensions in mm. Search.py sorts by bounding volume. Inputs, trial grid, 3% width-to-depth ratio allowance and assumed orientation are design choices. The preliminary screen includes lid area, rear cable clearance, footprint, seal, screw pitch, optical seat alignment and proportions. Only the smallest passing envelope went through the full final assembly tests below. This is a grid minimum.

- Assumed S from 1.17 to 1.22 in 0.01 increments. Below 1.20 the retained lead exit had less than 2 mm rear clearance. The prior 1.36 shell used a 155 nose. The selected assumed 140 nose uses a 33 radius centre blend and 10 shoulder roll.
- Assumed nose trials 138–141 in unit steps. The shorter options crowded the adhesive foot profile. Assumed slopes 23°, 25° and 27°. The two alternatives to 25° give about 0.66 mm off-plane error at a 19 mm surround radius (calc) and cannot keep the existing aim and flush seat. The search therefore also varied the radius where the sloped visor meets the crown.
- The assumed 75 mm baseline keeps original aim and horizontal overlap. Calculated size includes the same rear tether extension. Window land, boss walls and connector distances below assume the trial parts in PARTS.

Passing screen combinations and rejection totals, captured from search.py.

```text
assumed S nose slope_deg roll_mm | calc W D H mm lid_cm2 (less key and logo)
1.20 140 25 10 | 206.40 234.45 85.70 266.24
1.20 141 25 10 | 206.40 235.45 85.70 266.24
1.20 140 25 8 | 206.40 236.13 85.70 266.24
1.21 141 25 10 | 208.12 236.08 85.70 269.58
1.21 141 25 8 | 208.12 237.76 85.70 269.58
1.22 141 25 10 | 209.84 236.71 85.70 272.93
1.22 141 25 8 | 209.84 238.39 85.70 272.93
calc screen rejects {'window off plane': 96, 'rear lead': 24, 'foot trim': 16, 'aspect': 1}
calc smallest envelope (1.2, 140, 25, 10)
```

## Verification of chosen model

Outputs from model.py, optics.py, routing.py, visor_check.py, boss_check.py and validate.py. All results calc. All geometries assumed except manufacturer data cited in PARTS.

```text
calc screws 12 max arc pitch 49.74124320946527 min centre to groove 6.499885341703163
calc min planar clearance to gland through 4.799885341703162
calc min planar clearance to gland lid insert 4.299885341703162
calc min planar clearance to gland bottom counterbore 3.2998853417031624
calc minimum floor land 2.695527099338978
Lid
calc pad 1.0000000000000075 gross exposed lid projected mm2 27413.92528227848
calc battery gap to PCB 9.799999999999997 to sink 3.0
calc baseline mm 75 window diameter 34.8 recess 1.0
calc parallax px at 5 m 12.27
calc parallax px at 10 m 6.135
calc parallax px at 20 m 3.0675
calc bracket solids 1 tub solids 1
calc body to housing and board fasteners mm LAN0 3.483
calc body to housing and board fasteners mm LAN1 3.97
calc body to housing and board fasteners mm HDMI0 3.9
calc body to housing and board fasteners mm HDMI1 3.9
calc body to housing and board fasteners mm HDMI2 3.9
calc body to housing and board fasteners mm USB2 2.9
calc body to housing and board fasteners mm USB3 2.9
calc body to housing and board fasteners mm DC 2.076
calc body to housing and board fasteners mm TypeC 8.905
calc body to housing and board fasteners mm SD 4.645
calc body to housing and board fasteners mm CSI0 3.758
calc body to housing and board fasteners mm CSI1 4.985
calc body to housing and board fasteners mm SSDSlot 2.721
calc body to housing and board fasteners mm WifiSlot 2.067
calc body to housing and board fasteners mm PowerLead 2.0
calc battery to Tub mm 1.0
calc battery to NVMeSink mm 3.0
arc_proto overall [206.4000002  234.45026071  85.7       ]
94 groups 0 overlaps
Tub watertight True solid True
97 STEP solids, relative volume error 9.574046880844733e-07
calc glass 34.8 nominal bound 11.8289 radial margin 3.7711
calc glass 34.8 tolerance bound 14.5281 radial margin 1.0719
calc overlap horizontal spec minus separation 18.900000000000006 baseline mm 75.0
L calc nominal 0 blocked / 39936
L calc tolerance 0 blocked / 1277952
R calc nominal 0 blocked / 39936
R calc tolerance 0 blocked / 1277952
calc symmetric PCB-only minimum baseline mm 55.83
calc FPC min radius mm 2.5 assumed design radius mm 5
calc left rounded path mm 131.9 with assumed 20 mm allowance, round up to 5 mm 155
calc right rounded path mm 208.0 with assumed 20 mm allowance, round up to 5 mm 230
calc seal nominal squeeze %, fill % 25.0 77.29
calc insert edge to gland mm 4.3
calc visor slope 0 unexpected first hits 0 / 149760 set()
calc visor slope -0.25 unexpected first hits 0 / 149760 set()
calc visor slope 0.25 unexpected first hits 0 / 149760 set()
calc bottom counterbores samples 6144 min radial wall mm 1.799
calc sleeves incl skirt samples 238080 min radial wall mm 2.686
calc PCB0 samples 3584 min radial wall mm 2.299
calc PCB1 samples 3584 min radial wall mm 2.299
calc PCB2 samples 3584 min radial wall mm 2.299
calc PCB3 samples 3584 min radial wall mm 2.299
calc carrier bosses samples 6144 min radial wall mm 3.199
calc mount through samples 1024 min radial wall mm 7.3
calc mount recess samples 1024 min radial wall mm 5.8
calc mount shoulder axial wall mm 1.6
calc metal threads samples 12288 min radial wall mm 5.1
calc tripod hex backing axial wall mm 1.6
calc blind insert pockets samples 35328 min radial wall mm 6.262
calc insert cap axial wall mm 1.6
calc insert cap axial wall mm 1.6
calc insert cap axial wall mm 1.6
calc insert cap axial wall mm 1.6
calc insert cap axial wall mm 1.6
calc insert cap axial wall mm 1.6
calc insert cap axial wall mm 1.6
calc insert cap axial wall mm 1.6
calc insert cap axial wall mm 1.6
calc insert cap axial wall mm 1.6
calc insert cap axial wall mm 1.6
calc insert cap axial wall mm 1.6
Arc_Proto.step 97 valid CAD solids
Lid.step 1 valid CAD solids
Bracket.step 1 valid CAD solids
calc pair checks 4371 single volume STL True
calc projected lid cm2 gross, less logo and key 274.14 266.24
calc size [206.4  234.45  85.7 ] axis reductions % [11.76 10.04  2.94] bounding volume reduction % 22.96
calc W, lid/package/shade deg C 8 68.8 76.8 58.8
calc W, lid/package/shade deg C 10 73.5 83.5 63.5
calc W, lid/package/shade deg C 13 80.5 93.5 70.5
```

- **Calc** connector distances use the trial board connector bodies against the complete lid, tub and board fasteners. The rear port bodies mate with the tub by design. Actual mated plug lengths, bends, mating access, pack expansion, locking flats and wiring clearance are **TODO: measure**.
- **Calc** screw pitch follows the closed sampled path, nose included. Gland gaps include the projected counterbores. Radial rays cover the sleeve including the skirt, PCB supports, carrier bosses, mounting foot and blind inserts. Axial checks sample backs and shoulders. No allowance for thread cutting, tool points or process variation. Verify after sealing.
- **Assumed** glass Ø34.8 with 1.8 radial land. The model tests a 1 mm minimum ray margin including perturbations. Aerial placement and the reduced air gap are untested. See THERMAL before fabrication.
- **Calc** sampled full 127.9° cone per camera with assumed 13 pupil origins, 24 radii and 128 azimuths. Each tolerance test takes all 32 corners of independent ±0.5 translation in XYZ and ±1° pitch and yaw. Excludes the corresponding glass and barrel, treats all other CAD as opaque. No refraction, lens distortion, assembly shift under load or validation of the true entrance pupil. Horizontal overlap is a spec subtraction, not calibrated stitch coverage at every elevation.
- **Assumed** left-facing CSI mouths. Both flex centrelines cross the nose toward the left side, the inner one via a higher path. The estimate trims tangent lengths and adds circular arcs. Verify ribbon width, torsion, latch clearance, pinout, insertion length and high-speed signal quality on hardware. No solid cables or routed sweep check. Compare stock to the provisional length targets first.
- **Calc** overlaps.csv checks solid pairs with positive intersection volume above 0.00001 mm³. Intentional touching surfaces and unmodelled harnesses, threads, fits, gland finish, assembly sequence and strength are outside that test. STL watertight means a closed mesh only. This is not an ingress rating.

The front visibility test samples three viewing slopes (assumed) across the visor. It checks for exposed internal parts with windows treated as closed. It cannot detect all leakage paths.
