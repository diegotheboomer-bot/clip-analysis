# ARC • flush visor verification

## Envelope

All dimensions in mm. Includes tether and adhesive trim. References from the brief are assumed. The previous branch render is from the later wide prototype and its envelope differed from the supplied comparison.

| Version | Width × depth × height | Calc change to new shell |
|---|---|---|
| Original ARC (assumed) | 172.5 × 155 × 64 | +61.42 × +105.63 × +24.30 |
| Prototype in brief (assumed) | 234 × 239 × 88 | −0.08 × +21.63 × +0.30 |
| Previous wide CAD (calc) | 234.42 × 227.86 × 87.90 | −0.50 × +32.77 × +0.40 |
| Flush visor (calc) | 233.92 × 260.63 × 88.30 | — |

The forward slope increases depth. Moving the nose screws behind the camera boards reduced exposed lid area from about 304 to 264 cm² (calc). See [updated thermal estimate](THERMAL.md). Check carrier insertion past the screw sleeves and the smaller lid opening with a mock-up before ordering.

## Spacing trials

[Same-angle renders](renders/spacing.png) · [Before](renders/before.png) · [After](renders/front.png)

Rectilinear disparity = focal length × baseline / range in the same units. Assumed focal length 818 px. This is a geometric comparison for rectified images. It does not predict the residual error after stitching.

| Assumed baseline mm | Calc px at 5 m | Calc px at 10 m | Calc px at 20 m | CAD result (calc) |
|---|---:|---:|---:|---|
|60|9.816|4.908|2.454|Rejected, bracket intersects tub by 35.94 mm³|
|70|11.452|5.726|2.863|Clear, lower parallax option|
|75|12.27|6.135|3.0675|Clear, selected|

All trials cleared the sampled optics checks. The narrow trial used individual cosmetic covers before the single trim was added. Original pupil spacing was about 36% of width (calc). The trials were about 26%, 30% and 32% (calc). The widest looks closest to the reference and gives the nose more space between rings.

## Selected model output

Captured stdout, in order, from model.py, optics.py, routing.py, visor_check.py and boss_check.py. Results are calc on assumed envelopes and the mfr lens data in [PARTS](PARTS.md). Angles in degrees.

```text
calc screws 14 max arc pitch 48.000102435279054 min centre to groove 6.5
calc min planar clearance to gland through 4.8
calc min planar clearance to gland lid insert 4.3
calc min planar clearance to gland bottom counterbore 3.3
calc minimum floor land 4.293456661508109
Lid
calc pad 1.0000000000000004 gross exposed lid projected mm2 26365.178910545226
calc battery gap to PCB 12.399999999999999 to sink 5.600000000000001
calc baseline mm 75 window diameter 32.7 recess 1.0
calc parallax px at 5 m 12.27
calc parallax px at 10 m 6.135
calc parallax px at 20 m 3.0675
calc bracket solids 1 tub solids 1
arc_proto overall [233.9200002  260.62661203  88.3       ]
98 groups 0 overlaps
Tub watertight True solid True
101 STEP solids, relative volume error 1.5065605352138078e-07
calc worst front plane radius 14.528101415429386 minimum glass diameter 32.656202830858774
calc sampled lip clearance 32.6 mm glass -0.028101415429386378
calc sampled lip clearance 32.7 mm glass 0.021898584570614332
calc overlap horizontal spec minus separation 18.900000000000006 baseline mm 75.0
L calc nominal 0 blocked / 39936
L calc tolerance 0 blocked / 1277952
R calc nominal 0 blocked / 39936
R calc tolerance 0 blocked / 1277952
calc symmetric PCB-only minimum baseline mm 55.83
calc FPC min radius mm 2.5 assumed design radius mm 5
calc left rounded path mm 169.6 with assumed 20 mm allowance, round up to 5 mm 190
calc right rounded path mm 219.1 with assumed 20 mm allowance, round up to 5 mm 240
calc seal nominal squeeze %, fill % 25.0 77.29
calc insert edge to gland mm 4.3
calc visor slope 0 unexpected first hits 0 / 149760 set()
calc visor slope -0.25 unexpected first hits 0 / 149760 set()
calc visor slope 0.25 unexpected first hits 0 / 149760 set()
calc sampled sleeve min wall mm for bore radius 3.2 1.499
calc min below external skirt 1.499
calc sampled sleeve min wall mm for bore radius 1.7 0.884
calc min below external skirt 2.999
calc radial sleeve samples 76160
```

- **Calc** screw pitch measured along the sampled offset route around the entire perimeter including the nose. Minimum projected gland gap includes the bottom counterbore. The narrowest radial land is beside the external skirt recess above the boss, outboard of the seal. The sleeve check samples the actual tub triangles. It does not prove clamp strength or water resistance.
- **Calc** smallest passing diameter on an assumed 0.1 mm grid with fixed 1.8 mm lip and 1 mm recess. The next smaller glass fails the front-plane ray bound. Only about 0.022 mm sampled radial clearance remains at the front. Recheck using measured pupils and manufacturing tolerances before cutting glass.
- **Calc** sampled full 127.9° cone per camera with assumed 13 pupil origins, 24 radii and 128 azimuths. Each tolerance test takes all 32 corners of independent ±0.5 translation in XYZ and ±1° pitch and yaw. Excludes the corresponding glass and barrel, treats all other CAD as opaque. No refraction, lens distortion, assembly shift under load or validation of the true entrance pupil. Horizontal overlap is a spec subtraction, not calibrated stitch coverage at every elevation.
- **Assumed** left-facing CSI mouths. Both flex centrelines cross the nose toward the left side, the inner one via a higher path. The estimate trims tangent lengths and adds circular arcs. Verify ribbon width, torsion, latch clearance, pinout, insertion length and high-speed signal quality on hardware. No solid cables or routed sweep check. Compare stock to the provisional length targets first.
- **Calc** overlaps.csv checks solid pairs with positive intersection volume above 0.00001 mm³. Intentional touching surfaces and unmodelled harnesses, threads, fits, gland finish, assembly sequence and strength are outside that test. STL watertight means a closed mesh only. This is not an ingress rating.

The front visibility test samples three viewing slopes (assumed) across the visor. It checks for exposed internal parts with windows treated as closed. It cannot detect all leakage paths.
