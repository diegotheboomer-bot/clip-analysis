# HAUK ARC with through-flow cooling

Untested design study. Same outside size as `arc_proto`: 206.4 x 234.45 x 85.7 mm. Hold fabrication until the measurements listed in `../arc_proto/README.md` are closed.

![Case](images/case.png)

## What changed from arc_proto

- **Air in:** five 3 mm slots on each side. **Air out:** a 60 x 60 x 15 mm fan (Sunon GF60151B6, IP68) in the floor blows down through a mesh. The mesh is drawn as a plain disc.
- **Rain:** slots slope up going in. A wall behind them makes the air climb over, and water drains back out of the lowest slot.
- **Vented, not sealed.** The electronics now see outside air. Dust and damp can get in, so the board needs a protective coating and a leak test. No IP rating is claimed.
- The battery is turned 90 degrees and moved forward to make room for the fan. The two front screws moved to clear it.
- The tripod thread moved 15 mm forward. It is 28.9 mm from the edge of the fan opening. Measure the real plate and clamp before printing.
- Fins sit under the lid, inside the air stream. The top stays smooth and is white to absorb less sun.
- Two microphones sit behind 1.2 mm holes in the black band, one beside each lens. Their boards are assumed 14 x 12 x 3 mm.

## Rebuild and check

Run from an empty folder: `python model.py`, then `validate.py`, `boss_check.py`, `rain_check.py`, and `optics.py` and `visor_check.py` from `../arc_proto`. Simulation: see [cfd/RESULTS.md](cfd/RESULTS.md).
