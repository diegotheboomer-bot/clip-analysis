# Hauk Cam final: power, battery, runtime, heat (phase 1a)

The sources are in `components.json`. The biggest gap: **nobody publishes the RK3588 power while recording**, and I found no measurement of it either. So the SoM figures are one measured board plus estimates, and the "worst case" column is meant for the thermal design. Measure all modes on a CM5 + IO board before freezing the battery or the heat sink.

## Loads (at the rail, before our DC-DC losses)

| Load | Value | Source |
|---|---|---|
| SoM idle | 1.7 W | Measured on a Rock 5B (RK3588, Ethernet + eMMC only), bret.dk |
| SoM full CPU load | 11 W | Same board, stress-ng for 45 min |
| SoM NPU + CPU all busy | 11.5-14.2 W | Claim without a stated method (edgesiliconlab), unverified |
| SoM recording (2x ISP + 2x 4K30 H.265) | 5 W | **My estimate**, between idle and full load, unverified |
| SoM recording + a third encode for the live stream | 6 W | **My estimate**, unverified |
| Cameras | 0.6 W each | Leopard datasheet ("approx.") |
| LTE modem (EM05) | 3.14 W at 23 dBm (B7 952 mA); 0.08-0.10 W idle | Quectel EM05 hardware design, EM05-E table. No typical streaming value is published. |
| Wi-Fi (RTL8852BE) | 2.84 W TX max (860 mA at 3.3 V) | Advantech module with the same chip. 0.5 W "connected, little traffic" is my assumption. |
| microSD writing | ≤ 0.83 W (250 mA at 3.3 V) | One vendor's microSD 3.0 datasheet |
| Misc (PMIC, gauge, LED, MCU) | 0.3 W | Estimate |
| DC-DC (2S to 5 V / 3.3 V) | 90 % efficiency | Assumption; check on the chosen regulator |

## Modes

Battery-side power = sum of loads / 0.90.

Runtime uses usable energy:
- **New pack**: 64.0 Wh (71.1 Wh x 0.90 usable). The 0.90 is my allowance for a BMS cut-off above 2.5 V and for cold.
- **After 500 cycles**: 51.2 Wh. The cell datasheet promises ≥ 80 % of capacity then.

| Mode | Expected (W) | Worst case (W) | Runtime, expected (new / 500 cycles) | Runtime, worst (new / 500 cycles) |
|---|---|---|---|---|
| Idle (Wi-Fi AP on, cameras off) | 2.8 | 5.5 | 23 h / 18 h | 11.7 h / 9.3 h |
| Recording only | 8.7 | 18.1 | 7.4 h / 5.9 h | 3.5 h / 2.8 h |
| Recording + AI live | 15.4 | 21.6 | 4.2 h / 3.3 h | 3.0 h / 2.4 h |
| Recording + LTE live stream | 13.3 | 21.5 | 4.8 h / 3.9 h | 3.0 h / 2.4 h |
| Recording + AI + LTE stream (everything) | 18.9 | 25.0 | 3.4 h / 2.7 h | 2.6 h / 2.0 h |

How the columns are built:
- **Expected** uses the SoM estimates above (5 / 11 / 6 / 11 W), Wi-Fi 0.5 W, and LTE at its 3.14 W maximum. LTE has no typical figure, so even "expected" is pessimistic for streaming.
- **Worst case** uses the 11 W SoM full load for recording, 14.2 W for AI, and Wi-Fi at full TX.
- A 90 min match plus warm-up (about 2 h) fits in every mode, even the worst case on an aged pack (2.0 h, the bare edge).
- A guaranteed 3 h in the worst case on an aged pack would need about 25 W x 3 h / 0.72 = 104 Wh. That is over 100 Wh, so the lever is the SoM's real power, not a bigger pack.

## Battery

- **Pack**: 4x Samsung INR21700-50E in **2S2P**. That is 7.26 V nominal (5.0-8.4 V), 9.8 Ah and **71.1 Wh**. The cells weigh 278 g; the pack is about 320 g (estimate).
- **Why 2S2P**:
  - Under 100 Wh, so spares can go in cabin baggage without airline approval (IATA, FAA).
  - 2S3P would be 106.7 Wh, which needs airline approval and is limited to 2 spares.
  - 1S4P has the same energy but twice the current.
- **Cell limits**:
  - Charge 0 to 45 C, discharge -20 to 60 C.
  - Standard charge 2.45 A per cell (0.5C) to 4.2 V, taking **4 h** (datasheet).
  - Max continuous discharge 9.8 A per cell. Our worst case is about 25 W / 6 V ≈ 4.2 A per pack, or 2.1 A per cell.

## Charging

- **Standard rate**: 4.9 A into 2S at up to 8.4 V, about 41 W at the cells. At ~95 % charger efficiency (TI quotes 94.5-96.5 % for 2S at 3 A), that is about **43 W from USB-C**.
  - So a **45 W USB-PD charger gives the datasheet's 4 h**.
  - Charging while running AI needs about 65 W.
  - A 27 W supply roughly doubles the charge time (estimate: ~71 Wh / ~25 W plus the CV taper).
- **Charger**: BQ25792 takes 3.6-24 V and charges at up to 5 A. Its battery-temperature (TS/JEITA) features still need checking in its datasheet.
- **Charging heat inside the case**:
  - Charger loss is about 2.2 W at 43 W input.
  - Cell I²R is about 0.3 W at 4.9 A, using the 14 mΩ AC impedance. DC resistance is higher, so 0.3-0.7 W.
- **Charging temperature**: the cells may only charge between 0 and 45 C. A sealed box in the sun will pass that, so charging must be temperature-gated (NTC on the pack).

## Heat to dissipate (for the thermal agent)

Almost all electrical power ends up as heat inside the case. RF radiated by the modem at 23 dBm is only 0.2 W, ignored here (conservative).

| Mode | Expected heat | Worst-case heat |
|---|---|---|
| Idle | 2.8 W | 5.5 W |
| Recording only | 8.7 W | 18.1 W |
| Recording + AI | 15.4 W | 21.6 W |
| Recording + LTE stream | 13.3 W | 21.5 W |
| Everything on | 18.9 W | **25.0 W** |
| Any mode while charging at 45 W | add about 2.5-3 W | |

Where the heat sits (worst case, everything on):
- **SoM: up to 14.2 W.** Mostly in the RK3588S package, about 17 x 17 mm. Its centre is 16.5 / 33.7 mm from the CM5's left / top edges, on the top side. RAM and PMIC are on the same module.
- **Modem: 3.1 W** over its 30 x 42 mm.
- **Wi-Fi: 2.8 W** over its 22 x 30 mm.
- **DC-DC losses: about 2.5 W**, spread over the carrier.
- **Cameras: 0.6 W each**, at the lens end.
- **microSD: 0.8 W.**

Temperature limits to design to:

| Part | Range | Status |
|---|---|---|
| CM5 | 0-50 C ambient "recommended" | Radxa forum, unverified. RK3588S chip ambient limit is 80-85 C (datasheet revisions differ). |
| Wi-Fi A8 | 0-70 C | |
| EM05 modem | -30 to 70 C normal, -40 to 85 C extended | |
| Cells | 0-45 C charge, -20 to 60 C discharge | |
| Camera | not specified ("TBD") | |
| USB-C | -40 to 85 C | |
| Light pipe | -40 to 102 C | |
| Thermal pad | -40 to 200 C | |

The tightest limits are the CM5's 50 C (if that figure is real) and the cells' 45 C while charging. The sun's load on the case comes on top of the electrical heat.

## To measure first

On a Radxa CM5 + IO board with a USB-C power meter:
- idle;
- 2x 4K30 H.265 recording;
- + NPU running the player model;
- + LTE upload of a 1080p stream.

These numbers replace the estimates above, and the battery and thermal designs should be re-run with them.
