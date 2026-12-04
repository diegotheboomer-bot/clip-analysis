# Hauk Cam case v4 (design B): print spec

Files (millimetres): `camera_case_v4_body.stl`, `camera_case_v4_lid.stl`, `camera_case_v4_tray.stl`.

| Part | Colour | Orientation |
|---|---|---|
| Body | light grey ASA | floor on the bed |
| Lid | white ASA | flat top face-down on the bed (no supports) |
| Tray | any ASA/PETG | flat on the bed |

Settings (for strength, not looks):
- Material: **ASA** (UV and heat resistant; PLA softens in sun and goes brittle outdoors). PETG is the fallback, not PLA.
- Walls: **5 perimeters** (0.4 mm nozzle), top/bottom **6 layers**: the walls come out almost solid, which is what makes it tough.
- Infill: **40% gyroid**.
- Layer height 0.2 mm.
- Supports: body needs tree supports set to everywhere (not build plate only) for the 8 sideways camera screw posts, plus lens/USB-C holes if flagged; none on the lid or tray.
- Enclosed printer or a brim for ASA so it doesn't warp.

Assembly notes: see `MEASUREMENTS.md` (seal with cure-in-place silicone, silicone round the lens discs, the USB-C flange and the tripod bolt).
