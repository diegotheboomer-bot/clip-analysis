# ARC core: our own board, cables and heatsink

The future inside for the same outside shape as `arc_slim`. **3D design only: nothing drawn as a circuit, ordered, built or measured.** It is not the prototype: that stays the bought NanoPC-T6 in `arc_slim`.

![Our board](images/our_board.jpg)

- **We make:** the board (149 cm2, cut to our case), its short cables, the aluminium heatsink (189 g).
- **We buy and click on:** a computer module (FriendlyElec CM3588, same chip family as the prototype board), 256 GB SSD, Wi-Fi card, 4G card.
- **Closed inside:** the fan sits in its own pocket. Outside air touches only the fins and the underside of the battery's aluminium plate, not the electronics.
- **Everything on the back:** USB-C for charging, a push-to-click nano SIM slot below it and four lights beside it, all straight on the back edge of our board, no cables. The power button stays on top.

![The back](images/back.jpg)

- **Rubber cover:** one soft silicone cover with a hard plate inside so it stays flat. It presses on a raised ring around both sockets, has a plug that goes into the USB-C, and is held under the light window so it cannot get lost. A dip beside it is for a fingertip. There are seals around the sockets too, but the SIM slot itself is only waterproof with the cover closed: do not leave it open in rain.
- **No spare sockets:** every extra hole is a place for water. USB-C can also be the service port.

## Checked so far

- Fit: after the back strip was added, all 402 pairs of parts that come near each other, except pairs carried over unchanged from `arc_slim`: no overlaps. The largest cable head the USB-C standard allows (12.35 x 6.5 mm) and a SIM card go in without touching the case. A thicker cable head (13 x 7.5 mm) touches the edge.
- Heat, one simulated case: 40 C outside, full sun, 6 CFM, 17.6 W. Chip 68, SSD 63, 4G card 68, battery 59 at its hottest corner, only 1 degree under its limit. Limits used: chip 85, battery 60. Loads and outside cooling are assumed.

## Not done

- The other heat cases: hotter day, finer mesh, fan stopped.
- STEP file of the whole assembly.
- Rain check (also of the rubber cover), assembly check, circuit drawing, radio test.

`python3 model.py` rebuilds the parts. `cfd/heat.py` and `cfd/post.py` run and read the heat simulation. `board_picture.py`, `board_labels.py`, `back_picture.py` and `back_labels.py` make the pictures.
