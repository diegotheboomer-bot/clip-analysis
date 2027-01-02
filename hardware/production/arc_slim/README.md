# Slim HAUK ARC

Untested design study: 206.4 x 227 x 60 mm (62 mm with the button). `arc_flow` was 84.4 mm. The front keeps the same look.

![Case](images/case.png)
![Lid off](images/inside.png)
![Parts](images/exploded.png)

**Everything inside is drawn at the size of a part you can buy, with stock cables: see [PARTS.md](PARTS.md).**

**How to solder, wire and build it, in 3D, with the reason for every step: `guide/`.** Open it through a web server (`python3 -m http.server` in that folder), it loads its parts from `parts.json`. Rebuild that file with `viewer/export_guide.py`.

## What changed from arc_flow

- **Thinner:** the battery sits beside the board instead of under it. The board is turned 90 degrees so its camera sockets face the cameras.
- **Cooling, new on 23 Dec: no openings in the sides, one fan.** Air comes in through four thin slits (4.5 mm) hidden under the bottom edge at the two back corners, crosses the heatsink on the board, drops through the open nose, runs back along the floor and leaves through the one fan in the floor. Two inner walls with foam on top stop it taking a short cut. Blue and orange arrows in the picture above show the path.
- **Rain:** the slits face straight down and are the lowest point, so rain cannot fall in. Splashes from below hit the bend above the slit and run back out. In `rain_check.py`, 0 of 30,000 drops from any direction above level get inside, and no straight splash from below reaches the electronics. It does not cover fine mist drawn in by the fan, so keep it off wet grass and puddles. Thin cross walls in each bend, at most 11 mm apart (24 Dec), stop spray that flies along the length of a slit: in the hardest test 0 of 350,000 rays aimed along all four slits get past. Only a computer check: spray the empty case with water first.
- **No SSD (24 Dec):** the camera records to the 64 GB on the board and uploads afterwards. See PARTS.md.
- **Battery is held down** by two foam strips under the lid. Before this nothing held it from above.
- **Lid is white plastic, no metal outside.** The simulation showed the fan carries the heat away, not the lid. The chip now has FriendlyElec's own heatsink for this board (T6HS, US$2).
- **Lid fit:** covers the full top, with a 4 mm ledge in the body under its edge all round. The name is four black letters in pockets 1 mm deep. Nine screws from below. A soft cord in a groove keeps rain out of the joint.
- **Assembly:** board, battery and cameras go in straight from above with the lid off. `insert_check.py` and `camera_path.py` test this.
- **Button:** a real 16 mm waterproof push button through the lid, nut inside, 37 mm of free depth under it. Its push-on wires come off, so the lid lifts away.
- **Behind the battery:** 42 mm of room for the fuse, heat cut-out, lever connectors and wires.
- **Nothing inside shows:** a black printed ring behind each window, a black frame round it, and V-shaped black slats under the fan.
- **Camera bracket** is printed and held by two screws. The cameras sit upside down so stock flat cables meet the right pins: see [PARTS.md](PARTS.md).
- **Colours are separate printed pieces** that you paint and push in: see below.
- **Back:** one USB-C port for charging, in the middle, flush with the wall, with a rubber plug. It is the port of the charging board itself, which stands beside the fan duct. **Measure the real board before printing the body:** its size comes from the seller's pictures. The port is only rain safe with the plug in. No strap loop: the owner did not want it.

- **Nothing shows through the openings underneath.** Above each slit the air passes a bend, and the fan sits behind V-shaped black slats, which replace the steel mesh. `see_check.py` looks in along 40,000 lines from below: all of them end on the shell or the slats.

## Print and buy

`print/` is ready for the printer: every piece the right way round, the guide with settings and assembly, and the shopping list as PDF. The same list is in [SHOPPING.md](SHOPPING.md). `extras/` has five useful pieces besides the case (paint tag, practice block, solder holder, board stand, phone holder) and the chessboard for measuring the lens.

## Coloured pieces

|Colour|Pieces (files in `stl/`)|
|---|---|
|White|Tub, Lid|
|Black|Visor (front), Brand (logo), FanGuard, FrameL, FrameR, Bracket|
|Orange|BaseStripe (line), RingL, RingR|

- **Material: ASA.** Print everything in white and paint the black and orange pieces before fitting (plastic primer, two thin coats, let them harden for a day), or print them in black and orange ASA and skip the paint.
- **Fit:** 0.25 mm of room all round for the paint. Small ribs, on edges nobody sees, press the front and the camera rings into place. The orange line stretches about 1% and snaps into its groove. The fan grille drops in and the fan holds it. The front, rings and logo also get a dot of glue on the hidden side, because a push fit alone can work loose in the sun.
- **Print the three small test pieces first** (`1_test_...`): a corner of the shell, a corner of the front and the tripod thread. If the front corner is loose or too tight after painting, change `GAP` in `model.py`.
- **Order:** window frame, glass (both in black silicone, which is the water seal), front, rings.
- The glass rests on the frame and the frame on the shell, so a hit pushes it into solid plastic.
- `colour_check.py` pulls every piece out in steps and finds no collision. Wall behind the orange line is 1.5 mm.
- Final product: the same pieces, moulded.

## Open before paying for the final case

- **The camera must shut down if the fan stops.** Simulated with the fan stopped in the sun, the battery goes past its 60 C limit. The parts for it are now in the case (heat cut-out). The software shuts the board down when the chip gets too hot; the bench test is not done. With the waterproof fan on the battery at 40 C outside and strong sun: chip 68 to 74 C, battery 49 to 52 C, from a full to an empty battery. See [cfd/RESULTS.md](cfd/RESULTS.md).
- **No parts have been measured.** Most sizes are from maker drawings; the ones that are not are marked in PARTS.md. Print a cheap dummy first.
- Tightest gaps: network socket to the end of a thin inner air wall 0.3 mm (sand the wall if the board will not drop in), 40-pin plug to a board screw or wall 0.45 mm, battery to its holder 0.5 mm, Wi-Fi socket to duct 1.25 mm, other connectors 2.2 mm.
- **Tripod mount:** a bought brass 1/4"-20 insert in a solid block in the middle of the floor, pushed in from inside onto a ledge. Pull goes into solid plastic, not into the knurl. Not pull-tested. Fit the quick-release plate firmly so the whole floor around it carries the camera, not only the thread.
- The space kept free for the quick-release plate is 38 x 50 mm, long side front to back. A wider plate would cover part of the fan outlet.
- **Balance:** the weight sits 12 mm behind and 8 mm to the battery side of the thread, inside the 20 mm radius of the plate. Before it was 22 mm behind, outside the plate. Calculated with `balance.py` from estimated part weights, about 1.3 kg in total. Weigh the real parts.
- Vented, not sealed. No IP rating. The fan can pull in fine mist, so the board needs a protective coating and a spray test.
- Aerial range is untested. The plastic lid should help.
- Heatsink outline is traced from the maker's photo, about 0.5 mm accurate. Its height (8 mm) is estimated from a photo. There are 6.3 mm free above it. Measure it.
- A flat print this large can warp. The lid has thin ribs, but ask the print service, and check the seal on the real parts.

## How Veo does it

Photos of an opened Veo Cam 3 ([EverPC repair shop, Feb 2025](https://everpc.net/2025/02/18/error-parpadeo-de-leds-en-camara-veo3-tras-caida-balonazo/)) show an all-plastic shell. The computer module is bolted to an aluminium heatsink with a small fan, set in a pocket on the underside behind a mesh. The electronics sit in a separate closed box, so the cooling air never touches them. The label reads IP44 and "CAUTION HOT SURFACE".

Veo rates Cam 2 to 33 C and Cam 3 to 45 C ([comparison](https://support.veo.com/hc/en-us/articles/22689559243537-Compare-Veo-Cam-2-Veo-Cam-3-and-Veo-Cam-3-5G-features)). A Cam 2 [shut down near the end of streamed matches in Texas](https://soccerstripes.com/veo-camera-2-review-record-livestream/). So test live streaming in the sun first. The photos show one fan-type cable; the fan itself is not visible.

We blow air through the electronics instead, because a bought board has tall connectors on the chip side. **For the product with our own board, copy Veo's layout:** closed electronics, heatsink and fan in an outside pocket underneath.

## Rebuild and check

Run from an empty folder named `arc_slim`: `python model.py`, then `insert_check.py`, `camera_path.py`, `boss_check.py`, `rain_check.py`, `see_check.py`, `balance.py`, `visor_check.py`, `routing.py`, `validate.py`, and `optics.py` from `../arc_proto`. Simulation: see [cfd/RESULTS.md](cfd/RESULTS.md).

## Safety check, 24 Dec (desk check only: sums and data sheets, nothing built)

Open, waiting for the owner:

- **Mast:** without strings a 7 m mast can tip at about 25 km/h of wind (feet 0.85 m out, 7.1 kg tripod assumed). Above 3 m: three strings and pegs every time.
- **One screw:** the camera hangs on one 1/4 inch thread in printed plastic. A second bolt underneath with a safety line to the pole is not in the design yet.
- **Charging:** nothing stops charging when the battery is above 45 C, and a 65 or 100 W charger can push 4 to 5 A through the 2.5 A heat cut-out. The IP2368 chip has an input for a battery temperature sensor (10k) and one that sets the current. Whether the bought board brings them out is not known.
- **Charging board:** always live, low in a vented case. It needs the protective spray as much as the computer.
- **ASA burns.** Bought battery cases normally use flame-retardant plastic.
