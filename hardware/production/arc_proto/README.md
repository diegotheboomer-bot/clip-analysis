# HAUK ARC • NanoPC prototype

**Fit study for quotes. Hold fabrication until the measurements and fastener details below are closed.** No weather, load, RF or temperature rating.

[Straight-on view](renders/straight.png) · [Original ARC](../arc/renders/front.png)

The visor follows the camera axes (assumed ±44° yaw and 25° down). Both glass seats and the thin orange rings are integrated into the sloped faces. The continuous upper edge shades the windows, with no added brow. **Selected spacing 75 mm** (assumed). Compare the [previous front](renders/before.png), [previous shell spacing trials](renders/spacing.png) and [bottom-up fastener section](renders/fastener.png).

![Front](renders/front.png)

[Assembly STEP](Arc_Proto.step) · [Lid STEP](Lid.step) · [Carrier STEP](Bracket.step) · [PA12 STL](stl/Tub.stl) · [Rear](renders/rear.png) · [Bottom](renders/bottom.png) · [Exploded](renders/exploded.png) · [Seal section](renders/seal.png) · [Bracket section](renders/camera.png)

[Measurements and sources](PARTS.md) · [Calculated checks](CHECKS.md) · [Heat](THERMAL.md) · [Parts to quote](BOM.md)

## Compact version

Calculated size **206.4 × 234.45 × 85.7 mm** with the underside trim and tether. The assumed plan scale is 1.20. The nose is shorter and rounder with the windows still normal to the camera axes. The lid extends beyond the screw line to maintain cooling area. Read [the search and checks](CHECKS.md) and [the battery warning](THERMAL.md) before quoting.

## Layout and fit trial

Below the board is the chosen arrangement. It puts the heaviest replaceable item close to the head and leaves a calculated 3 mm air gap to the drive spreader. Behind the board would lower the lid, but the assumed board and pack alone need 80 + 5 + 74.5 = 159.5 mm fore to aft (calc), before the nose, DC plug, leads, seal and rear sockets. This alternative was assessed in plan only. The optional shade is described in THERMAL.

- Verify board outline, stack, boss centres, connector exits and plug insertion in a cheap dummy first. Measure the actual camera pupil offset and pack axes. Confirm the full-size carrier can be inserted through the lid opening and tipped into position. Static fit does not prove that motion.
- Trial-fit the blind metal mount and independent tether. Finalise the insert shoulder, foot gasket and pull-through resistance before load testing. The nominal mount location must be corrected after weighing the assembled unit.
- Load the windows through the inside, then the flat seals and retainers. Finalise lock threads before ordering. Assemble cameras to the single carrier on a bench using the diagonal screws and locating pins. Attach the flexes first, then insert and secure the carrier from above. Check alignment on an actual stitched scene.
- Fit rear bulkheads, membrane and side antennas. Restrain and isolate the pack. Install SSD, spreader and radio before lowering the board. Route flexes and secure wiring clear of the joint. Pack removal requires lifting the board. The thermistor and power lead solids show partial runs, not a harness.
- Check pad contact using witness film, add dry desiccant in the open pocket, fit the closed silicone loop and tighten the long screws from below in opposing pairs against the hard lands. The screw passages are sleeved by the printed bosses and end outside the cord. Fit the [die-cut adhesive trim](FootTrim.dxf) after the leak test. Peel it off to service. Verify compression around the nose. Leak test an empty assembly first. Test the battery protection and charging lockout separately.

## Service instructions

**MJF service, e.g. JLC3DP** — quote only Tub.stl in mm, white PA12, assumed wall 2.8 mm. Remove powder from all passages and blind holes. MJF can be porous. Require compatible vacuum impregnation or validated sealing before any leak test. Coordinate finishing allowance, flatness, groove machining and insert pilots with the shop. Check the narrow nose and port walls for minimum thickness. Mask sealing lands. Apply matte black visor and collars, thin orange reveal and orange lens accents as finishes. These finish meshes are not loose prints.

**CNC service** — quote Lid.step in light anodised 6061 aluminium. Keep the pedestal integral, machine its contact face and seal land flat, check the skirt fit after finish and keep vent lines blind. Keep the top uninterrupted. Machine the blind insert pockets from below. The mark and piezo target are surface graphics. Quote Bracket.step separately in aluminium, reviewing cutter access and pin bores. No threads, plating allowances, production tolerances or tooling drawings released. Verify the gland and gap pad stack after finishing.

## Reproduce

Run from this directory in the repository. Tested package versions listed in requirements.txt. Section labels use DejaVu Sans on Linux. Preserve the relative locations of the common helper and brand SVG. Save the logs and refresh CHECKS after changing parameters.

```sh
python search.py
python model.py
python validate.py
python optics.py
python visor_check.py
python boss_check.py
python routing.py
python render.py . 1800 straight front rear bottom exploded
python sections.py
```

The renderer uses actual tessellated geometry with illustrative coatings. Exploded offsets are illustrative. The sections are mesh cuts. Values in rendering commands are assumed sampling settings.

To try an alternate spacing, run model.py with one positional baseline in mm from a separate empty directory. This writes the trial outputs there. The default is the selected design. Run optics.py there with the same script path. All dimensions remain assumed until verified.
