"""Hauk Cam final-product case concept, as parametric CAD (CadQuery, Apache-2.0).

Writes STEP (opens in Fusion, Onshape, SolidWorks, FreeCAD) and STL. Concept only: the board, battery pack and lens
sizes below are placeholders until the chip board and cameras are chosen. Moulding rules used: 2.5 mm walls,
1.5 degree draft so the body can come out of a mould (it opens upward), round corners.

Run: python3 hauk_dc1_concept.py OUT_DIR
"""
import math, os, sys
import cadquery as cq

W, BACK, SIDE_Y, NOSE_Y, NOSE_HALF = 180.0, 45.0, -5.0, -75.0, 20.0  # footprint (mm): front is two 45 degree facets, one camera each
H = 70.0          # body height
WALL = 2.5        # injection-moulding wall
DRAFT = 1.5       # degrees, walls flare outward toward the open top
LENS_D = 22.0     # hole for the lens (placeholder camera)
COVER_D, COVER_T = 32.0, 1.5   # replaceable lens cover: a cheap disc that clips into a recess
BATT = (76.0, 52.0, 24.0)      # swappable pack (placeholder, e.g. 2 x 21700 side by side), slides in from below
BATT_C = (0.0, 8.0)
BOARD = (100.0, 75.0)          # placeholder board, sits above the battery
SD = (26.0, 9.0)               # removable storage slot behind a door on the right side

pts = [(-W/2, BACK), (W/2, BACK), (W/2, SIDE_Y), (NOSE_HALF, NOSE_Y), (-NOSE_HALF, NOSE_Y), (-W/2, SIDE_Y)]


def footprint(off=0.0):
    w = cq.Workplane("XY").polyline(pts).close()
    return w.offset2D(off) if off else w


def body():
    b = footprint(8).extrude(H, taper=-DRAFT).faces(">Z").shell(-WALL)
    # one lens per facet, with a raised boss and the cover recess
    for s in (1, -1):
        mx, my = s * (W/2 + NOSE_HALF) / 2, (SIDE_Y + NOSE_Y) / 2
        n = cq.Vector(s, -1, 0).normalized()
        pl = cq.Plane(origin=(mx + n.x * 7.5, my + n.y * 7.5, H * 0.55), xDir=(1, s, 0), normal=n.toTuple())
        boss = cq.Workplane(pl).workplane(offset=-6).circle(COVER_D/2 + 4).extrude(9)
        b = b.union(boss)
        b = b.cut(cq.Workplane(pl).workplane(offset=-20).circle(LENS_D/2).extrude(30))
        b = b.cut(cq.Workplane(pl).workplane(offset=3 - COVER_T).circle(COVER_D/2).extrude(5))
    # battery bay: walled pocket open at the bottom, pack slides up and latches
    bx, by, bz = BATT
    bay = (cq.Workplane("XY").center(*BATT_C).rect(bx + 2 + 2*WALL, by + 2 + 2*WALL).extrude(bz + WALL)
           .cut(cq.Workplane("XY").center(*BATT_C).rect(bx + 2, by + 2).extrude(bz + 0.5)))
    b = b.union(bay).cut(cq.Workplane("XY").center(*BATT_C).rect(bx + 2, by + 2).extrude(bz))
    b = b.cut(cq.Workplane("XY").center(BATT_C[0], BATT_C[1] - by/2 - 1).rect(14, 4).extrude(6))  # latch notch
    # board posts (M2.5) above the battery
    for x in (-BOARD[0]/2 + 4, BOARD[0]/2 - 4):
        for y in (-BOARD[1]/2 + 4, BOARD[1]/2 - 4):
            b = b.union(cq.Workplane("XY").center(x, y).circle(3.5).extrude(bz + WALL + 6)
                        .faces(">Z").workplane().hole(2.2, 8))
    # 1/4"-20 tripod boss under the nose (brass insert, 7 mm hole)
    b = b.union(cq.Workplane("XY").center(0, -52).circle(8).extrude(12)).cut(
        cq.Workplane("XY").center(0, -52).circle(3.5).extrude(10))
    # removable storage: slot through the right wall with a recess for the door
    sd = cq.Plane(origin=(W/2 + 8, 15, 20), xDir=(0, 1, 0), normal=(1, 0, 0))
    b = b.cut(cq.Workplane(sd).workplane(offset=-12).rect(*SD).extrude(20))
    b = b.cut(cq.Workplane(sd).workplane(offset=-1.2).rect(SD[0] + 8, SD[1] + 8).extrude(5))
    return b


def lid():
    top = H * math.tan(math.radians(DRAFT))
    plate = footprint(8 + top).extrude(3.0).translate((0, 0, H))
    brow = cq.Workplane("XY").polyline([(-W/2 + 10, SIDE_Y), (-NOSE_HALF, NOSE_Y - 6), (NOSE_HALF, NOSE_Y - 6),
                                        (W/2 - 10, SIDE_Y)]).close().extrude(3.0).translate((0, -14, H))
    tongue = footprint(8 + top - WALL - 0.4).extrude(4).cut(footprint(8 + top - WALL - 2.4).extrude(4)).translate((0, 0, H - 4))
    return plate.union(brow).union(tongue)


def parts():
    bx, by, bz = BATT
    pack = (cq.Workplane("XY").box(bx, by, bz, centered=(True, True, False)).edges("|Z").fillet(3)
            .union(cq.Workplane("XY").box(bx + 6, by + 6, 3, centered=(True, True, False)).translate((0, 0, -3)))
            .translate((BATT_C[0], BATT_C[1], 0)))
    cover = cq.Workplane("XY").circle(COVER_D/2 - 0.2).extrude(COVER_T)
    door = cq.Workplane("XY").rect(SD[0] + 7.6, SD[1] + 7.6).extrude(1.2)
    return pack, cover, door


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(out, exist_ok=True)
    b, l = body(), lid()
    pack, cover, door = parts()
    asm = (cq.Assembly().add(b, name="body", color=cq.Color(0.79, 0.8, 0.82))
           .add(l, name="lid", color=cq.Color(0.96, 0.96, 0.95))
           .add(pack, name="battery_pack", color=cq.Color(0.95, 0.55, 0.16)))
    asm.save(os.path.join(out, "hauk_dc1_concept.step"))
    for name, s in (("body", b), ("lid", l), ("battery_pack", pack), ("lens_cover", cover), ("sd_door", door)):
        cq.exporters.export(s, os.path.join(out, f"dc1_{name}.step"))
        cq.exporters.export(s, os.path.join(out, f"dc1_{name}.stl"))
    print("ok", b.val().isValid(), l.val().isValid())
