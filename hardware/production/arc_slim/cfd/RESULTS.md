# Airflow and heat results

Real-parts version: plastic lid, FriendlyElec heatsink on the board, cable stand-ins in the air path.

Simulated with OpenFOAM 1912, not measured. All loads, materials and outside cooling are assumed. Limits used: chip slows at 85 C, battery 60 C discharging and 45 C charging.

![Airflow](../images/airflow.png)
![Heat](../images/heat.png)

## Air (`air.py`, 1.13 million cells, real CAD inside and outside, 5 CFM)

|Shape|Suction at 5 CFM|Real fan flow, no mesh|With mesh allowance|
|---|---:|---:|---:|
|First slim shape: 11 mm slot in front of the board, rain wall 41.5 mm|31.7 Pa|5.2 CFM|4.3 CFM|
|Nose open, rain wall 40 mm, aluminium lid|15.4 Pa|7.0 CFM|5.9 CFM|
|**Now: real parts and cables, plastic lid**|**16.7 Pa**|**6.8 CFM**|**5.7 CFM**|
|Same, camera cables drawn at full length|17.2 Pa|not recalculated|about 5.6 CFM|

- Re-run with the black lens washers and outlet paint: 16.3 Pa, so no loss. The temperatures below are from the version just before them.
- Fan: Sunon GF60151B6. Flow comes from a straight line between its catalogue free flow and maximum pressure. The mesh is not modelled; 50% more resistance is assumed for it.
- Left intake 2.0 CFM, right 2.5 CFM at the measuring plane. The rest of the 5 CFM is not accounted for there.
- No exhaust was drawn back in. Still air, nothing below the case. A tripod head or wind can change this.

## Temperatures (`heat.py`, hottest point, C, white lid, strong sun)

|Case|Outside|Chip|SSD|Battery|Lid|
|---|---:|---:|---:|---:|---:|
|**5.7 CFM, 16.6 W**|40|**72**|68|**48**|59|
|Same, finer mesh|40|71|66|48|59|
|Same|45|77|73|53|64|
|Same|25|57|53|33|44|
|Same, shade|25|55|51|30|29|
|**Fan stopped, 12.1 W**|40|**171**|163|**92**|122|

- The finer mesh agrees within 1.5 C on these parts. Heat in and out agree within 5% with the fan running.
- **The fan-stopped row is only a warning, not a temperature.** It had not settled (heat out was 9.3 of 12.1 W) and heat radiated between parts is left out, so real parts would read lower. The chip would also shut itself down long before that.

## What this means

- With the fan running, chip and battery stay inside their limits, also at 45 C outside.
- **A stopped fan in the sun is unsafe for the battery.** The camera must watch its temperatures and shut itself down. The battery has its own 60 C cut-off in the design. The fan has two wires, so it has no speed signal: use the chip temperature, or sense the fan current.
- The plastic lid costs nothing: chip and battery are as cool as with the aluminium lid, because the fan does the cooling.
- The lid reaches 59 C in full sun at 40 C outside, 44 C at 25 C. That is under the 77 C limit for a 1 to 10 s touch on plastic, but over the 48 C limit for holding it (UL brief on IEC 62368-1, 2010; check the current edition). Most of that is the sun: in the shade at 25 C it is 29 C.
- Do not charge the battery in the case while it is hot: 45 C is the charging limit.
