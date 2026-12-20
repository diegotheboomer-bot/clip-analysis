# HAUK V6 / Integrated battery

FDM fit prototype. The flush rear door follows the shell, with screws under two removable rubber strips. A recessed cap protects the USB-C socket. The solid keel carries the tripod load separately from the sliding flat pack. The two camera axes remain ±32.5° with 64 mm between window centres. The shell is 72 mm tall. The table below includes the projections.

![Camera](renders/front.png)

[STEP](HaukSix.step) · [STLs](stl/) · [Battery swap](renders/service.png) · [Rear](renders/rear.png) · [Side](renders/side.png) · [Bottom](renders/bottom.png) · [Exploded](renders/exploded.png) · [Cooling section](renders/cutaway.png)

## Build

Print one of each STL at 1:1 in mm. Files in stl retain assembly coordinates. For ready-oriented copies run orient.py as below, using your camera yaw in degrees. Place one at a time and keep supports enabled where specified. Use the slicer's lay-on-face tool and drop to the bed. +Y is the rear, +Z is up. With a 0.4 mm nozzle start at 0.20 mm layers, 0.40 mm lines and four perimeters. Target at least two lines for 0.8 mm details. Use local solid fill around inserts, ribs and the mount. Inspect each sliced layer for missing thin features, especially logo tips, slot edges and seal lands. Disable automatic hole or XY offsets until calibrated.

Use enclosed, ventilated ASA for the radio-transparent shells. For PA-CF use dry material and a hardened nozzle only if the filament maker supports 0.4 mm. Check RF loss before choosing conductive filled filament. Use a brim on large parts and test shrinkage on a coupon with the actual inserts, seals and a sliding fit. Do not rely on FDM layer adhesion alone for overhead safety.

| STL | Bed face and support |
|---|---|
| Crown | Roof down, button removed. Support the visor, carrier rails, microphone ledge and overhanging seats locally. Keep supports out of ducts and insert bores. |
| Keel | Stand on the front with rear opening up so the tunnel builds along its length. Use a broad brim and external cradle supports under both sloped nose faces, the outside boss and seam overhangs. Support the tunnel start through the open electronics side. Avoid trapped support inside the bay. Check the upright part fits the printer height. |
| Cassette | Flat runner undersides down. Bridge the short handle lip or support just the lip. Keep the centre channel open. |
| Door | Flat gasket face down. No internal supports. Clean the screw recesses and check flatness against the jamb. |
| CarrierL | Large flat PCB face down, rotate out the yaw first. Support the two projecting feet locally. |
| CarrierR | Same PCB face down, opposite yaw. Support under each foot and leave the bolt bores clear. |

Remove support, deburr and check for warp. Seal porous surfaces without building up the fits. Mask the seats and gasket lands. Finish the raised visor and surrounds in matte black. Apply orange #f28c28 to rings and flexible seam trim. Fill the recessed hawk dark. Rubber strips, cap, gaskets, pads and membranes are separate soft goods, not rigid prints.

## Assembly

1. Fit brass inserts. Seal each 25 × 2 clear disc into its seat **from inside** against the built-in lip. Keep sealant outside the clear area. Seal the button, cap and rear USB-C bulkhead. Secure the microphone on its shelf behind the acoustic membrane.
2. On the bench use four M2 × 5 screws per camera. Insert each loaded carrier from below, move the lens into place, then secure the feet with two M2 × 8 screws and 0.6 mm sealing spacers from below. Route the flexes before fitting the ROCK. Each 150 mm flex allows 145 mm of folds and 5 mm of ends, nominal 4 mm bend radius.
3. Secure the IP2368 and fuse holder on their lands. Fit the heatsink, thermal interface and fan on the board, connect the leads and install the ROCK on four M2.5 × 8 screws from below. Allow strain relief and detachable connections at the split.
4. Fix the insulated distribution junction beside the bay, feed the case-side XT30 harness through the left gland and seal it. Close the independent main joint with 2.75 mm wide closed-cell foam compressed to 0.8 mm and eight M3 × 12 screws. Seal screw heads.
5. Fit a stock 1/4-20 threaded insert directly in the ribbed blind boss. Model dimensions are Ø9.5 × 7.1 mm. Verify hole preparation with the insert supplier and fit a thin rubber foot. Check the stud cannot bottom out. There is no custom metal mount or separate bottom panel.
6. Bond a hydrophobic pressure membrane in the door recess. Apply the continuous frame gasket (0.8 mm compressed) and two elastomer stops against the tray rear rail. Tighten four **M3 × 10** low-profile screws evenly. Head envelope Ø5.5 × 1.6 mm. Check depth before tightening. Cover with removable rubber strips cut to the DoorTrim shapes, with peelable adhesive on the lands. Hold the 0.6 mm main gap with compression stops or insert shoulders.

## Battery swap

Shut down, unplug the charger, bring the camera down and dry it. Peel the two strips, undo four screws and remove the door. Hold both XT30 housings and separate them sideways. Park the case half outside the tray path. Pull the tray back by its handle, allowing 113 mm travel plus hand clearance. Leave the main joint and tripod untouched. Slide the replacement over the central boss, reconnect and tuck the wires above the handle clear of the seal. Inspect and refit the gasket, door and strips.

Use a protected flat 4S1P 21700 pack with four adjacent cells, integrated balancing BMS and a short XT30 pigtail. The assumed **86 × 76 × 22 mm** envelope includes insulation, tabs and protection. Flat packs vary. Measure yours before printing. No centre gap in the pack is needed. The slot is only in the tray. Use compliant runner tape under the tray to maintain the modelled 0.6 mm running gap and restrain the pack with insulating pads. Check retention upside down with a dummy pack.

The XT30 pair is a 30 × 9 × 11 mm fit envelope. Allow flexible strain relief and verify reach, polarity, unplugging and re-stowage with real leads. Use shrouded contacts on the live pack. A two-pin XT30 does not carry balance or temperature signals. Use a compatible internally protected pack with independent temperature cut-off. Never charge bare cells through this interface.

## Power and weather

The capped socket feeds the IP2368 charger and protected battery. Charge with the cap open in dry conditions. Keep the main joint shut. Fit a board configured for this exact 4S chemistry, pack-level protection and cell temperature sensing with charge inhibit at the cell maker's limit (about 45 °C assumed). The vent is for pressure equalization only. The divider and pads limit heat transfer. They do not prove cell temperatures are safe.

The positive routing envelope runs from protected pack through the 19 mm latching LED switch, then fuse holder to the ROCK plug. The negative returns via the distribution junction. Leads assume 2.7 mm insulated OD for 16–18 AWG. Specify source-side overcurrent protection for the run upstream of the switch as well. Verify DC interrupt rating, inrush, LED supply and shutdown. Confirm the exact ROCK revision's fixed-input and CC requirements before energizing. Never expose raw pack voltage on a general USB-C lead. Reserve a dedicated compatible power adapter if required. This CAD does not implement a verified circuit.

Low left slots feed a 40 × 40 × 10 downdraft fan over a 20 mm sink, with higher right outlets. Three recessed 40 × 3.2 mm slots per side rise about 4.6 mm through the internal baffles. Clear powder from both ends. Check the fan pressure curve and the nominal 1.55 mm minimum air gap under the logo recess. Arrows are illustrative. Test wind-driven rain, case porosity, RF, noise and two-hour sun exposure under recording load. Log CPU against 80 °C and battery against the chosen cell limits. Test charging separately.

## Check before ordering

Dimensions at the top of case.py are provisional. Measure the wrapped flat pack including its BMS and tabs, 40 × 30 × 8 charger, panel seal, fuse, LED switch terminals, 100 × 72 PCB, actual I/O, cooler retention, camera PCB, lens pupils, holes and flex orientation. The pack solid is a rounded clearance envelope. Welds, insulation, balance harness, sensor, service disconnect, connector internals, thread profiles and attachment adhesives are simplified or omitted. Confirm bend radii, service slack, tray extraction and assembly order physically.

Run in this directory on Linux with Python 3.12 and DejaVu Sans Bold. Adjust related hardpoints and passages when changing components.

```sh
python -m pip install cadquery==2.7.0 svgpathtools shapely trimesh embreex scipy pillow
python case.py --mesh --verify
python orient.py /tmp/hauk-print 32.5
OPENBLAS_NUM_THREADS=1 python render.py 1800
```

[Nominal pair volumes](overlaps.csv) are in mm³. The exploded view separates groups for identification. The section cuts the roof and front away to show airflow.

## Reference build checks

| Check | CAD result |
|---|---|
| Overall including projections | 176 × 166.07 × 74.85 mm. Only 0.15 mm nominal height margin. |
| Balance | About 940 g with the original solid material assumptions. Estimated centre at (−1.39, 0.62, 30.83) mm. Mount at (−1.4, 0.6) mm in plan. |
| Tripod | 6.25 mm useful engagement with 7 mm stud projection. Seat lowered 1.25 mm and button projection reduced to 1 mm to preserve height. |
| Fit | Zero collisions across 8,128 pairs. Minimum print-to-print distance 0.60 mm across all 15 pairs. |
| Service | 113 mm withdrawal sweep clear after moving the harness aside. XT30 housings can separate 16 mm. Door, shell, carrier, camera and board screwdriver gauges clear in assembly order. |
| Rear | Cap, trim, door and breather within the rear shell plane. |
| Optics | 140° combined horizontal view with 10° overlap. Zero blocked rays out of 53,375 per eye. Window corner margin 2.06 mm. |
| Vent geometry | Six sloped ducts clear. Horizontal centre rays blocked. |
| FDM | 2.3 mm shell, 1.2 mm tray bed, 1.15 mm roof under seal groove, 0.8 mm boss cap and door edge webs. Named feature checks only. |
| Exports | Six watertight STL meshes. STEP reopened with 129 valid solids and aggregate volume within 0.01%. |

Mass assumes solid prints at 1.01 g/cm³, a 300 g pack, 57 g sink and 20 g fan. Replace with slicer estimates and weigh the assembled unit. The boss roof is thin. Use a depth stop and never drive a stud through it towards the battery. Before overhead use, test pull-out, torque and sustained rocking on a printed keel with a dummy load and independent safety tether. Check all dimensions after slicing and printing. No physical print, hand access, weather, electrical or thermal tests have been performed.
