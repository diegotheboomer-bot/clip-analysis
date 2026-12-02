# Hauk Cam v5 prototype

![White enclosure with swept crest and engraved Hauk wordmark](hauk_v5.png)

The three STL files are in millimetres. The body retains the v4 pair of 90° cameras, power-bank rails, removable Pi tray, USB-C opening, gasket groove and protected vents. V5 adds curved grip surfaces, a low raised crest and two external thumb latches. The lid uses two front M3 screws. Pull the two rear tabs outward to clear the catches after removing those screws. All printed parts are white. The 62 mm HAUK wordmark is recessed 0.6 mm and uses the repository artwork. The GLB shows the three assembled print solids at metre scale.

| Part | Bounding box in mm |
|---|---|
| Body | 121.0 × 168.5 × 56.0 |
| Lid with attached latches | 124.7 × 194.5 × 28.0 |
| Electronics tray | 98.0 × 55.0 × 6.5 |

**First print.** Use white ASA or PETG for the prototype. Start with the body floor and the tray base on the bed. The crest and flexible hooks prevent the v4 face-down lid orientation. Print the lid on its side with a brim and removable supports, keeping contact off the gasket tongue where possible. Print a cropped section containing one hook and keeper first. The nominal latch beam is 1.5 mm thick, spans 12 mm in width, and extends 17 mm below the lid. Check engagement, release force, layer adhesion, and gasket compression with the actual printer and material before making the full camera.

**Balance.** Battery and tray sit across the left-right centreline. The 1/4-20 axis sits at x=0, y=−41 mm, between the printed shell centroid and the battery bed centre. The three closed print solids, treated as uniform density, have their centroid 5.46 mm horizontally from that axis. Infill, the bank, optics, board, cooler, connectors and cabling change this result. Weigh the assembled unit and locate its actual balance point before trusting a tall pole.

**Fit checks.** Confirm battery and cooler clearances, optical field of view, cable bends, tripod nut retention and tether strength. Test the latches under repeated opening, heat and spray. Weather resistance, mechanical strength, cooling and assembled balance await physical tests.

Regenerate any STL with `openscad --export-format binstl -D 'part="lid"' -o lid.stl hardware/camera_case_v5.scad` from the repository root. Replace lid with body or tray as needed. Run `python hardware/check_v5.py` to verify the committed meshes.
