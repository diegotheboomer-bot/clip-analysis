# HAUK V6 / Integrated battery

A fit prototype with a rear charging cap and a separate underside battery hatch. The two camera axes remain ±32.5° with 64 mm between window centres. The revised shell is 176 × 168 × 72 mm nominal. The table below includes the projections.

![Camera](renders/front.png)

[STEP](HaukSix.step) · [STLs](stl/) · [Rear](renders/rear.png) · [Side](renders/side.png) · [Bottom](renders/bottom.png) · [Exploded](renders/exploded.png) · [Cooling section](renders/cutaway.png)

## Build

Order one each of Crown, Keel, Hatch, CarrierL and CarrierR. Use service-standard fine SLS or MJF PA12, 1:1 mm. Start with 0.1 mm layers, depowder through open faces, holes and vent slots, then blast and seal against water and UV. Check tolerances, creep and insert retention on coupons. Mask the seats and gasket lands. Finish the raised visor and surrounds in matte black. Apply orange #f28c28 to rings and flexible seam trim. Fill the recessed hawk dark.

1. Fit brass inserts. Seal each 25 × 2 clear disc into its seat **from inside** against the built-in lip. Keep sealant outside the clear area. Seal the button, cap and rear USB-C bulkhead. Secure the microphone on its shelf behind the acoustic membrane.
2. On the bench use four M2 × 5 screws per camera. Insert each loaded carrier from below, move the lens into place, then secure the feet with two M2 × 8 screws from below. Route the flexes before fitting the ROCK. Each 150 mm flex allows 145 mm of folds and 5 mm of ends, nominal 4 mm bend radius.
3. Secure the IP2368 and fuse holder on their lands. Fit the heatsink, thermal interface and fan on the board, connect the leads and install the ROCK on four M2.5 × 8 screws from below. Allow strain relief and detachable connections at the split.
4. Secure the balancing BMS beside the cell bay and seal the lead gland. Fit a hydrophobic rear pressure equalization membrane. Close the main joint with 2.75 mm wide closed-cell foam compressed to 0.8 mm and eight M3 × 12 screws. Seal screw heads.
5. Mount the independent hatch with its perimeter seal and six M3 × 10 screws. Install the radial silicone wiper in the central clearance hole. The wiper seals the hub and must not act as a bearing. The tripod foot and thread belong to the separate [keel crossbar](KeelBridge.step).
6. Machine the crossbar and hub together from 7075-T6 aluminium. The CAD shows nominal thread diameter. Specify a tapped 1/4-20 UNC through hole, 7 mm hub height and four 90° countersinks. Use four flush M3 × 8 screws in separate keel inserts. The load passes from the foot through the bar into four raised seats on the keel. Maintain the hard gap to the hatch. Remove the bar before the hatch or case screws. Service the pack off the pole.

The hub enters the valley between the two middle cylindrical cells. Check actual insulation, straps and stud projection before fitting the pack. A flat-bottom cassette or a longer stud can foul the pack. Validate the insert and boss loads, deflection, shock, creep, torsion and pole wind loads with the intended plate and a separate safety tether before overhead use.

## Power and weather

The capped socket feeds the IP2368 charger and protected battery. Charge with the cap open in dry conditions. Keep the main joint shut. Fit a board configured for this exact 4S chemistry, pack-level protection and cell temperature sensing with charge inhibit at the cell maker's limit (about 45 °C assumed). The vent is for pressure equalization only. The divider and pads limit heat transfer. They do not prove cell temperatures are safe.

The positive routing envelope runs from protected pack through the 19 mm latching LED switch, then fuse holder to the ROCK plug. The negative returns to the BMS. Leads assume 2.7 mm insulated OD for 16–18 AWG. Specify source-side overcurrent protection for the run upstream of the switch as well. Verify DC interrupt rating, inrush, LED supply and shutdown. Confirm the exact ROCK revision's fixed-input and CC requirements before energizing. Never expose raw pack voltage on a general USB-C lead. Reserve a dedicated compatible power adapter if required. This CAD does not implement a verified circuit.

Low left slots feed a 40 × 40 × 7 downdraft fan over a 20 mm sink, with higher right outlets. Three recessed 40 × 3.2 mm slots per side rise about 4.6 mm through the internal baffles. Clear powder from both ends. Check the thinner fan’s pressure curve and the nominal 3.45 mm minimum air gap under the logo recess. Arrows are illustrative. Test wind-driven rain, case porosity, RF, noise and two-hour sun exposure under recording load. Log CPU against 80 °C and battery against the chosen cell limits. Test charging separately.

## Check before ordering

Dimensions at the top of case.py are provisional. Measure the wrapped 84 × 70 × 21 pack including tabs, 50 × 20 × 5 BMS, 40 × 30 × 8 charger, panel seal, fuse, LED switch terminals, 100 × 72 PCB, actual I/O, cooler retention, camera PCB, lens pupils, holes and flex orientation. The cell shapes represent an assembled pack. Welds, insulation, balance harness, sensor, service disconnect, connector internals, thread profiles and attachment adhesives are simplified or omitted. Confirm bend radii, service slack, tray extraction and assembly order physically.

Run in this directory on Linux with Python 3.12 and DejaVu Sans Bold. Adjust related hardpoints and passages when changing components.

```sh
python -m pip install cadquery==2.7.0 svgpathtools shapely trimesh embreex scipy pillow
python case.py --mesh --verify
OPENBLAS_NUM_THREADS=1 python render.py 1800
```

[Nominal pair volumes](overlaps.csv) are in mm³. The exploded view separates groups for identification. The section cuts the roof and front away to show airflow.

## Reference build results

| Envelope | Previous V6 | Battery V6 | Bounding volume saved |
|---|---|---|---|
| Nominal housing | 198 × 168 × 91 | 176 × 168 × 72 | 29.7% |
| Complete assembly | 210 × 170.1 × 93.5 | 176 × 170.1 × 74.9 | 32.8% |

The previous full dimensions come from commit c98c06d STEP. Mass estimate 921 g versus 833 g previously. Assumes 280 g for cells, 57 g sink, 1.01 g/cm³ PA12 and approximate hardware masses. The centre projects 1.6 mm from the mount with these assumptions. Rebalance after weighing. The 7 mm stud assumption gives 6.25 mm usable thread after the pad and lead-in.

- 9,180 pairs, zero modeled common volume. Rectangular cell withdrawal sweep clear with crossbar, hatch, wiper and lower pads removed.
- Five watertight STLs and 137 valid solids on STEP reread. Aggregate volume agreed within 0.01%.
- Straight driver gauges cleared four crossbar screws, eight body screws, six hatch screws, four carrier feet, eight camera screws on the bench and four board screws with the lower case off.
- 53,375 sampled rays per lens cleared the printed parts. With 75° rectilinear horizontal field and 16:9 sensor the predicted field is 140° with 10° overlap and 2.06 mm corner margin. Confirm on real lenses.

The 140 mm span crossbar has a 0.45 mm hard gap over the hatch. A simple beam calculation with a central 9.03 N reaction, simple supports, net width 19.65 mm, thickness 2.65 mm and assumed 71.7 GPa modulus gives 13.7 MPa bending stress and 0.236 mm deflection. Only about 0.21 mm nominal clearance remains at 1g. This excludes tolerances, wiper friction, keel and insert compliance, fastener preload and dynamic forces. Check the assembled gap under load. The complete height has only 0.1 mm nominal margin. All six ducts passed a sloped 1.9 mm diameter clearance check and blocked horizontal centre rays. This does not establish a rain rating or cooling performance.
