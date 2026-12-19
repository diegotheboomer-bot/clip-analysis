# HAUK / V6

A two-piece PA12 field camera with a black wing visor, recessed hawk, orange seam and an illuminated panel switch. The lower grip carries the bank. The optics stay on the upper shell during a battery change. **Prototype for fit testing.** All dimensions are in mm.

![Assembled camera](renders/front.png)

[STEP assembly](HaukSix.step) · [Print files](stl/) · [Rear](renders/rear.png) · [Side](renders/side.png) · [Base](renders/bottom.png) · [Exploded](renders/exploded.png) · [Airflow](renders/cutaway.png)

## Order and build

Order one of each of the nine STLs at 1:1, SLS or MJF PA12. Use service-standard fine layers (about 0.1 mm), depowder and bead blast. Keep the 2.3 mm shells and louvres light, dye the visor, bezels and lips matte black. Specify UV protection and sealing compatible with PA12. Mask fits and bond faces. All cavities open through the split, slots or bores. Check the service's minimum detail, distortion and insert fit on samples before a full order.

1. Fit the brass inserts into the crown with a controlled jig. Bond the visor and louvres with the mouths down. Seal the louvre sides and upper edges. Paint the recessed logo and apply the #f28c28 trim. The orange belt is a flexible bonded strip, not a rigid print.
2. Bond the bezels into the two ports. Bed each 25 × 2 clear disc on the shoulder with compatible optical sealant around the edge. Bond the black front lip to retain it. Keep the 21.4 clear opening free. Fit the gasketed 19 mm button and rear acoustic membrane, then secure the mic to its shelf.
3. Fit cameras first from inside, four M2 × 6 per board with a short right-angle driver. Route the 31-pin 0.3 pitch flexes in the front loops. Attach the PD controller to its pad. Fit the heatsink with thermal interface and fan to the ROCK on the bench, plug in the leads, then mount the PCB to the roof posts with four M2.5 × 8 screws from below. Confirm the cooler retention system with the supplier.
4. Bond a knurled 1/4-20 metal socket to the keel to the specified **flush** face position, plus the rubber foot. Use a matching cylindrical insert for this bore. Fit the bank port to the right, plug it in and secure the compressible pads. Seat a continuous closed-cell foam gasket, 2.75 wide × 1 nominal compressed to 0.8. Tighten eight M3 × 12 from below in opposing pairs. Seal the screw heads. Swap the bank off the mast by supporting both halves, opening these screws and unplugging the bank. Charge it separately.

## Check before ordering

- Measure the actual ROCK 5B+ (100 × 72 assumed), 92 × 64 mount pattern, underside, ports, USB-C plug, heat spreader, 20 high sink and 40 × 40 × 10 fan. Check all header and cable exits. Electronics, threads, adhesives, hardware and cable terminations are simplified envelopes.
- Verify the Radxa IMX415 module (32 square, 26 hole pitch, 18 lens depth), entrance pupil, window thickness and actual field. Axes are ±32.5°, lenses 64 apart at the windows. The 75° rectilinear 16:9 model gives 140° combined, 10° overlap and 2.06 radial corner margin. Confirm distortion, stitching, glare and parallax with a real pair. Each 150 flex has 145 routed plus 5 allowed for ends. Verify the 4 bend radius, connector orientation and fold retention.
- Check the 120 × 66 × 27 bank and 32 plug bay. Confirm real PD profiles at load. The 22 × 30 × 10 PD block is reserved space. Source and bench-test a PD-compatible disconnect controlled by the latching button, with the ring on switched power. Verify off current, restart and safe shutdown. No tested switch circuit is supplied.
- Balance estimate 833 g with assumed part masses, mount within 0.54 mm horizontally of estimated centre. Confirm physically with the chosen bank. A 7 mm projecting stud gives 6.25 useful engagement after 0.2 pad and 0.55 lead allowance. Measure the actual plate and avoid bottoming in the 9 deep insert. Test insert pullout, mast loading and use an independent safety tether before raising it.
- Air enters under the lower left louvres, passes over the PCB to the downdraft fan, through the fins and out high right. Three 40 × 3.2 slots per side. Arrows show intent only. Check wind-driven spray, condensation, joint leaks, fan recirculation, wireless range and two-hour sun exposure under recording load. Log battery and CPU temperatures against supplier limits and the stated 80 °C throttle point. No IP, cooling or load rating.

## Rebuild and verify

Run here on Linux with Python 3.12 and the repo brand SVG available. Edit dimensions at the top of case.py. Adjust dependent hardpoints and routes for real parts. Rerun after edits. The renderer uses DejaVu Sans Bold and a local temporary mesh cache produced by the build.

```sh
python -m pip install cadquery==2.7.0 svgpathtools shapely trimesh embreex scipy pillow
python case.py --mesh
python verify.py
OPENBLAS_NUM_THREADS=1 python render.py 1800
```

[Pair report](overlaps.csv) lists 3,916 common volumes in mm³, all zero for this revision. The additional check found zero printed obstructions in 53,375 rays per camera and clear 6.4 driver paths for the eight M3 heads. STEP reread gave 90 valid solids. All nine meshes passed watertight volume checks. These are nominal checks. Verify tolerances, full assembly motion, M2 tool access and cable strain on a physical build.
