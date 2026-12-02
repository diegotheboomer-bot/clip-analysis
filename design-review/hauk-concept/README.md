# Hauk design handoff for Claude

This handoff includes the current product website source and a reference to the camera enclosure used in its 3D views. Review it against the current repository design and explain the trade-offs before proposing implementation changes.

## Start here

- Read the repository AGENTS.md and the three OVERNIGHT_REPORT files.
- Open website/index.html through a static server to see the site. From this handoff directory run python -m http.server 5173 --directory website and open http://localhost:5173.
- website/app.js contains the interactive camera viewer, exploded component layout and linked synthetic football demonstration. website/style.css controls the layout and responsive sizes.
- The hero, header, footer and demo logo use the original SVG assets from pitchcam/brand. The files are copied verbatim into website/assets.
- The site matches the published design at https://hauk-camera-concept.skillfulkumquat.chatgpt.site, source revision d7b547fdb1eac824f88ced2f116174910829e65d.

## Camera references

The web viewer uses the existing v5 enclosure from hardware/camera_case_v5.scad and its body, lid and tray STL files. website/assets/hauk.glb is the corresponding display model. This handoff's camera geometry is the current v5 geometry. Simplified camera boards, compute board and battery proxies are added in website/app.js for presentation. They have not been verified as a buildable assembly.

renders/Hauk-design-angles.jpg shows the current enclosure and latch close-up. MECHANICAL_REVIEW.md contains measured latch clearance, selected vent ray checks and open questions for an ASA prototype. The stand shown in the fallback render is approximate, with a conceptual mounting adapter.

## What to compare

1. Compare the website to the current product presentation for visual hierarchy, authentic branding, mobile layout, 3D framing, motion and usability. Check the original logo rather than redrawing it.
2. Compare the v5 enclosure to hardware/camera_case_v4.scad if evaluating the mechanical design. Measure the fit, latch root strain, gasket compression, vent ingress paths, print orientation and component clearances. Distinguish geometric checks from physical tests.
3. Identify which design is better for each intended use and list specific changes. Keep the 3D camera proportionate to the page and preserve the original Hauk artwork.
4. The player movement and 2D pitch are generated from shared synthetic coordinates. Actual match footage and calibrated tracking have yet to be integrated. The owner has asked about using real images, and that choice remains unresolved.
5. The managed preview relay was unavailable. JavaScript syntax, source asset identity, GLB loading and mathematical framing checks passed, while browser layout and phone interaction need verification.
6. Hardware changes remain subject to the owner's design choice. Read the repo instructions before editing or publishing.

## Copyable request

Review design-review/hauk-concept and compare it with our current design. Read AGENTS.md and the overnight reports first. Check the website on desktop and iPhone sizes, verify that it uses our real HAUK logo, and assess whether the 3D scale and motion improve the presentation. If reviewing the enclosure, compare v5 with v4 and use MECHANICAL_REVIEW.md to assess the ASA latches, gasket compression and vents. Give a clear verdict with measured evidence and recommended changes. State which conclusions still require a physical print or real match footage.
