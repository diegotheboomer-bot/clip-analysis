# Airflow and heat results

Simulated with OpenFOAM 1912, not measured. All loads, materials and outside cooling are assumed. Limits used: chip slows at 85 C, battery 60 C discharging and 45 C charging.

![Airflow](../images/airflow.png)
![Heat](../images/heat.png)

## Air (`air.py`, 1.28 million cells, real CAD inside and outside, 5 CFM)

- Suction the fan must make: 16.3 Pa (0.066 inH2O). Four shorter slots needed 26.8 Pa, read at an early step.
- Left and right intakes are equal: 2.08 CFM each at the measuring plane. The rest of the 5 CFM is not accounted for there.
- No exhaust air was drawn back into the intakes. Still air and nothing below the case. A tripod head or wind can change this.
- The outlet mesh is not in the model and will reduce flow.

Estimated flow from a straight line between each fan's catalogue free flow and maximum pressure:

|Sunon GF60151, 12 V|No mesh|50% more resistance|
|---|---:|---:|
|B8, 24.9 dBA|4.8 CFM|4.1 CFM|
|B7|5.8 CFM|4.9 CFM|
|B6, 34.5 dBA, 1.5 W|6.8 CFM|5.8 CFM|

## Temperatures (`heat.py`, hottest point, C)

|Case|Outside|Chip|SSD|Battery|
|---|---:|---:|---:|---:|
|5 CFM, 12.1 W, shade|40|67|62|48|
|5 CFM, 12.1 W, sun|40|78|73|55|
|5 CFM, 12.1 W, sun, finer mesh|40|74|69|53|
|3 CFM, 12.1 W, sun|40|86|80|61|
|5 CFM, 16.6 W, sun|40|88|80|59|
|6 CFM, 16.6 W, sun|40|85|77|57|
|**6 CFM, 16.6 W, sun, white lid**|40|**82**|75|**57**|
|6 CFM, 16.6 W, sun, white lid, finer mesh|40|77|71|54|
|6 CFM, 16.6 W, sun, white lid|45|88|80|63|
|Fan stopped, 12.1 W, shade|40|95|94|61|
|Fan stopped, 12.1 W, sun|40|126|122|77|

The finer mesh is 4 to 5 C cooler, so the main table leans safe but is not mesh-independent. Heat in and out agree within 3.2%. Heat radiated between inside parts is left out.

## Decisions

- Use the B6 fan with speed control, and a white lid.
- Stop recording and power down if the fan stops or the battery reaches its limit.
- Lock out charging until the pack is below 45 C.
- 45 C outside with full sun and heavy load is not covered yet.
- Measure real power, fan flow with the mesh fitted, and temperatures before relying on any of this.
