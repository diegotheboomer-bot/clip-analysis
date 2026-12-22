# Slim HAUK ARC

Untested design study: 206.4 x 226.8 x 60 mm (61.3 mm with the button and foot strip). `arc_flow` was 84.4 mm. The front keeps the same look.

![Before and after](images/before_after.png)
![Case](images/case.png)
![Inside](images/exploded.png)

## What changed from arc_flow

- **Thinner:** the battery sits beside the board instead of under it. The board is turned 90 degrees so its camera sockets face the cameras.
- **Cooling:** air enters both sides, crosses the chip fins under the lid, drops through the open nose, runs back past the SSD and leaves through the floor fan. A foam-sealed duct under the board stops air taking a short cut.
- **Lid:** covers the full top with an even shoulder. Nine screws from below, hidden by the foot strip. A soft cord in a groove keeps rain out of the joint.
- **Assembly:** board, battery and cameras go in straight from above with the lid off. `insert_check.py` and `camera_path.py` test this.
- **Back:** one capped socket instead of two. The strap loop is centred under it.
- Outlet mesh is now drawn with real holes: 3 mm at 3.8 mm spacing, about 52% open.

## Open before paying for the final case

- **Airflow and heat are being re-run** after opening the air path: an 11 mm slot in front of the board and the inner rain wall cost too much fan pressure. No results yet for this shape.
- **No parts have been measured.** Connector heights, battery size, camera boards, right-angle power plug and cable lengths are from drawings or assumed. Print a cheap dummy first.
- Tightest gaps: battery to its holder 0.6 mm, Wi-Fi socket to duct 1.25 mm, other connectors 2.2 mm.
- The quick-release zone is 60 x 50 mm and ends 1.3 mm from the outlet. Check the real plate.
- The balance point is about 19 mm behind the tripod thread. Estimated weight 1.5 kg, with a 400 g battery assumed.
- Vented, not sealed. No IP rating. The board needs a protective coating and a spray test.
- Aerials sit inside plastic walls but near an aluminium lid. Range is untested.

## Rebuild and check

Run from an empty folder named `arc_slim`: `python model.py`, then `insert_check.py`, `camera_path.py`, `boss_check.py`, `rain_check.py`, `visor_check.py`, `routing.py`, `validate.py`, and `optics.py` from `../arc_proto`. `stl/Lid.stl` is converted from `Lid.step`. Simulation: see [cfd/RESULTS.md](cfd/RESULTS.md).
