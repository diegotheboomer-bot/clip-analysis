# ARC core: our own board, cables and heatsink

The future inside for the same outside shape as `arc_slim`. **3D design only: nothing drawn as a circuit, ordered, built or measured.** It is not the prototype: that stays the bought NanoPC-T6 in `arc_slim`.

![Our board](images/our_board.jpg)

- **We make:** the board (148 cm2, cut to our case), its short cables, the aluminium heatsink (189 g).
- **We buy and click on:** a computer module (FriendlyElec CM3588, same chip family as the prototype board), 256 GB SSD, Wi-Fi card, 4G card.
- **Closed inside:** the fan sits in its own pocket. Outside air touches only the fins and the underside of the battery's aluminium plate, not the electronics.
- **Charging:** USB-C instead of the round socket.

## Checked so far

- Fit: 9,316 pairs of parts, no overlaps (`overlaps.csv`).
- Heat, one simulated case: 40 C outside, full sun, 6 CFM, 17.6 W. Chip 68, SSD 63, 4G card 68, battery 55 on average and 59 at its hottest corner. Limits used: chip 85, battery 60. Loads and outside cooling are assumed.

## Not done

- The other heat cases: hotter day, finer mesh, fan stopped.
- STEP file of the whole assembly.
- Rain check, assembly check, circuit drawing, radio test.

`python3 model.py` rebuilds the parts. `cfd/heat.py` and `cfd/post.py` run and read the heat simulation. `board_picture.py` and `board_labels.py` make the picture.
