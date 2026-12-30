# Hauk main board, A0 (30 Dec 2026)

What a board designer needs to start: `hauk_board_brief.pdf`, `connections.csv` (every wire by pin, grounds included), `hauk_board_outline.dxf`. **Not for production:** no circuit diagram and no copper yet.
`python3 build.py` makes the lists and the picture again and stops if a pin is used twice or a pair is crossed. Pins: FriendlyElec "CM3588 Pinout and Interfaces" V1.0. The PDF is `brief.html` printed from a browser.

## The board in KiCad (first draft, 30 Dec)

`hauk_board.kicad_pcb` opens in KiCad 7 or newer. `kicad_board.py` places it, Freerouting draws the wires, `factory.sh` makes `factory/` (Gerbers, drill, positions, parts).
377 of 378 connections are drawn; KiCad finds no short circuit, no crossing and nothing too close. **Do not order it.** Open:

- Charging is not drawn (pads TP1, wire CC1), nor the SIM holder (TP2) and the final button and fuse: an engineer does the battery part.
- Camera, Wi-Fi and USB wires connect but are not matched: up to 6 mm difference inside a pair (left camera clock), 100 and 90 ohm not set. They have to be redrawn as pairs.
- The battery layer is cut up by wires; widths under full load, heat and radio noise are not checked. No circuit diagram, no engineer has looked at it, never built.
- Parts list has values, not yet order numbers for every small part.
