# ARC • CAD run

Captured stdout from model.py, optics.py, routing.py and visor_check.py. All results below **calc** on the assumed envelopes in PARTS. Lengths in mm, angles in degrees. The original owner reference was 172.5 × 155 × 64. Overall includes tether, lens surrounds and button. Main plan uses one assumed 1.36 scale factor. The protrusions make the bounding box grow unevenly.

```text
calc screws 14 max arc pitch 43.24478321492095 centre to groove 5, bore edge to groove 3.3
Lid
calc pad 1.0000000000000004 gross exposed lid projected mm2 30397.555387726596
calc battery gap to PCB 12.399999999999999 to sink 5.600000000000001
Optics
calc bracket solids 1 tub solids 1
arc_proto overall [234.4200002  227.85971616  87.9       ]
99 groups 0 overlaps
Tub watertight True solid True
100 STEP solids, relative volume error 2.7479043418487947e-07
calc overlap horizontal spec minus separation 18.900000000000006 baseline mm 84.32000000000001
L calc nominal 0 blocked / 39936
L calc tolerance 0 blocked / 1277952
R calc nominal 0 blocked / 39936
R calc tolerance 0 blocked / 1277952
calc symmetric PCB-only minimum baseline mm 55.83
calc FPC min radius mm 2.5 assumed design radius mm 5
calc left rounded path mm 166.5 with assumed 20 mm allowance, round up to 5 mm 190
calc right rounded path mm 217.1 with assumed 20 mm allowance, round up to 5 mm 240
calc seal nominal squeeze %, fill % 25.0 77.29
calc insert edge to gland mm 2.7
calc visor slope 0 unexpected first hits 0 / 149760 set()
calc visor slope -0.25 unexpected first hits 0 / 149760 set()
calc visor slope 0.25 unexpected first hits 0 / 149760 set()
```

- **Calc** overall 234.42 × 227.86 × 87.90 vs reference, up about 36%, 47%, 37%. The taller stack sets the height. This is a conservative layout, no global minimum search.
- **Calc** pitch uses a sampled offset curve including the nose. The groove starts 5 from the screw centreline, 3.3 from the through bore and 2.7 from the insert edge. Check machined dimensions after impregnation. The screw pitch limit is 50 assumed per brief.
- **Calc** sampled full 127.9° cone per camera with assumed 13 pupil origins, 24 radii and 128 azimuths. Each tolerance test takes all 32 corners of independent ±0.5 translation in XYZ and ±1° pitch and yaw. Excludes the corresponding glass and barrel, treats all other CAD as opaque. No refraction, lens distortion, assembly shift under load or validation of the true entrance pupil. Horizontal overlap is a spec subtraction, not calibrated stitch coverage at every elevation.
- **Calc** minimum spacing projects the assumed rear PCB corners on the lateral axis in a symmetric assembly. At the requested 45 the boards intersect. Recompute before locking the bracket. The original ARC used 62 mm spacing. At the same relative spacing on this wider shell, 62 × 1.36 = 84.32 mm (calc). Compared with the prior 58 mm layout, depth-dependent disparity rises about 45% at equal range (calc, first-order). Test near-field stitching with moving players.
- **Assumed** left-facing CSI mouths. Both flex centrelines cross the nose toward the left side, the inner one via a higher path. The estimate trims tangent lengths and adds circular arcs. Verify ribbon width, torsion, latch clearance, pinout, insertion length and high-speed signal quality on hardware. No solid cables or routed sweep check. Compare stock to the provisional length targets first.
- **Calc** overlaps.csv checks solid pairs with positive intersection volume above 0.00001 mm³. Intentional touching surfaces and unmodelled harnesses, threads, fits, gland finish, assembly sequence and strength are outside that test. STL watertight means a closed mesh only. This is not an ingress rating.

The front visibility test samples three viewing slopes (assumed) across the visor. It checks for exposed internal parts with windows treated as closed. It cannot detect all leakage paths.
