# ARC core: our own board, cables and heatsink

The future inside for the same outside shape as `arc_slim`. **3D design only: nothing drawn as a circuit, ordered, built or measured.** It is not the prototype: that stays the bought NanoPC-T6 in `arc_slim`.

![Our board](images/our_board.jpg)

![Inside with the lid off](images/inside.jpg)

- **We make:** the board (113 cm2, cut to our case), its short cables, the aluminium heatsink (168 g).
- **We buy and click on:** a computer module (FriendlyElec CM3588 with 64 GB built in, same chip family as the prototype board), Wi-Fi card, 4G card.
- **No SSD** (owner's decision): matches upload to the dashboard and are then deleted from the camera. The 64 GB in the computer module keeps them until the upload is confirmed. At today's settings (wide video 25 Mbit/s, follow cam 6 Mbit/s) a 110 minute recording is about 26 GB, so two fit. The follow cam alone is about 5 GB. The wide video is too fast to send live over most mobile connections: it goes over Wi-Fi, or later over the SIM. The software for upload, confirm and delete is not written yet. The prototype keeps its SSD.
- **Closed inside:** the fan sits in its own pocket. Outside air touches only the fins and the underside of the battery's aluminium plate, not the electronics.
- **Everything on the back:** USB-C for charging, a push-to-click nano SIM slot below it and four lights beside it, all straight on the back edge of our board, no cables. The power button stays on top.

![The back](images/back.jpg)

- **Rubber cover:** one soft silicone cover with a hard plate inside so it stays flat. It presses on a raised ring around both sockets, has a plug that goes into the USB-C, and is held under the light window so it cannot get lost. A dip beside it is for a fingertip. There are seals around the sockets too, but the SIM slot itself is only waterproof with the cover closed: do not leave it open in rain.
- **No spare sockets:** every extra hole is a place for water. USB-C can also be the service port.

![From below](images/bottom.jpg)

## Checked so far

- Fit: all 391 pairs of parts that come near each other, except pairs carried over unchanged from `arc_slim`: no overlaps. The largest cable head the USB-C standard allows (12.35 x 6.5 mm) and a SIM card go in without touching the case. A thicker cable head (13 x 7.5 mm) touches the edge.
- Heat, one simulated case: 40 C outside, full sun, 6 CFM, 15.6 W. Chip 68, 4G card 69, battery 59.6 at its hottest corner. **Only 0.4 degrees under the battery limit: too tight.** Before the tripod thread moved it was 58.6. A 4 mm wider air opening under the battery was tried and did not help (22 % instead of 20 % of the air, same temperature). Needs a real fix before this version is built. Limits used: chip 85, battery 60. Loads and outside cooling are assumed.
- Balance, calculated from the 3D parts: about 1.3 kg. The tripod thread sits at the balance point (0.3 mm off front to back, 2 mm off sideways). For that the thread moved 29 mm back and the fan moved 7 mm out and 8 mm back. Battery (about 375 g, taken from sister packs) on one side; heatsink, fan and board on the other.
- Cables: both camera cables 28 mm. Microphone wires 61 and 15 mm, which does not matter for sound.

## Not done

- The other heat cases: hotter day, finer mesh, fan stopped.
- STEP file of the whole assembly.
- Rain check (also of the rubber cover), assembly check, circuit drawing, radio test.

`python3 model.py` rebuilds the parts. `cfd/heat.py` and `cfd/post.py` run and read the heat simulation. `board_picture.py`, `board_labels.py`, `back_picture.py`, `back_labels.py`, `inside_picture.py`, `inside_labels.py` and `bottom_labels.py` make the pictures.
