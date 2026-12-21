# HAUK · Power and sealed cooling

**Engineering estimates only.** Neither housing has a measured runtime, temperature limit or ingress rating. Start with dual capture and hardware encoding. Defer heavy inference and bulk upload until after the match if they threaten recording.

## Energy decision

Example design goal of 150 minutes includes setup, both halves, the interval and finalisation. Replace every example input with a measurement or a supplier guarantee before selecting cells.

Assume a protected 4S1P pack of four 3.6 V, 5 Ah cells (72 Wh nominal). Allow 80% accessible energy at the pack terminals after aging, cutoff and conditions, hold 15% of that back and assume 90% conversion. This gives **44.06 Wh at the rails**, or **17.63 W average** for 150 minutes. Measure boot, idle, recording, radio and shutdown separately. Add each mode's rail watts × hours, including both IMX415s, RK3588, memory, storage, audio, controls and radios. Check peak input current separately at minimum loaded pack voltage and worst conversion efficiency.

| Assumed rail load including SoC | SoC share | Time to reserve | Nominal pack for 150 min | Heat to reject | Maximum plate-to-air resistance |
|---|---|---|---|---|---|
| 14 W | 6 W | 3.15 h | 57.2 Wh | 19.8 W | 1.67 K/W |
| 20 W | 8 W | 2.20 h | 81.7 Wh | 26.4 W | 1.10 K/W |
| 24 W | 10 W | 1.84 h | 98.0 Wh | 30.9 W | 0.81 K/W |

These are load scenarios. Actual RK3588 draw and pack capacity are unknown. The 86 × 76 × 22 mm pack envelope is especially tight. Verify wrapped cells, welds, fuse, BMS, pads, strain relief, sensor and XT30 lead against a supplier drawing and dummy pack before tooling. Revisit the bay if the protected pack needs more room.

## Heat path and test

Run a compliant thermal interface from the SoC to a supported conductive spreader and exposed sealed metal surface. Control pad compression with hard stops. Confirm contact at both tolerance extremes and protect the board from clamp load. Keep the pack off this path using an insulating divider and separate supports. Include regulator and radio hot spots. Preserve antenna clearance. A pressure vent provides no dependable cooling.

- **Arc** — verify that the proposed heat spreader can dissipate the load in still air. Increase exposed conductive area or reduce compute if it fails.
- **Ridge** — test upright with the real rib orientation, pole bracket and dirt accumulation. Check the battery interface for heat bridges. Rib area alone cannot establish performance.

Table assumptions are 35 °C ambient, 800 W/m² sunlight on 0.020 m² projected area with 20% absorption, 1 W pack heating, 2 K/W die-to-plate and an illustrative 80 °C die target. These are screening values, not device ratings. Replace the target with the lower of the approved chip limit and throttle threshold, less a qualified margin.

- Heat load = rail watts / efficiency + internal pack heating + sunlight × area × absorptance.
- Maximum plate temperature from die budget = die target − SoC watts × die-to-plate resistance.
- Maximum plate-to-air resistance = (maximum plate temperature − ambient) / heat load.

This steady-state screen assumes one heat rejection surface. It cannot determine cell temperature or safe touch temperature. A result of `null` means no positive passive resistance meets the assumed die budget.

## Release gates for both designs

1. **Charging.** Use a qualified protected pack with balancing, fuse, cell temperature sensing and independent hardware shutdown. The two-pin XT30 carries power only. Provide a separate thermal interlock or verified pack-side thermal protection plus a charger temperature sensor. Inhibit charge on missing or faulty sensing. Validate PD negotiation, fallback current, cell-specific CC/CV limits and fault cutoffs with the supplier. Hardware must prevent charging while recording. Charge only when dry, in shade and after the cells cool into the approved charging range.
2. **Recording.** Test sealed production-intent builds in still air and simulated sun at the hottest intended ambient, then cold-start under the lowest intended conditions. Use a pack at the qualification end-of-life capacity. Log pack Wh, voltages, die, plate, hottest cell, charger, ambient, throttling and frame timestamps. Run the full mission, then repeat on a suitable supply through thermal equilibrium. Include worst radio and inference loads. Require intact files, no thermal throttling or missing frames, the specified energy reserve, and all cell, component and touch temperatures inside approved limits with margin.
3. **Faults.** Demonstrate safe shutdown before pack cutoff. Test failed sensors, brownout, interrupted PD and failed heat contact on a controlled fixture with a battery simulator. Prove temperature cutoffs independently of software. Repeat leak and recording tests after thermal cycling and service.

From this directory run `python power.py`, `python power.py --rails-w 14 --soc-w 6` or `python power.py --rails-w 24 --soc-w 10`. Use `python power.py --help` for overrides. Run `python -m unittest -v test_power` for arithmetic and input checks.
