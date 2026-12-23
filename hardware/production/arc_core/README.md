# ARC core: our own board, cables and heatsink

The future inside for the same outside shape as `arc_slim`. **3D design only: nothing drawn as a circuit, ordered, built or measured.** It is not the prototype: that stays the bought NanoPC-T6 in `arc_slim`.

![Our board](images/our_board.jpg)

![Inside with the lid off](images/inside.jpg)

- **We make:** the board (113 cm2, cut to our case), its short cables, the aluminium heatsink (170 g), the cooling plate under the battery (33 g) and its bent cover (20 g).
- **We buy and click on:** a computer module (FriendlyElec CM3588 with 64 GB built in, same chip family as the prototype board), Wi-Fi card, 4G card.
- **No SSD** (owner's decision): matches upload to the dashboard and are then deleted from the camera. The 64 GB in the computer module keeps them until the upload is confirmed. At today's settings (wide video 25 Mbit/s, follow cam 6 Mbit/s) a 110 minute recording is about 26 GB, so two fit. The follow cam alone is about 5 GB. The wide video is too fast to send live over most mobile connections: it goes over Wi-Fi, or later over the SIM. The software for upload, confirm and delete is not written yet. The prototype keeps its SSD.
- **Closed inside:** the fan sits in its own pocket. Outside air touches only the fins and the underside of the battery's aluminium plate, not the electronics. The chip gets no wind itself: its heat goes through a soft pad into the heatsink, and the wind takes it from the fins.
- **Everything on the back:** USB-C for charging, a push-to-click nano SIM slot below it and four lights beside it, all straight on the back edge of our board, no cables. The power button stays on top.

![The back](images/back.jpg)

- **Rubber cover:** one soft silicone cover with a hard plate inside so it stays flat. It presses on a raised ring around both sockets, has a plug that goes into the USB-C, and is held under the light window so it cannot get lost. A dip beside it is for a fingertip. There are seals around the sockets too, but the SIM slot itself is only waterproof with the cover closed: do not leave it open in rain.
- **No spare sockets:** every extra hole is a place for water. USB-C can also be the service port.

![From below](images/bottom.jpg)

## All parts in 3D, board plan and issues

`viewer/` is one page with every part in 3D (tap it: what it is, size, price, heat result, open issue), the board plan to scale (both sides, measures, connections) and the list of issues. Texts and issues are in `viewer/parts.json`: change them there. `python3 viewer/export.py BREP_DIR viewer` packs the shapes again after a change in `model.py`. Open it through a web server, not as a file.

- **Placement plan, not a circuit.** An electronics engineer still has to draw it.
- **Computer module:** [CM3588](https://wiki.friendlyelec.com/wiki/index.php/CM3588), 4 GB + 64 GB about [US$149](https://www.friendlyelec.com/index.php?route=product%2Fproduct&product_id=294). 5 to 20 V, 20 W at most, rated for 0 to 70 C around it.
- **Battery:** the [same family](https://uk.farnell.com/ansmann/2447-3035/battery-li-ion-5-2ah-14-4v/dp/2484241) may only be charged between 0 and 45 C. The charger needs a heat sensor on the battery and must wait after a hot match. Not confirmed for the exact -60 part.
- **EU battery law:** from 18 February 2027 people must be able to swap the battery with [normal tools](https://eur-lex.europa.eu/eli/C/2025/214/oj/eng). Ours comes out after nine screws and one plug.

## Checked so far

- Fit: all 391 pairs of parts that come near each other, except pairs carried over unchanged from `arc_slim`: no overlaps. The largest cable head the USB-C standard allows (12.35 x 6.5 mm) and a SIM card go in without touching the case. A thicker cable head (13 x 7.5 mm) touches the edge. After the airflow change every changed part was checked again against all others: no overlaps.
- Heat, simulated at 40 C outside, full sun, 15.6 W, 6 CFM (8 CFM in brackets): battery 55 (54.2), 4G card 65.6 (64.5), chip 68 (66.9), cameras 69.8 (69.5). Limits used: chip 85, battery 60, 4G card 70. Loads and outside cooling are assumed.
- What made it cooler (battery was 59.6, 4G card 68.6, same day and airflow): exits in the back wall and a second one on the left (air resistance 16.9 to 10.2 Pa), fins under the battery plate, an aluminium cover over the battery, and larger pads under the 4G and Wi-Fi cards. The numbers assume that the cover touches battery and plate well. Without the cover the battery reaches about 57.
- Fan: at 8 CFM the case needs 17.6 Pa; the maker's [curve](https://www.sunonusa.com/wp-content/uploads/2026/01/GF60151B6-1E00U-AE9-D06080140G-01-1.pdf) gives about 20 Pa there at full speed. The old case stopped at about 7 CFM. The mesh over the intake is not in these numbers.
- Tried and left out: a small fan inside that moves the closed air around the board (`heat.py --inner 1.5`). It changed the battery and the cameras by less than 1 degree and did not cool the 4G card.
- Balance, calculated from the 3D parts: about 1.3 kg. The tripod thread sits at the balance point (about 1 mm off front to back, about 3 mm off sideways to the battery side). For that the thread moved 29 mm back and the fan moved 7 mm out and 8 mm back. Battery (about 375 g, taken from sister packs) on one side; heatsink, fan and board on the other.
- Cables: both camera cables 28 mm. Microphone wires 61 and 15 mm, which does not matter for sound.

## Not done

- The other heat cases: hotter day, finer mesh, fan stopped. Whether the battery cover weakens the aerials. `stl/Tub.stl` has five tiny faulty edges (also before this change): repair them before printing. How the battery cover is pressed on. The pictures in `images/` are from before the airflow change.
- STEP file of the whole assembly.
- Rain check (also of the rubber cover), assembly check, circuit drawing, radio test.

`python3 model.py` rebuilds the parts. `cfd/heat.py` and `cfd/post.py` run and read the heat simulation. `board_picture.py`, `board_labels.py`, `back_picture.py`, `back_labels.py`, `inside_picture.py`, `inside_labels.py` and `bottom_labels.py` make the pictures.
