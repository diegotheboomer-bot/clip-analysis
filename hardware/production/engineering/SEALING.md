# HAUK · Outdoor sealing brief

**Design targets are IP66 and IP67 under IEC 60529. No rating has been established.** Test the complete production build for dust, powerful water jets and temporary immersion separately. Recording configuration means all covers fitted, dock disconnected, no external cables. Power down, dry and inspect before charging or opening. No underwater operation, saltwater, steam-cleaning or pressure-washing claim.

## Choose the water boundary

| | ARC | RIDGE |
|---|---|---|
| Main joint | One 3 mm wide silicone foam perimeter with 0.60 mm closed gap. Specify bonded sealing washers for all eight base screws and hard stops for the seam. | 0.90 mm closed gap with compression bushings. Seal the lid fasteners individually. They sit inside the gasket. Drain TPU end guards to the exterior. |
| Battery | Workshop replacement breaks the main seal. Fit a new gasket, inspect screw seals and leak-test before return. | Four screws compress the rear door gasket to 0.80 mm. Require flat lower jambs across the corner fillets. Validate the potted electrical crossing and bay pressure strategy. Test after repeated pack changes. |
| Cooling | Qualify the perimeter bond between the recessed aluminium heat plate and polymer over heat cycles. Control adhesive thickness, pretreatment and cure. | Clamp the finned spreader onto its own continuous seal. Stop the clamp mechanically. Keep thermal interface pressure independent of water seal preload. |
| Optics | Validate retainer preload against each 0.60 mm installed face ring under the integral lip. Inspect both panes for edge damage and distortion. | Specify preload and stops for the 0.80 mm face seal. Verify the separate barrel-to-shell annulus against housing ovality and temperature. |

The dimensions above are nominal, installed CAD allocations. A zero-clearance CAD fit does not stop water. Fewer user-opened seals favour ARC for wet pitches. RIDGE requires a service test after dirt, repeated opening and a pinched-seal fault check. Do not promise that its electronics remain dry with an open door until the bulkhead passes independently.

## Critical drawing checks

- **ARC** — The 3 mm wide sealing strip must remain fully supported around the curved perimeter. The amber trim must never hold the joint open. Require a witness print of clamp contact at the longest spans between fasteners.
- **RIDGE** — A 0.25 mm radial allowance between bezel and bore is too little to assume an off-the-shelf gasket. Specify a controlled bonded or overmoulded seal, or resize the gland. The indicated 0.2 mm lid bolt caps need a continuous sealing land or an independent under-head seal. Leak-test the finished closure after fitting caps.
- **Both** — Record retained preload after ageing. Screen for local gaps under oblique light and map the seal contact pattern on sacrificial parts before qualification.

## Release requirements for both designs

- Keep uninterrupted seal lands free of ejector marks, mould split lines, sink and paint. Use controlled hard stops. Measure the closed gap at corners and midway between screws with the mount loaded. Document torque, sequence, fastener locking and seal replacement.
- Seal each ARC charging pad through the wall. Qualify the entire perimeter of RIDGE’s dock insert and each pin. Block wicking along cable strands. Recess and drain the dock face. Keep contacts de-energized until dry, correctly aligned and identified. Test wet insertion, contamination, corrosion and reverse contact faults on protected test fixtures.
- Make ARC’s key and LED ring a single sealed diaphragm. Retain the intact roof behind RIDGE’s piezo. Check leak rate while actuating. Isolate through-fasteners from the dry cavity.
- Bond the acoustic membrane to a clean flat annulus behind a drainable splash guard. Specify water entry pressure and acoustic response before and after wetting. Size a hydrophobic pressure vent for each isolated cavity or qualify that cavity for the full differential. Never rely on a microphone patch for airflow without vendor data. A pressure vent cannot manage cell failure. Require a separate pack fault and emergency relief review.
- Assemble dry. Control trapped humidity and residue. Test cold glass for internal fog during sun-to-rain transitions and monitor humidity during cooldown. Check image sharpness and stitch alignment before and after. Keep exterior drainage outside the seal.

## Calculations for tooling review

For free gasket thickness `t` and assembled gap `g`, compression is `1 − g/t`. Check the full tolerance stack at every location.

- Minimum compression = `1 − g_max/t_min`.
- Maximum compression = `1 − g_min/t_max`.

ARC's proposed 0.80 mm foam in a 0.60 mm gap gives 25% nominal. **Sensitivity example only** — assuming ±0.05 mm on each gives 13.3–35.3%. Obtain supplier limits, compression-force curves and aged recovery. Include warpage, thermal expansion, clamp flex and creep. RIDGE needs a free thickness for each seal before squeeze can be calculated. Use supplier gland-fill limits for solid elastomer seals. For each interface verify clamp load exceeds gasket compression force plus differential pressure over the projected opening, thermal pad reaction and external loads. Confirm margins for joint deflection and preload loss.

**Pressure example only** — with blocked vents, a fixed air volume cooling from 50 °C at 101.3 kPa to 15 °C would draw about 11 kPa inward by the ideal gas law. A metre of fresh water adds about 9.8 kPa. Check combined differential against the weakest membrane, bond and deflected seal. This scenario is a design check, separate from the standard immersion test.

## Verification and release

Use [the checklist](ingress-checklist.csv) with serial numbers, build revision, seal lots, conditioning, measured results, photos and signed disposition. Start with inert pack and electronics surrogates. Test powered recording separately on safe fixtures. Use production materials and tooling for qualification. Printed mock-ups establish fit only.

Set the factory dry leak-test limit by correlation to passed and deliberately leaking assemblies. Control vent masking, stabilization, fixture volume and temperature. Verify membrane function after unmasking. Screen every finished unit and every serviced unit. Obtain independent laboratory reports for each configuration before making claims.

References · [IEC 60529 consolidated edition](https://webstore.iec.ch/en/publication/2452) · [Parker O-Ring Handbook ORD 5700](https://www.parker.com/content/dam/Parker-com/Literature/O-Ring-Division-Literature/ORD-5700.pdf). Use the lab's applicable edition and the selected seal supplier's own data.
