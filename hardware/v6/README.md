# HAUK V6 / Integrated battery

FDM fit prototype. The flush rear door follows the shell, with screws under two removable rubber strips. A recessed cap protects the USB-C socket. The solid keel carries the bonded quick-release plate load separately from the sliding flat pack. The two camera axes remain ±32.5° with 64 mm between window centres. The shell is 72 mm tall. The table below includes the projections.

![Camera](renders/front.png)

[STEP](HaukSix.step) · [STLs](stl/) · [Battery swap](renders/service.png) · [Rear](renders/rear.png) · [Side](renders/side.png) · [Bottom](renders/bottom.png) · [Exploded](renders/exploded.png) · [Cooling section](renders/cutaway.png)

## Cable fit before printing

[Printable fit sheet](fit-sheet.pdf) · Use A4 at 100% and check the 100 mm scale. It covers the reference dimensions only.

**Measure your hardware first.** The 40 × 12 × 7 mm straight overmould and 20 mm tail are design requirements. Other dimensions and socket coordinates are unverified. In particular the board power mouth is assumed at (51, −17, 41) mm in assembly coordinates. It moved from the earlier placeholder at (50, 8, 40). Check the board connector drawing, port orientation and header positions before relying on this layout. A bare straight exit to the right needs 60 mm and has at most 37 mm to the outside of the case.

Use the direct elbow in the supplied assembly. For the straight cable, use a compatible **right-angle adapter** with the outlet facing the rear. Verify current rating, polarity and USB-C signalling. Run `python case.py --adapter --mesh --verify` in a separate build copy to export that configuration. Both use the same prints. Connect plugs before lowering the electronics into place.

All measurements below are in mm. Tail space is the checked free length behind the housing for its own cable. It excludes unrelated parts. The gauges are construction geometry, omitted from the STEP. The last column is the nearest nominal distance from the rigid connector to printed plastic, before print tolerances. It does not measure finger clearance or distance to other electronics.

| Connection | Modelled body | Tail or bend space | To print |
|---|---|---|---|
| ROCK power, direct elbow | 19 × 12 × 8 | 20 toward rear | 0.8 |
| ROCK power, adapter outlet | same elbow plus 40 × 12 × 7 | 20 after straight plug | 0.7 |
| IP2368 USB-C | 40 × 12 × 7 | 20 toward rear | 0.7 |
| Panel link | Ø14 × 15 socket and 40 × 12 × 7 plug | 20 forward, clock plug vertically for 2.5 mm sink clearance | 5.3 |
| Microphone USB-C | 40 × 12 × 7 | 20 to right | 1.0 |
| Mic board header | 10 × 6 × 6 | 8 above | 3.75 |
| XT30 | mated pair 30 × 9 × 11 | 14 per end, 16 total unplug movement after door removal | 2.61 |
| Fan header | 7 × 5 × 6 | 10 above | 3.75 |
| Both camera flexes | camera 13 × 2 × 3, board 13 × 4 × 2 | 4 mm radius, 4 mm board approach, 145 routed plus 5 for ends | 1.6 camera, 4.75 board |

The IP2368 stands on edge. Route the charger and power leads in the two pairs of open guides under the roof, with 13.4 mm between walls. Reserve the Ø22 × 6 space above the right side of the board at (42, 24, 62) for a spare loop of thin wire. Keep it tied away from the fan. Do not force a stiff USB lead into that loop. The model uses a 3.6 mm USB jacket and simplified paths. Tail length is not a guaranteed minimum bend radius. Confirm the moulded boots, cable lengths, twists into the yawed flex sockets, bend limits and plug insertion sequence on the bench. Adjust USB_BODY, USB_BEND, BOARD_90, BOARD_PORT and other parameters in case.py and reroute leads when changing hardware.

## Replaceable windows

![Section through the right camera](renders/window.png)

Use two flat optical polycarbonate squares, each **30 × 30 × 1.5 mm**. Cut two soft face rings (29.3 OD, 26.3 ID, 0.8 compressed thickness) and two 30 × 30 × 0.6 shim frames with a centred Ø22.6 opening. These and the compliant bottom stops are separate cut parts. No adhesive on the glazing. The printed Crown has two walls per lens, a blind upper stop and a 31.2 mm wide internal slot with 2.1 mm stack depth. Keep support out of these slots. Test the fit on a sample and deburr before loading.

1. With the halves separated, place the soft ring in the circular seat behind the outer lip. Choose its free thickness from the seal supplier’s compression curve. Test compression and flatness on the print.
2. Slide the square up from the inside split face until seated. Push it gently towards the gasket and slide the shim behind it from the same opening. Use a smooth, chamfered leading edge. Do not force a bowed window.
3. Seat the two 19 × 2 × 2.9 compliant stops over the Keel lands. Closing the Keel captures the inserts. The main perimeter gasket runs outside the loading mouths.
4. To replace, remove the battery and open the main seal. Remove the stops. Pull each shim down first with fine tweezers, then slide the window down. Inspect both seals and leak-test the empty shell before refitting electronics. No camera removal is required by the CAD sweep.

## Before printing the Keel

**Provisional Arca-Swiss plate size 50 × 38 × 10 mm.** Measure the actual flat bonding footprint and thickness. Edit `PLATE` near the top of case.py in left-right, front-back, thickness order, then regenerate and check the files below. The plate is a rectangular fit gauge only. The supplied STEP and STLs exclude the purchased plate and adhesive. Confirm clamp travel, jaw clearance, flatness and surface compatibility with the actual hardware.

The flat pocket is 52 × 40 mm with 1 mm clearance per edge. It sits 0.5 mm below the underside and has five 45 × 1.2 mm glue grooves cut another 0.3 mm deep. Solid floor thickness is 4.3 mm at the lands and 4.0 mm at groove roots. The mount has no bore or insert.

## Elegoo Centauri Carbon 2 · ASA

256 × 256 × 256 mm build volume, 0.4 mm nozzle. Print all six pieces individually at 1:1 in mm. Keep each whole. The assembly STLs use +Y rear and +Z up. Run orient.py below for bed-oriented copies. Centre those in the slicer without auto-rotation. The table includes a 10 mm brim on every edge, with height unchanged. Check generated supports, purge zones and printer exclusions in the slicer.

Start with the printer's ASA profile, enclosure and suitable ventilation. Try 0.20 mm layers, 0.40 mm lines and four perimeters. **Set a 100% infill modifier through the entire floor under the pad plus a 3 mm border**, at least 58 × 46 mm across and 4.8 mm deep for this build. The pad is vertical in the oriented Keel. Verify continuous solid toolpaths in layer preview. Also reinforce screw towers locally. Check shrinkage on a coupon and inspect small details and insert bores before committing to a full print.

| STL | Brim included X × Y × height (mm) | Orientation and supports |
|---|---|---|
| Crown | 196 × 186.07 × 40.8 | Roof down. Support visor, carrier rails, microphone ledge and overhanging seats locally. Keep ducts, bores, window slots and cable channels clear. |
| Keel | 196 × 50.6 × 163.14 | Nose down, rear opening up. Use cradle supports under both sloped nose faces and seam overhangs. Support the tunnel start through the open electronics side. Block support inside the tunnel and on the vertical glue face. |
| Cassette | 112 × 108.2 × 13.1 | Runners down. Bridge the handle lip or support just the lip. |
| Door | 130 × 47.6 × 7.2 | Gasket face down. No internal supports. Check flatness after cooling. |
| CarrierL | 53 × 53.5 × 12.65 | PCB face down after removing yaw. Support projecting feet locally. |
| CarrierR | 53 × 53.5 × 12.65 | PCB face down with opposite yaw. Support feet and keep bores clear. |

Remove support, deburr and check for warp. Seal porous surfaces without building up the fits. Mask the seats and gasket lands. Finish the raised visor, aperture walls and surrounds in matte black. Apply orange #f28c28 to rings and flexible seam trim. Fill the recessed hawk dark. Rubber strips, cap, gaskets, pads and membranes are separate soft goods, not rigid prints.

## Assembly

1. Fit brass inserts. Fit the window stacks as above. Seal the button, cap and rear USB-C bulkhead. Secure the microphone on its shelf behind the acoustic membrane.
2. On the bench use four M2 × 5 screws per camera. Insert each loaded carrier from below, move the lens into place, then secure the feet with two M2 × 8 screws and 0.6 mm sealing spacers from below. Route the flexes before fitting the ROCK. Each 150 mm flex allows 145 mm of folds and 5 mm of ends, nominal 4 mm bend radius.
3. Secure the IP2368 and fuse holder on their lands. Fit the heatsink, thermal interface and fan on the board, connect the leads and install the ROCK on four M2.5 × 8 screws from below. Allow strain relief and detachable connections at the split.
4. Fix the insulated distribution junction beside the bay, feed the case-side XT30 harness through the left gland and seal it. Close the independent main joint with 2.75 mm wide closed-cell foam compressed to 0.8 mm and eight M3 × 12 screws. Seal screw heads.
5. Dry-fit the plate and test balance with the actual battery and a dummy load. Keep paint and sealant off the bond area. Use a structural adhesive rated for ASA and the actual plate finish. Follow the supplier's surface preparation, bond thickness and cure instructions. Avoid squeeze-out into the clamp.
6. Bond a hydrophobic pressure membrane in the door recess. Apply the continuous frame gasket (0.8 mm compressed) and two elastomer stops against the tray rear rail. Tighten four **M3 × 10** low-profile screws evenly. Head envelope Ø5.5 × 1.6 mm. Check depth before tightening. Cover with removable rubber strips cut to the DoorTrim shapes, with peelable adhesive on the lands. Hold the 0.6 mm main gap with compression stops or insert shoulders.

## Battery swap

Shut down, unplug the charger, bring the camera down and dry it. Peel the two strips, undo four screws and remove the door. Hold both XT30 housings and separate them sideways. Park the case half outside the tray path. Pull the tray back by its handle, allowing 113 mm travel plus hand clearance. Leave the main joint and bonded plate untouched. Slide the replacement along the runners, reconnect and tuck the wires above the handle clear of the seal. Inspect and refit the gasket, door and strips.

Use a protected flat 4S1P 21700 pack with four adjacent cells, integrated balancing BMS and a short XT30 pigtail. The assumed **86 × 76 × 22 mm** envelope includes insulation, tabs and protection. Flat packs vary. Measure yours before printing. No centre gap in the pack is needed. The slot is only in the tray. Use compliant runner tape under the tray to maintain the modelled 0.6 mm running gap and restrain the pack with insulating pads. Check retention upside down with a dummy pack.

The XT30 pair is a 30 × 9 × 11 mm fit envelope. Allow flexible strain relief and verify reach, polarity, unplugging and re-stowage with real leads. Use shrouded contacts on the live pack. A two-pin XT30 does not carry balance or temperature signals. Use a compatible internally protected pack with independent temperature cut-off. Never charge bare cells through this interface.

## Power and weather

The capped socket feeds the IP2368 charger and protected battery. Charge with the cap open in dry conditions. Keep the main joint shut. Fit a board configured for this exact 4S chemistry, pack-level protection and cell temperature sensing with charge inhibit at the cell maker's limit (about 45 °C assumed). The vent is for pressure equalization only. The divider and pads limit heat transfer. They do not prove cell temperatures are safe.

The mic uses a USB-C lead to a provisional internal header. The charger uses soldered battery leads. Check both boards actually support those connections. The flex models reserve the connector bodies and central folds. End tabs and the transition from the angled camera boards are simplified. Verify those by hand.

The positive routing envelope runs from protected pack through the 19 mm latching LED switch, then fuse holder to the ROCK plug. The negative returns via the distribution junction. Leads assume 2.7 mm insulated OD for 16–18 AWG. Specify source-side overcurrent protection for the run upstream of the switch as well. Verify DC interrupt rating, inrush, LED supply and shutdown. Confirm the exact ROCK revision's fixed-input and CC requirements before energizing. Never expose raw pack voltage on a general USB-C lead. Reserve a dedicated compatible power adapter if required. This CAD does not implement a verified circuit.

Low left slots feed a 40 × 40 × 10 downdraft fan over a 20 mm sink, with higher right outlets. Three recessed 40 × 3.2 mm slots per side rise about 4.6 mm through the internal baffles. Remove support debris from both ends. Check the fan pressure curve and the nominal 1.55 mm minimum air gap under the logo recess. Arrows are illustrative. Test wind-driven rain, case porosity, RF, noise and two-hour sun exposure under recording load. Log CPU against 80 °C and battery against the chosen cell limits. Test charging separately.

## Check before ordering

Dimensions at the top of case.py are provisional. Measure the wrapped flat pack including its BMS and tabs, 40 × 30 × 8 charger, panel seal, fuse, LED switch terminals, 100 × 72 PCB, actual I/O, cooler retention, camera PCB, lens pupils, holes and flex orientation. The pack solid is a rounded clearance envelope. Welds, insulation, balance harness, sensor, service disconnect, connector internals, thread profiles and attachment adhesives are simplified or omitted. Confirm bend radii, service slack, tray extraction and assembly order physically.

Run in this directory on Linux with Python 3.12 and DejaVu Sans Bold. Adjust related hardpoints and passages when changing components.

```sh
python -m pip install cadquery==2.7.0 svgpathtools shapely trimesh embreex scipy pillow networkx
python case.py --mesh --verify
python orient.py /tmp/hauk-print 32.5
OPENBLAS_NUM_THREADS=1 python render.py 1800
```

[Nominal pair volumes](overlaps.csv) are in mm³. The exploded view separates groups for identification. The section cuts the roof and front away to show airflow.

## Reference build checks

| Check | CAD result |
|---|---|
| Overall including projections | 176 × 166.07 × 73 mm without plate. The 10 mm gauge adds 9.5 mm before adhesive. |
| Balance | About 961 g excluding plate with the original solid material assumptions. Estimated centre at (−1.51, 0.30, 31.56) mm. Mount at (−1.5, 0.4) mm in plan. |
| Bond pad | Rectangular gauge clear of enclosure and driver paths. Estimated balance offset 0.10 mm. No allowance for actual clamp geometry. |
| Fit | Zero collisions across 9,453 pairs with the elbow and 9,591 with the adapter. Minimum print-to-print distance 0.60 mm across all 15 pairs. |
| Service | 113 mm withdrawal sweep clear after moving the harness aside. XT30 housings can separate 16 mm. Door, shell, carrier, camera and board screwdriver gauges clear in assembly order. |
| Rear | Cap, trim, door and breather within the rear shell plane. |
| Optics | 140° combined horizontal view with 10° overlap. Zero blocked rays out of 53,375 per eye. Window corner margin 0.88 mm. |
| Vent geometry | Six sloped ducts clear. Horizontal centre rays blocked. |
| FDM | 2.3 mm shell, 1.2 mm tray bed, 1.15 mm roof under seal groove, 0.8 mm door edge webs. Named feature checks only. |
| Exports | Six watertight STL meshes. STEP reopened with 139 valid solids and aggregate volume within 0.01%. |

Mass assumes solid prints at 1.01 g/cm³, a 300 g pack, 57 g sink and 20 g fan. Replace with slicer estimates and weigh the assembled unit. Before overhead use, independently tether the camera to the pole and qualify the bond and print with dummy loads. Test peel, twist, vibration, heat, water exposure and sustained loading. Never rely solely on glue above people. No physical print, bond strength, weather, electrical or thermal tests have been performed.
