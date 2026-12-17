# Hauk Cam final: components and envelope (phase 1a)

Research only, no case shape. Every number has a source in `components.json` (same ids as below). "Unverified" means I could not read it in the maker's own document. Camera numbers come from `camera_geometry.py` (run it to reproduce `camera_geometry.json` and `coverage.png`).

## Chosen parts

| Slot | Part | Key numbers | Status |
|---|---|---|---|
| Compute | Radxa CM5 (RK3588S2) on our carrier | 56 x 41 mm, 4x dia 2.6 holes on 33 x 48; ~4.7 mm tall (unverified); 6 TOPS NPU; H.264/H.265 encode 8K@30; CSI 4-lane + 2-lane | partly |
| Carrier | custom PCB | ~75 x 65 x 11 mm assembled (estimate, no layout yet) | estimate |
| Cameras x2 | Leopard LI-IMX678-MIPI-118H | board 29 x 26, lens front 27.48 above board, lens dia 16/18; Sony IMX678 1/1.8", 3856 x 2176, 2 um; EFL 4.063, F2.29, HFOV 118 deg; ~0.6 W, ~17 g | verified |
| Cellular | Quectel EM05-G (LTE Cat 4, M.2 3042) | 30 x 42 x 2.3, 6 g; UL 50 Mbit/s; 3.14 W at max TX | verified |
| 5G option | Quectel RM520N-GL (M.2 3052) | 30 x 52 x 2.3, 8.7 g; data-mode power not found | partly |
| Wi-Fi 6 + BT | Radxa Wireless Module A8 (RTL8852BE, M.2 2230 E) | 22 x 30 x 2.25; 0-70 C; ~2.8 W TX max (same chip, other module) | partly |
| Antennas | Taoglas FXP14 x2 (cellular), FXP830 x2 (Wi-Fi) | 70 x 20 x 0.1 and 42 x 7 x 0.5; stick on inside of plastic walls | verified |
| Cells x4 | Samsung INR21700-50E | dia 21.25 x 70.8 max, 69.5 g, 4.9 Ah min, 3.63 V; charge 0-45 C | verified |
| Pack | 2S2P, swappable | 7.26 V, 9.8 Ah, **71.1 Wh (< 100 Wh)**; ~91 x 80 x 25 flat (estimate) | partly |
| Charger | TI BQ25792 | 3.6-24 V in, up to 5 A charge, 1-4S | partly |
| USB-C | GCT USB4725 (IP67, vertical) | 11.4 x 7.5 x 6.55; port 8.34 x 2.56; gasket 30-40 % squeeze | verified |
| Vent | Amphenol LTW VENT-PS1YBK-O8001 | M12 x 1.5; seat dia 14.3 + 60 deg countersink; 15.8 long | verified |
| Main seal | 2.62 mm or 3.53 mm section face seal | groove 1.88-2.03 deep x 3.45-3.61 wide (2.62) / 2.57-2.72 x 4.50-4.75 (3.53); squeeze 20-30 % | verified |
| Small seals | AS568 1.78 mm (e.g. 2-027, 2-028) | groove 1.27-1.37 deep x 2.57-2.72 wide | verified |
| Windows x2 | Edmund #23-411, 40 mm x 2 mm N-BK7 AR | 147 USD each (sapphire #37-703: 362 USD) | partly |
| Buttons | C&K KSC11 IP67 tact switch + silicone key | 6.2 x 6.2 x 3.9; 1.6/3.2/5 N | partly |
| Light pipe | VCC LCS (IP67) | hole 7.95-8.55; wall 0.8-3.18 | verified |
| Storage | Molex 104031-0811 microSD socket + card | 11.95 x 11.4 x 1.57; card 11 x 15 x 1 | partly |
| Tripod | E-Z LOK FL-420-HI (1/4-20), FL-316-HI (3/8-16) | 14.05 / 14.30 long; holes 8.00 / 11.91 | verified |
| Screws | EJOT PT/DELTA PT rules | boss OD 2d, hole 0.8d, engagement >= 2d | partly |
| Thermal pad | Laird Tflex 700 | 5.0 W/mK, 0.5-5.0 mm | verified |
| Fin plate | die-cast A380 / ADC12 | k = 96 W/mK | partly |

Why these, in one line each:
- **RK3588S, not i.MX 8M Plus**: the NXP part encodes 1080p60 only, so it cannot record two 4K streams.
- **IMX678 module**: a much bigger sensor than the Camera Module 3, a 118 deg lens with an IR cut filter, and a small board that fits a sealed case.
- **LTE Cat 4 by default**: a live 1080p stream needs a few Mbit/s, so Cat 4's 50 Mbit/s uplink is plenty. 5G is kept as a same-slot option.
- **2S2P 21700 pack**: the largest simple pack under the 100 Wh airline limit. 2S3P would be 106.7 Wh.

Prototype cost: the prices I found (CM5 89 USD at launch or 193.50 EUR retail, 2x camera 299 USD, 2x window 147 USD, cells ~5-9 USD each) already come to about 1,000 USD. That is **over the 500 EUR prototype budget**. Modem, Wi-Fi, connectors and the carrier PCB had no prices.

## Camera geometry

- **Sensor**: 3856 x 2176 px at 2.0 um, so the active area is 7.71 x 4.35 mm (8.86 mm diagonal).
- **Lens**: EFL 4.063 mm, HFOV 118 deg (datasheet). A plain pinhole with that EFL would give only 87 deg, so the lens has strong barrel distortion (the datasheet says -28.1 %).
- **VFOV is not published.** I fitted two lens models to the 118 deg:

  | Model | VFOV | DFOV |
  |---|---|---|
  | r = f·sin(kθ)/k, k = 0.674 | 62.8 deg | 140.2 deg |
  | equidistant | 66.6 deg | 135.5 deg |

  Everything below uses the first model because it gives the smaller VFOV (conservative). Ask Leopard for the real VFOV and distortion curve.
- **Angular resolution**: about 32.7 px per degree near the centre.

**Yaw for 10-15 deg stitch overlap** (cameras level):

| Overlap | Angle between axes | Each axis | Total HFOV |
|---|---|---|---|
| 10 deg | 108 deg | +-54 deg | 226 deg |
| 12.5 deg | 105.5 deg | +-52.75 deg | 223.5 deg |
| 15 deg | 103 deg | +-51.5 deg | 221 deg |

Using +-52.5 deg (13 deg overlap at the horizon):
- **Overlap grows with downward tilt.** At 33 deg tilt it is 10 deg at the horizon, 16 deg at 10 deg down and 48 deg at 30 deg down.
- **Pitch coverage hardly depends on yaw.** Anything from +-45 to +-54 gave the same result, so the designers can pick up to about 28 deg overlap for easier stitching at no cost in coverage.

**Pitch coverage** (camera at the halfway line, 105 x 68 m pitch, 0.5 m grid, best tilt for each case):

| Height | Behind touchline | Tilt range (best) | Covered | Seen by both | Player (1.8 m) at far corner / far centre | Ground m/px at far corner (along / across the line of sight) |
|---|---|---|---|---|---|---|
| 4 m | 2 m | 24-33 deg | 99.99 % | 7 % | 40 / 53 px | 0.99 / 0.043 |
| 4 m | 5 m | 7-33 | 100 % | 8 % | 40 / 52 | 1.01 / 0.045 |
| 6 m | 2 m | 31-34 | 99.94 % | 8 % | 39 / 52 | 0.67 / 0.043 |
| 6 m | 5 m | 20-34 | 100 % | 9 % | 39 / 51 | 0.69 / 0.044 |
| 8 m | 2 m | 34-36 | 99.88 % | 9 % | 39 / 51 | 0.50 / 0.043 |
| 8 m | 5 m | 29-36 | 100 % | 10 % | 38 / 50 | 0.53 / 0.044 |
| 10 m | 2 m | 36-37 | 99.79 % | 11 % | 39 / 50 | 0.41 / 0.043 |
| 10 m | 5 m | 33-37 | 99.99 % | 11 % | 38 / 49 | 0.43 / 0.044 |

What the table means:
- **One fixed tilt works for every case.** A 33 deg down-tilt of both optical axes covers at least 99.66 % in all eight cases, so the case can build the tilt in and sit level on the mast.
- **The only gap is at the camera's feet.** The patch the cameras miss is on the near touchline right in front of the camera: up to about 6 x 3.5 m at 10 m high and 2 m back. It is limited by the VFOV, not by the yaw.
- **Players at the far corners are about 40 px tall at any height.** Size depends on distance, not height. In AGENTS.md, under 40 px gave no usable skeleton on the old footage.
- **Mounting higher mainly sharpens depth.** At the far corners, ground resolution along the line of sight improves from 1.0 to 0.4 m per pixel going from 4 m to 10 m high.

**Baseline (stitch parallax).** The parallax is roughly baseline / distance:

| Baseline | Nearest player at 5 m | At 10 m |
|---|---|---|
| 30 mm | 11 px | 5.6 px |
| 60 mm | 22 px | 11 px |

Two camera boards in a simple V, with inner edges touching and axes 105 deg apart, put the lens fronts about **61 mm** apart. If the designers can get the lens centres closer (for example cameras looking across each other), the seams will be cleaner. Target ≤ 40 mm.

**Window size.** All field rays pass a ~1.8 mm entrance pupil (EFL/F#) whose position inside the lens is not published. Clear diameter a round window needs (sine model, corner ray + 2 deg margin):

| Window outer face in front of the lens front | Pupil at the lens front | Pupil 2 mm inside | Pupil 4 mm inside |
|---|---|---|---|
| 2 mm | 14 | 27 | 39 |
| 3 mm | 20 | 33 | 45 |
| 4 mm | 27 | 39 | 51 |

So the 40 mm window works if its outer face is ≤ 3 mm in front of the lens. That means about 0.5 mm air gap plus 2 mm glass. Any bezel recess must open at the same cone (half angle ≥ 72 deg at the corners).
- The Pi case showed dark top corners for exactly this reason (lens holes vignetting).
- The pupil position must be checked with the real lens before the window design is frozen. Put the camera behind the window and look at the corners.
- A rectangular aperture would need only about 20 x 8.5 mm at 3 mm.

## Minimum internal envelope (what the case must hold)

Clearances are my assumptions, stated per block.

| Block | Size (mm) | Includes |
|---|---|---|
| Camera x2 | 31 x 28 x 34 deep each, measured from the window's inner face | 1 mm around the board; 0.5 mm gap to the window; lens 27.48 + PCB 1.6 + back parts 1.27 + 3 mm for the FPC connector and bend (assumed). Axes 105 deg apart in plan, tilted ~33 deg down. Window 40 x 2 + O-ring groove + retainer in front (bezel outer about dia 52, estimate). |
| Carrier + CM5 + M.2 | 77 x 67 x 15 | 1 mm around the board; 1 mm thermal pad + 3 mm spreader above the SoC (assumed). SoC hot spot position from the CM5 drawing. Needs a direct path to the outside fin plate. |
| Battery bay, flat pack | 92 x 86 x 26 | Pack 91 x 80 x 25 (estimate) + 0.5 mm per side + 5 mm contact block |
| Battery bay, 2x2 pack (alternative) | 49 x 86 x 49 | |
| Antennas | wall area | 2x 70 x 20 and 2x 42 x 7 on the inside of plastic walls, away from the fin plate, battery and cables (no keep-out distance found: ask Taoglas). 100 mm coax each. |
| USB-C | 11.4 x 7.5 x 6.55 | Small PCB parallel to a wall; gasket between connector and panel |
| Vent | dia 14.3 seat | About dia 20 flat outside, nut inside, ~10 mm of thread inside. Put it on a side or down-facing face so water cannot pool. |
| Light pipe | dia 8-8.55 hole | Wall 0.8-3.18 mm thick (a 2.5 mm wall fits) |
| Buttons x2 | 6.2 x 6.2 switch | Silicone key over it (about dia 12, estimate) |
| microSD door | opening about 16 x 20 | Card 11 x 15 must slide straight in (estimate); 1.78 mm O-ring around it |
| Tripod inserts | 1/4-20: hole 8.0, 14.05 long, head dia 9.5; 3/8-16: hole 11.9, 14.3 long, head dia 14.0 | Boss walls per E-Z LOK/PEM guide (not retrieved) |

Rough minimum internal volume:
- Cameras 59 cm3 + compute 77 cm3 + battery 206 cm3 = about 340 cm3.
- About 450 cm3 with cables and air.
- This is not a layout; it is only a floor for the concept work.

## Open questions (in order)

1. **SoM power in each mode.** Not published, and the biggest uncertainty for battery and heat. Measure it on a CM5 + IO board.
2. **IMX678 on Rockchip.**
   - Is there a driver?
   - Can camera B run 4K30 on the 2-lane port? That needs about 1.25 Gbit/s per lane before overhead.
   - The fallback is a SoM that exposes two 4-lane CSI ports.
3. **Real VFOV, distortion and entrance-pupil position of the 118H lens.** These drive the window size and the tilt.
4. **CM5 details**: height and B2B mated height, mass, and the module's own input-voltage spec.
5. **Wi-Fi**: the A8 module's power, and the antenna connector mismatch (A8 has MHF4, the FXP830 has U.FL).
6. **RM520N-GL data-mode power** (5G option).
7. **Missing data**: antenna metal keep-out, insert boss sizes, vent hex size.
8. **Missing parts**: the USB-PD controller, 2S protection and fuel gauge are not chosen.
