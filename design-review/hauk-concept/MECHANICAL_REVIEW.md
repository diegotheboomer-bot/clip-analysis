# Hauk v5 vent and ASA latch review

This review used the existing v5 body and lid STL files and the OpenSCAD dimensions. The renders use that enclosure geometry with an approximate carbon tripod model based on Veo's official reference image. The stand is shown retracted for a useful product view. The mounting adapter is a visual placeholder. The Veo quick-mount interface requires a measured matching plate before physical compatibility can be established.

## Findings

The closed solids do not interfere at the seated position. Both hook catches engage when the lid is lifted. The current geometry still needs changes and print testing before relying on its seal.

| Rigid lid lift | Body/lid interference volume |
|---|---|
| 0.00 mm | 0 mm³ |
| 0.25 mm | 0 mm³ |
| 0.50 mm | 0 mm³ |
| 0.60 mm | 3.52 mm³ |
| 0.75 mm | 8.80 mm³ |
| 1.00 mm | 17.47 mm³ |

This sweep shows approximately 0.5 mm of vertical clearance at the catches. It tests geometric engagement only. It does not model bending, retention force, fracture, dimensional shrinkage or creep. The front screws constrain actual lid motion, so the sweep is a clearance diagnostic rather than a prediction of the whole lid's movement.

For the specified 2 mm silicone cord, 2.2 mm-deep groove and 0.8 mm tongue, the nominal seated clearance is 1.4 mm, equivalent to 30% cord compression. A local rear lift of 0.5 mm raises the clearance to 1.9 mm, leaving only 5% compression. That is a sealing concern even when the hooks still retain the lid. Gasket compression also depends on the real cord, groove shape, corners, lid flexibility and printer dimensions.

The latch is 1.5 mm thick and 12 mm wide. The hook overlaps the keeper by about 1.6 mm horizontally. Allowing 0.3 mm for release clearance gives about 1.9 mm tip deflection. A rectangular cantilever estimate, epsilon = 1.5 × thickness × deflection / free_length², gives 1.5–2.0% surface strain for an effective 17–14.5 mm free length. This is a screening calculation. The unfilleted root and FDM layer structure can increase local strain. It cannot certify a particular ASA print.

## Vent paths

Triangle/segment intersection checks on the assembled meshes gave the following results.

- Falling vertical rain above the sampled rear vent encounters the lid.
- A horizontal splash at the sampled rear opening encounters the internal louvre wall.
- An upward 45-degree segment through the rear channel, from (-25.7,-112,35) to (-25.7,-93,54) mm, encounters no solid. The passage has an open angled line of sight.
- A vertical splash through the sampled floor intake encounters the roof of its internal baffle.

These are selected geometric paths, not a spray, ingress or fluid-flow test. The hood and baffles help protect against falling rain. The angled exhaust remains vulnerable to suitably directed spray and pressure-driven droplets. The open intake ends, lid seam, lens window seals, socket gasket and printed wall porosity also require inspection. There is no established waterproof rating.

## Changes to resolve before the full print

1. Control rear lid take-up with an adjustable catch or a revised latch stop so the real gasket stays compressed. For this nominal cord setup, limiting local lift to 0.2 mm would retain approximately 20% compression. Confirm the cord maker's permitted squeeze.
2. Add a generous latch-root radius and print a hook/keeper test section. Orient the long beam axis in the layer plane where possible. Measure fit and release force on the actual ASA and printer, including shrinkage.
3. Replace the exhaust's open straight diagonal path with an offset downward-facing path or a second splash baffle, while preserving drainage and verifying cooling.
4. Cycle the ASA test section at least 50 times, then check its fit after warm exposure representative of use. This is a prototype screening plan, not a validated service-life requirement.
5. Assemble an unpowered empty enclosure with dry tissue inside and check gentle rain-like spray from relevant directions. Check the lid seam and vents separately. Run thermal testing after any vent changes.

No geometry was modified during this review.

Sources used for reference

- Veo carbon tripod overview https://support.veo.com/hc/en-us/articles/19245436434321-Introduction-to-Veo-carbon-fiber-tripods
- Veo quick-mount instructions https://support.veo.com/hc/en-us/articles/38233718982673-How-to-attach-your-Veo-Cam-to-the-tripod
- Prusa print tolerance and orientation guidance https://help.prusa3d.com/article/modeling-with-3d-printing-in-mind_164135
