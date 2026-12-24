# Airflow and heat results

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

## If the fan stops

The shape before this one reached 171 C at the chip and 92 C at the battery in a simulated 40 C day with the fan stopped. That run had not settled and is only a warning, and it was not repeated for the new shape. The rule stays: **a stopped fan in the sun is unsafe for the battery.** The camera must watch its temperatures and shut itself down. The battery has its own 60 C cut-off in the design. The fan has two wires, so it has no speed signal: use the chip temperature, or sense the fan current.

## What this means

- With the fan running, chip and battery stay inside their limits, also at 45 C outside.
- If the real camera runs hotter than this, the next step is a taller heatsink: there are 6 mm free above the 8 mm one.
- The lid reaches 61 C in full sun at 40 C outside. That is under the 77 C limit for a 1 to 10 s touch on plastic, but over the 48 C limit for holding it (UL brief on IEC 62368-1, 2010; check the current edition). Most of that is the sun.
- Do not charge the battery in the case while it is hot: 45 C is the charging limit.
