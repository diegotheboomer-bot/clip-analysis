# Airflow and heat results

**These results are for the earlier aluminium lid.** The real-parts version (plastic lid, board heatsink) is being run now.

Simulated with OpenFOAM 1912, not measured. All loads, materials and outside cooling are assumed. Limits used: chip slows at 85 C, battery 60 C discharging and 45 C charging.

![Airflow](../images/airflow.png)
![Heat](../images/heat.png)

## Air (`air.py`, 1.11 million cells, real CAD inside and outside, 5 CFM)

|Shape|Suction at 5 CFM|Real fan flow, no mesh|With mesh allowance|
|---|---:|---:|---:|
|First slim shape: 11 mm slot in front of the board, rain wall 41.5 mm|31.7 Pa|5.2 CFM|4.3 CFM|
|**Final: nose open, rain wall 40 mm**|**15.4 Pa**|**7.0 CFM**|**5.9 CFM**|

- Fan: Sunon GF60151B6. Flow comes from a straight line between its catalogue free flow and maximum pressure. The mesh is not modelled; 50% more resistance is assumed for it.
- Left intake 2.1 CFM, right 2.5 CFM at the measuring plane. The rest of the 5 CFM is not accounted for there.
- No exhaust was drawn back in. Still air, nothing below the case. A tripod head or wind can change this.

## Temperatures (`heat.py`, hottest point, C, white lid, strong sun)

|Case|Outside|Chip|SSD|Battery|Lid|
|---|---:|---:|---:|---:|---:|
|**5.9 CFM, 16.6 W**|40|**73**|64|**48**|59|
|5.9 CFM, 16.6 W, finer mesh|40|71|62|49|57|
|5.9 CFM, 12.1 W|40|67|59|46|56|
|5.9 CFM, 16.6 W|45|79|69|53|64|
|**Fan stopped, 12.1 W**|40|**119**|118|**84**|98|

The finer mesh agrees within 3 C on these parts. Heat in and out agree within 1.6%. Heat radiated between inside parts is left out, which matters most with the fan stopped.

## What this means

- With the fan running, chip and battery stay inside their limits, also at 45 C outside.
- **A stopped fan in the sun is unsafe for the battery.** The camera must watch the fan speed and the temperatures and shut itself down. The battery also needs its own temperature cut-off. The B6 fan has two wires in the listing found, so it has no speed signal: sense its current or use a version with a signal wire.
- In strong sun the lid takes in about 4 W more than it gives off. The fan does the cooling. At 59 C the lid is under the 60 C limit for a 1 to 10 s touch on metal, but far above the 48 C limit for holding (UL brief on IEC 62368-1, 2010; check the current edition).
- Do not charge the battery in the case while it is hot: 45 C is the charging limit.
