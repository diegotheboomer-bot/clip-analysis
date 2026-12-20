# HAUK V6 / Integrated battery

A fit prototype with a rear charging cap and a rear battery cassette and a one-piece printed keel. The two camera axes remain ±32.5° with 64 mm between window centres. The revised shell is 176 × 168 × 72 mm nominal. The table below includes the projections.

![Camera](renders/front.png)

[STEP](HaukSix.step) · [STLs](stl/) · [Battery swap](renders/service.png) · [Rear](renders/rear.png) · [Side](renders/side.png) · [Bottom](renders/bottom.png) · [Exploded](renders/exploded.png) · [Cooling section](renders/cutaway.png)

## Build

Order one each of Crown, Keel, Cassette, Door, CarrierL and CarrierR. Use service-standard fine SLS or MJF PA12, 1:1 mm. Start with 0.1 mm layers, depowder through open faces, holes and vent slots, then blast and seal against water and UV. Check tolerances, creep and insert retention on coupons. Mask the seats and gasket lands. Finish the raised visor and surrounds in matte black. Apply orange #f28c28 to rings and flexible seam trim. Fill the recessed hawk dark.

1. Fit brass inserts. Seal each 25 × 2 clear disc into its seat **from inside** against the built-in lip. Keep sealant outside the clear area. Seal the button, cap and rear USB-C bulkhead. Secure the microphone on its shelf behind the acoustic membrane.
2. On the bench use four M2 × 5 screws per camera. Insert each loaded carrier from below, move the lens into place, then secure the feet with two M2 × 8 screws and 0.6 mm sealing spacers from below. Route the flexes before fitting the ROCK. Each 150 mm flex allows 145 mm of folds and 5 mm of ends, nominal 4 mm bend radius.
3. Secure the IP2368 and fuse holder on their lands. Fit the heatsink, thermal interface and fan on the board, connect the leads and install the ROCK on four M2.5 × 8 screws from below. Allow strain relief and detachable connections at the split.
4. Secure the balancing BMS beside the cell bay and seal the lead gland. Fit a hydrophobic rear pressure equalization membrane. Close the main joint with 2.75 mm wide closed-cell foam compressed to 0.8 mm and eight M3 × 12 screws. Seal screw heads.
5. Fit a stock 1/4-20 threaded insert directly in the ribbed blind boss. Model dimensions are Ø9.5 × 7.1 mm. Verify hole preparation with the insert supplier and fit a thin rubber foot. Check the stud cannot bottom out. There is no custom metal mount or separate bottom panel.
6. Bond the sealed breather to the rear door. Fit the continuous 0.8 mm compressed frame gasket and the two elastomer stops against the pull handle. Use four M3 × 12 screws in rear inserts, tightening evenly. Fit compression stops or insert shoulders at the main joint to hold the 0.6 mm printed gap. Check all gaps after finishing.

## Battery swap

Shut down, disconnect the charger and support the camera. Undo the four rear screws, lift away the door and gasket, then pull the cassette straight back by its handle. Allow at least 113 mm travel and extra hand clearance. The tripod and main seal stay in place. Slide the replacement in with the keyed contacts first and the open centre channel facing down. Check engagement before closing.

Use a professionally assembled insulated 4S1P cassette with two pairs of cells separated by a 6.4 mm longitudinal gap. The open channel passes over the tripod boss. Keep interconnects and insulation out of this space. The outer cell span is 90.4 mm before wrapping. Check wrap, pads, guide play and cell retention with a dummy pack. Use compliant runners at the support surfaces. The contact block represents the volume reserved for a keyed disconnect. Specify touch-safe power, balance and temperature contacts and safe BMS disconnect sequencing with the pack supplier. The pinout, engagement mechanism and individual signal leads are unresolved.

## Power and weather

The capped socket feeds the IP2368 charger and protected battery. Charge with the cap open in dry conditions. Keep the main joint shut. Fit a board configured for this exact 4S chemistry, pack-level protection and cell temperature sensing with charge inhibit at the cell maker's limit (about 45 °C assumed). The vent is for pressure equalization only. The divider and pads limit heat transfer. They do not prove cell temperatures are safe.

The positive routing envelope runs from protected pack through the 19 mm latching LED switch, then fuse holder to the ROCK plug. The negative returns to the BMS. Leads assume 2.7 mm insulated OD for 16–18 AWG. Specify source-side overcurrent protection for the run upstream of the switch as well. Verify DC interrupt rating, inrush, LED supply and shutdown. Confirm the exact ROCK revision's fixed-input and CC requirements before energizing. Never expose raw pack voltage on a general USB-C lead. Reserve a dedicated compatible power adapter if required. This CAD does not implement a verified circuit.

Low left slots feed a 40 × 40 × 10 downdraft fan over a 20 mm sink, with higher right outlets. Three recessed 40 × 3.2 mm slots per side rise about 4.6 mm through the internal baffles. Clear powder from both ends. Check the fan pressure curve and the nominal 1.7 mm minimum air gap under the logo recess. Arrows are illustrative. Test wind-driven rain, case porosity, RF, noise and two-hour sun exposure under recording load. Log CPU against 80 °C and battery against the chosen cell limits. Test charging separately.

## Check before ordering

Dimensions at the top of case.py are provisional. Measure the wrapped split pack including tabs, 50 × 20 × 5 BMS, 40 × 30 × 8 charger, panel seal, fuse, LED switch terminals, 100 × 72 PCB, actual I/O, cooler retention, camera PCB, lens pupils, holes and flex orientation. The cell shapes represent an assembled pack. Welds, insulation, balance harness, sensor, service disconnect, connector internals, thread profiles and attachment adhesives are simplified or omitted. Confirm bend radii, service slack, tray extraction and assembly order physically.

Run in this directory on Linux with Python 3.12 and DejaVu Sans Bold. Adjust related hardpoints and passages when changing components.

```sh
python -m pip install cadquery==2.7.0 svgpathtools shapely trimesh embreex scipy pillow
python case.py --mesh --verify
OPENBLAS_NUM_THREADS=1 python render.py 1800
```

[Nominal pair volumes](overlaps.csv) are in mm³. The exploded view separates groups for identification. The section cuts the roof and front away to show airflow.

## Reference build checks

| Check | CAD result |
|---|---|
| Overall including projections | 176 × 172.37 × 74.85 mm. Only 0.15 mm nominal height margin. |
| Balance | About 910 g. Estimated centre at (−1.62, −0.41, 30.94) mm. Mount at (−1.6, −0.4) mm in plan. |
| Tripod | 6.25 mm useful engagement with 7 mm stud projection. |
| Fit | Zero collisions across 8,515 pairs. Minimum print-to-print distance 0.60 mm across all 15 pairs. |
| Service | 113 mm withdrawal sweep clear. Door, shell, carrier, camera and board screwdriver gauges clear in assembly order. |
| Optics | 140° combined horizontal view with 10° overlap. Zero blocked rays out of 53,375 per eye. Window corner margin 2.06 mm. |
| Vent geometry | Six sloped ducts clear. Horizontal centre rays blocked. |
| Exports | Six watertight STL meshes. STEP reopened with 132 valid solids and aggregate volume within 0.01%. |

Mass assumes 1.01 g/cm³ PA12, 280 g of cells, a 57 g sink and a 20 g fan. Weigh and rebalance with actual parts. Measure the finished clearances and height. Before mounting overhead, test insert pull-out, torque and sustained rocking loads on the printed keel with a dummy load and independent safety tether. Mesh closure does not establish a rain rating.
