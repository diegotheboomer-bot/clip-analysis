# Hauk main board, A0 (30 Dec 2026)

What a board designer needs to start: `hauk_board_brief.pdf`, `connections.csv` (every wire by pin, grounds included), `hauk_board_outline.dxf`. **Not for production:** no circuit diagram and no copper yet.
`python3 build.py` makes the lists and the picture again and stops if a pin is used twice or a pair is crossed. Pins: FriendlyElec "CM3588 Pinout and Interfaces" V1.0. The PDF is `brief.html` printed from a browser.
