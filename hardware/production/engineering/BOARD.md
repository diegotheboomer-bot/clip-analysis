# HAUK · Custom board brief for ARC and RIDGE

**Engineering proposal for quotation.** Start with a Rockchip RK3588 soldered directly to a HAUK PCB. Use one electrical design for both shells if connector reach, heat transfer and mounting holes permit. The 90 × 62 × 1.6 mm board outline is a packaging target. Component fit, routing, unit cost and availability are unverified. No schematic, routed board, production BOM or fabrication data is released.

**Shared mechanical datum.** Four Ø3.0 mm clearance holes on 80 × 52 mm pitch, centred at (±40, ±26) mm relative to the PCB centre. Reserve washer and standoff keep-outs on both sides. RK3588 has a 23 × 23 mm FCBGA1088L package with 0.65 mm ball pitch. The modelled 3.4 mm package height is provisional. Get the footprint and assembled height tolerances from Rockchip before PCB layout or thermal tooling.

**First purchase decision.** Have an RK3588 design partner demonstrate both exact camera modules on a development platform before commissioning layout. Require access to the current reference schematic, pin multiplexing and power guides, memory qualification list, Linux board support package (BSP) and image tuning tools. Resolve shortages or licensing limits before tooling.

## Interfaces to freeze

| Function | Proposed connection and acceptance check |
|---|---|
| Capture | Two independent MIPI CSI-2 D-PHY inputs. Budget four data lanes plus clock per camera, separate I²C buses for identical addresses, reset and switched sensor supplies. Confirm the modules actually expose those lanes. Freeze flex drawing, contacts, pin order, voltage levels and bend paths per shell. |
| Timing | Require externally synchronizable IMX415 modules or change modules. Obtain written confirmation of supported mode, trigger polarity and timing. Distribute a common supported reference and matched sync signals. Common clock alone cannot guarantee matching exposures. Log both frame counters and monotonic start timestamps. Check skew with a pulsed LED across an entire hot recording, including forced drops and restarts. |
| Video | Target two 3840 × 2160 streams at 30 fps. For RAW10 the active payload per eye is 2.49 Gbit/s, about 622 Mbit/s per lane across four lanes. Use the actual sensor timing and transport overhead for PHY selection. Check both ISP pipelines, memory bandwidth, encoders, preview and storage simultaneously. |
| Compute | Start evaluation with 4 GiB LPDDR4X and 32 GB eMMC. Select an approved memory population after profiling. Place processor under the thermal interface. Provide a board support and compression limit so heat-spreader force cannot bow the BGA area. |
| Recording | Boot from eMMC. Record to high-endurance microSD behind the applicable dry service boundary. Confirm a card insertion and removal path in the chosen CAD. If inaccessible, decide on a sealed reader or higher-capacity eMMC and local export before design freeze. Test sustained writes with a nearly full card. |
| Networking | Use a dual-band Wi-Fi module on SDIO or PCIe after pin review. Preserve the radio vendor's antenna keep-out in a dielectric region. Verify simultaneous hotspot, upload and stream needs in the closed case. For first units use a phone uplink. Internal LTE needs separate USB, supply transient, SIM, antenna, thermal and radio qualification work. |
| User controls | Digital MEMS microphone on PDM or I²S behind an acoustic membrane. Use a sealed momentary button and status LED ring under a low-power controller. Stop and flush video before cutting main power. Provide independent watchdog recovery. |
| Service | Internal pads for serial console, boot recovery, rail measurements, camera timing and fixture access. Store per-unit serial, radio identifiers, lens calibration and software version. Provide signed recovery and rollback-safe updates. |

## Power and sealing

Use a professionally assembled protected 4S1P 21700 pack with balancing, fuse, independent cell-temperature cutoffs and a shrouded XT30 harness. Use pack protection even with the main board disconnected. XT30 carries power only. Request a separate keyed temperature lead for charger supervision and fail safe on sensor faults.

Route pack power through inrush and reverse-current protection to regulated system converters, then the approved Rockchip PMIC sequence. Keep raw pack voltage off external ports. **Charge only when dry and powered down.** Evaluate a TI TPS25751 PD sink in an external USB-C dock with a regulated, current-limited DC output and a BQ25798 buck-boost charger in the camera. Configure them independently. Both concepts use four sealed contacts for power, return, dock ID and enable. The mating fixtures may differ. Block battery backfeed. Keep exposed power contacts dead until correctly seated, identified and dry. Require automatic shutdown for moisture, contact separation or PD loss. Validate contact heating, corrosion, short circuits and hardware charge inhibit during recording. Treat the battery and processor as separate thermal zones. Validate the [power budget](power.py) with logged measurements.

## Supplier deliverables and gates

1. **Bench demonstration.** Deliver source and build instructions for kernel, device tree, sensor drivers, ISP tuning, MPP recording and optional RKNN inference. Stress both cameras with preview, radio traffic and battery monitoring. Preserve individual timestamps and recover playable fragments after power loss. Drop live inference before sacrificing recording. Compare converted models against the original on held-out clips.
2. **Before PCB order.** Exchange populated STEP and mounting drawings for both shells. Confirm flex and plug access, thermal tolerances and antenna clearance. Obtain a fabricator-approved stack-up, trace impedance and timing constraints, DDR and power integrity review, netlist and rule-check reports. Follow supplier skew limits, continuous return planes and connector ESD guidance. Keep switching loops away from sensor and radio paths.
3. **Pilot release.** Require editable schematics and layout, drill and fabrication drawings, placement and paste data, approved alternates, itemized quotes, BGA X-ray plan, programmed test fixture and serialized pass logs. Test camera alignment after heating, brownout recovery, RF, audio, thermal soak, charge faults and enclosure leaks. No ingress rating follows from the board design.

## Evidence and limits

- [Rockchip RK3588](https://www.rock-chips.com/a/en/products/RK35_Series/2022/0926/1660.html) lists multiple CSI-2 interfaces, H.264/H.265 encoding and a 6 TOPS NPU. Its [2025 brief, page 1](https://www.rock-chips.com/uploads/pdf/2022.8.26/191/RK3588%20Brief%20Datasheet.pdf) gives the package, pitch, memory interfaces and four-lane CSI options. The two sources describe ISP capacity differently. Simultaneous dual 4K capture and sustained inference remain unverified.
- The [Linux IMX415 driver](https://github.com/torvalds/linux/blob/master/drivers/media/i2c/imx415.c) accepts two or four lanes and exposes 10-bit Bayer. Module synchronization, lens field of view, board pinout and vendor BSP compatibility require supplier evidence.
- [TI TPS25751](https://www.ti.com/product/TPS25751) supports sink configurations. [TI BQ25798](https://www.ti.com/product/BQ25798) supports one to four cells. These are evaluation candidates.
- [Rockchip MPP](https://github.com/rockchip-linux/mpp) and [RKNN Toolkit2](https://github.com/airockchip/rknn-toolkit2) list RK3588. Confirm versions, redistribution rights and device performance independently.
- [Quotation worksheet](board-bom.csv) groups functional assemblies. Blank pricing requires supplier quotes.
