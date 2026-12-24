# Airflow and heat results

**24 Dec 2026: these numbers are for the case before USB-C charging.** That one was 8 mm shorter and had fewer cross walls in the air slits. The simulation was not run again.

Shape of 24 Dec 2026: no openings in the sides, air in through covered slits under the bottom edge at both back corners, one fan behind V-shaped slats, no SSD.

Simulated with OpenFOAM 1912, not measured. All loads, materials and outside cooling are assumed. Limits used: chip slows at 85 C, battery 60 C discharging and 45 C charging.

![Heat](../images/heat.png)

## Before and after (`heat.py`, hottest point, C)

40 C outside, strong sun, white lid, 16.6 W (both cameras recording in 4K and streaming, assumed). Each shape runs at the air flow its fan can really move.

|Shape|Flow|Chip|SSD|Battery|Wi-Fi|Cameras|Lid|
|---|---:|---:|---:|---:|---:|---:|---:|
|Before: slots in both sides|5.7 CFM|71|67|48|69|51|59|
|A round hole under the battery instead of slits (dropped)|4.5 CFM|66|63|45|68|54|61|
|Closed sides, covered slits, with SSD|4.5 CFM|65|63|48|70|54|61|
|**Now: the same without the SSD, at the flow the slats really leave**|**4.2 CFM**|**65**|-|**48**|**69**|**54**|**62**|

- The chip is 6 C and the SSD 4 C cooler with **less** air, because the air now has to cross the heatsink. Before, much of it went past. The battery is about the same, the Wi-Fi card 1 C warmer, the cameras and the lid 2 to 3 C warmer.
- The round hole cooled the battery 3 C better, but it looked like a second fan and showed the inside.
- The bend above each slit is too narrow for this model's grid, so here the air starts at its top. The run below has the real bend.
- At another outside temperature, move every number by the same amount: 45 C outside adds 5. The model is linear, and the runs of the shape before this one showed the same.
- Heat in and out agree within 5%.

## The 5 V fan of the first build (24 Dec 2026)

Since 24 Dec 2026 the prototype uses a waterproof fan straight on the battery (third round below). Before that it was planned with a Noctua NF-A6x15 5V, so that no 12 V converter is needed. It pushes less than the Sunon. Its flow in this case is **estimated** at 3.4 CFM from the maker's two end points ([13.8 CFM free, 2.43 mm H2O blocked](https://noctua.at/en/nf-a6x15-5v-pwm/specification), PWM version of the same fan) and the 28 Pa at 4.2 CFM below. `heat.py --cfm 3.4 --watts 16.6 --sun`, 40 C outside:

|Fan|Flow|Chip|Battery|Wi-Fi|
|---|---:|---:|---:|---:|
|Sunon 12 V|4.2 CFM|65|48|69|
|**Noctua 5 V**|**3.4 CFM**|**69**|**49**|**71**|

Limits: chip 85, battery 60 while running. Heat in and out agree within 10% in this run.

## Air

- Fan: Sunon GF60151B6 on the maker's own [curve](https://www.sunonusa.com/wp-content/uploads/2026/01/GF60151B6-1E00U-AE9-D06080140G-01-1.pdf): 28 Pa at 5 CFM, 25 Pa at 6 CFM. Earlier versions of this page used a straight line between its two end points, which gave a little too much flow.
- With the real slits, bends and slats in (`air.py`, 1.2 million cells) the fan has to pull 28 Pa at 4.2 CFM. The slats alone cost 10 Pa of that. The fan gives about 31 Pa there, so 4.2 CFM is what the temperatures above now use. The slats have since been made thinner, which should cost less; that is not simulated.
- The left and right slits share the air evenly, 49 to 51.
- **Warm air coming back in through the slits:** 0% on the left, 0.2% on the right, in still air. Calculated by marking the exhaust air and following it (`scalarTransportFoam` on the finished flow). Wind was not simulated.

## Tried and dropped

|Change|Chip|Why not|
|---|---:|---|
|Foam block over the heatsink, so all air goes between its fins|63 at 5.7 CFM|Needs 80 Pa. The fan cannot do that|
|Extra opening in the floor behind the board|64 at 5.7 CFM|5.0 instead of 4.6 CFM, chip no cooler, one more hole|
|Extra slot under the nose, 10 mm|69 at 5.7 CFM|Cooler cameras, but the air skips the chip|

## Other layouts and openings (24 Dec 2026, second round)

With the real slats and bends in, the case asks 21 Pa at 3.4 CFM (cover 6, slits about 5, over the heatsink about 6, round the board edge about 2). With the estimated curve of the 5 V Noctua that gives about 3.2 CFM: chip 70 C, battery 50 C. All rows: 40 C outside, strong sun, 16.6 W.

|Tried|Flow|Chip|Battery|Result|
|---|---:|---:|---:|---|
|**The case as it is**|**3.2**|**70**|**50**|**kept**|
|Fan blows in, warm air out of the slits (`--reverse`)|3.4|68|58|against 69 and 49 at the same flow: battery too close to its 60 C cut-out, and it would suck spray in|
|Fan 16 mm further forward|3.2|70|50|no change|
|Board turned over, air in at the front edge|3.2|86|48|the air passes beside the fins|
|Board turned over the other way|3.2|82|53|same|
|Board turned over, air in at the front and back|3.2|94|50|same|
|3 mm less space above the heatsink|3.2|67|51|needs 8 Pa more, so the flow drops again|
|Slits 5.2 instead of 4.5 mm wide|3.4|-|-|14.7 instead of 14.8 Pa: no gain|
|Fan cover with one slope and wider gaps|3.4|-|-|2.5 instead of 6.1 Pa, about 1 C on the chip, but 72 instead of 1 of 30,000 drops from below get in|

The turned-over boards were quick models with simple added walls, not finished designs. Heat in and out agree within 9 to 17%.

## Cooler without opening the case (24 Dec 2026, third round)

Same case, slits and zigzag cover. 40 C outside, strong sun, 16.6 W. Fan flow worked out from straight-line fan curves, not measured.

|Tried|Flow|Chip|Battery|
|---|---:|---:|---:|
|As it is|3.2|70|50|
|2 mm foam under the lid|3.2|68|50|
|Heatsink fins carried up to 2 mm under the lid|3.2|65|50|
|The same, with the lower flow they cause|2.9|67|51|
|Waterproof fan, battery full (16.8 V)|3.7|68|49|
|Waterproof fan, battery at 14.4 V|3.1|about 70|about 50|
|Waterproof fan, battery nearly empty (11 V)|2.4|74|52|

Waterproof fan: NMB 06015VE-24P-CT-00, IP68/IP69K, 60 x 60 x 15, same holes, 10 to 27.6 V, 67.7 Pa and 19.4 CFM at 24 V ([data sheet](https://nmbtc.com/wp-content/uploads/parts/documents/06015VE%20data%20sheet.pdf)). It would run straight on the battery after the button. Speed taken as proportional to the voltage. No taller heatsink that fits this board was found.

## Guide pieces and a faster fan (24 Dec 2026, fourth round)

Above the chip about two thirds of the air passes over the fins, not between them. Printed bars under the lid push it down, but the fan then moves less air. Same conditions as above. "Same flow" is simulated at 3.2 CFM; the last column is worked out for the waterproof fan at 14.4 V with the flow it still reaches.

|Tried|Chip, same flow|Suction inside|Chip with the real flow|
|---|---:|---:|---:|
|No guide|69.6|11.0 Pa|about 70|
|One bar, 4 mm, across the fins, 6 mm behind the chip|67.9|14.6 Pa|about 70|
|Two bars|67.3|18.0 Pa|about 70|
|Block above the chip, 36 mm long|66.8|20.1 Pa|about 70|

Waterproof fan at its full speed (5.2 CFM, needs a converter board): chip 64, battery 47. It is then 36.5 dB by the data sheet, next to the microphone.

## If the fan stops

The shape before this one reached 171 C at the chip and 92 C at the battery in a simulated 40 C day with the fan stopped. That run had not settled and is only a warning, and it was not repeated for the new shape. The rule stays: **a stopped fan in the sun is unsafe for the battery.** The camera must watch its temperatures and shut itself down. The battery has its own 60 C cut-off in the design. The fan has two wires, so it has no speed signal: use the chip temperature, or sense the fan current.

## What this means

- With the fan running, chip and battery stay inside their limits, also at 45 C outside.
- If the real camera runs hotter than this, the next step is a taller heatsink: there are 6 mm free above the 8 mm one.
- The lid reaches 61 C in full sun at 40 C outside. That is under the 77 C limit for a 1 to 10 s touch on plastic, but over the 48 C limit for holding it (UL brief on IEC 62368-1, 2010; check the current edition). Most of that is the sun.
- Do not charge the battery in the case while it is hot: 45 C is the charging limit.
