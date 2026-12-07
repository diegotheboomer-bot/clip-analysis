"""Hauk Pro: concept CAD of the white-and-orange camera from the owner's reference render (CadQuery).

Envelope 206 W x 218 D x 109 H mm including the mount (concept dimensions). Internal parts (board, battery,
heatsink, lenses) are placeholders: set their real sizes here and the clearances follow.
Lens yaw: Camera Module 3 Wide is 102 deg horizontal (official spec). Yaw +-42 deg gives 186 deg in total with
18 deg overlap in the middle for stitching. Change LENS_YAW / LENS_HFOV for other cameras.

Run: python3 hauk_pro_concept.py OUT_DIR
"""
import math, os, sys
import cadquery as cq

LENS_HFOV, LENS_YAW = 102.0, 42.0
FACE_YAW = 22.0      # the two face halves turn outward a little (goggle look)
WALL = 2.5
MOUNT_H = 28.0       # tripod mount under the body
# body sections front -> rear: (y, width, height, bottom z). Top dome peaks mid-body and slopes to the nose.
SECTIONS = [(-109, 196, 62, 34), (-95, 206, 72, 30), (-50, 200, 79, 29), (0, 180, 81, 28),
            (50, 150, 76, 29), (90, 110, 64, 33), (104, 74, 48, 40), (109, 30, 24, 50)]
BATT = dict(size=(90, 60, 22), at=(0, -25, 43), kg=0.35)     # placeholder pack (behind the gasket wall)
BOARD = dict(size=(100, 75, 1.6), at=(0, -20, 60), kg=0.06)
SINK = dict(size=(100, 30, 3), at=(0, 68, 66), kg=0.15)      # aluminium plate, fins hang into the air duct
DUCT_Y = (52, 84)    # air duct across the rear, intake on the left, exhaust on the right
VENT_X, VENT = 52.0, (36.0, 8.0)


def section(y, w, h, zb, n=3.2, k=56):
    pts = []
    for i in range(k):
        t = 2 * math.pi * i / k
        c, s = math.cos(t), math.sin(t)
        pts.append(cq.Vector(w / 2 * math.copysign(abs(c) ** (2 / n), c), y,
                             zb + h / 2 + h / 2 * math.copysign(abs(s) ** (2 / n), s)))
    return cq.Wire.assembleEdges([cq.Edge.makeSpline(pts + [pts[0]], periodic=False)])


def loft(secs, dw=0.0, dh=0.0, dz=0.0, sw=1.0, sh=1.0):
    return cq.Solid.makeLoft([section(y, w * sw + dw, h * sh + dh, zb + dz) for y, w, h, zb in secs], False)


def face_cut(shift=0.0):
    """Two vertical planes through the nose, each turned FACE_YAW outward: everything in front is removed."""
    y0, t = -109 + shift, math.tan(math.radians(FACE_YAW))
    return cq.Workplane("XY").polyline([(-200, y0 + 200 * t), (0, y0), (200, y0 + 200 * t), (200, -300), (-200, -300)]
                                       ).close().extrude(400).translate((0, 0, -100))


def build():
    outer = cq.Workplane().add(loft(SECTIONS)).cut(face_cut(4))
    inner = cq.Workplane().add(loft(SECTIONS[1:-1], dw=-2 * WALL, dh=-2 * WALL, dz=WALL))
    shell = outer.cut(inner)
    # orange frame: the first 14 mm behind the face, closed by a 4 mm front wall
    hollow = cq.Workplane().add(loft(SECTIONS, dw=-2 * WALL, dh=-2 * WALL, dz=WALL)).intersect(face_cut(18)).cut(face_cut(8))
    front = outer.intersect(face_cut(18)).cut(hollow)
    white = shell.cut(face_cut(18))
    # white goggle face, 1.5 mm proud of the frame, set higher than the frame bottom so the orange widens into a chin
    face = (cq.Workplane().add(loft(SECTIONS[:4], dw=-2 * WALL - 6, dh=-2 * WALL - 14, dz=WALL + 11))
            .intersect(face_cut(8)).cut(face_cut(2.5)))
    lenses, rings = None, None
    for s in (1, -1):
        yaw = math.radians(LENS_YAW)
        n = cq.Vector(s * math.sin(yaw), -math.cos(yaw), 0)
        org = cq.Vector(s * 62, -109 + 4 + 62 * math.tan(math.radians(FACE_YAW)), 66)
        pl = cq.Plane(origin=org.toTuple(), xDir=(math.cos(yaw), s * math.sin(yaw), 0), normal=n.toTuple())
        ring = cq.Workplane(pl).workplane(offset=-14).circle(26).circle(19).extrude(17)
        lens = (cq.Workplane(pl).workplane(offset=-14).circle(19.5).extrude(15)
                .faces(">Z").edges().fillet(4))
        rings = ring if rings is None else rings.union(ring)
        lenses = lens if lenses is None else lenses.union(lens)
        white = white.cut(cq.Workplane(pl).workplane(offset=-30).circle(19.6).extrude(40))
        face = face.cut(cq.Workplane(pl).workplane(offset=-30).circle(26).extrude(40))
        front = front.cut(cq.Workplane(pl).workplane(offset=-30).circle(19.6).extrude(40))
    # control strip recessed into the top centre
    top = 108.6  # dome top at y=-20 (between the -50 and 0 sections)
    pad = cq.Workplane("XY").center(0, -20).slot2D(92, 28).extrude(6).translate((0, 0, top - 8)).intersect(outer)
    white = white.union(pad).cut(cq.Workplane("XY").center(0, -20).slot2D(84, 20).extrude(60).translate((0, 0, top - 2)))
    button = cq.Workplane("XY").center(-18, -20).circle(7.5).extrude(3).translate((0, 0, top - 3)).edges(">Z").fillet(1.2)
    leds = None
    for i in range(4):
        l = cq.Workplane("XY").center(8 + i * 7, -20).rect(4.5, 2.2).extrude(1.2).translate((0, 0, top - 2))
        leds = l if leds is None else leds.union(l)
    # internals: gasketed wall, air duct with baffles and drain floors, heatsink fins
    wall = (cq.Workplane("XY").box(150, WALL, 62).translate((0, DUCT_Y[0] - 2, 61))
            .intersect(cq.Workplane().add(inner.val())))
    gasket = cq.Workplane("XY").box(150, 1.5, 3).translate((0, DUCT_Y[0] - 3.8, 61)).intersect(cq.Workplane().add(inner.val()))
    dl, dr = DUCT_Y
    duct = (cq.Workplane("XY").box(2 * VENT_X + 30, dr - dl, 34).translate((0, (dl + dr) / 2, 47))
            .cut(cq.Workplane("XY").box(2 * VENT_X + 26, dr - dl - 4, 30).translate((0, (dl + dr) / 2, 47))))
    vents = None
    for s in (1, -1):
        v = cq.Workplane("XY").box(*VENT, 14).translate((s * VENT_X, 74, 30))      # opening through the floor
        vents = v if vents is None else vents.union(v)
        duct = duct.cut(cq.Workplane("XY").box(VENT[0], VENT[1] + 6, 6).translate((s * VENT_X, 74, 31)))
        baffle = cq.Workplane("XY").box(VENT[0] + 8, 2, 14).translate((s * VENT_X, 66, 41))   # offset inner baffle
        drain = (cq.Workplane("YZ").polyline([(60, 33), (84, 30.5), (84, 32.5), (60, 35)]).close()
                 .extrude(VENT[0] + 8).translate((s * VENT_X - (VENT[0] + 8) / 2, 0, 0)))     # slopes down to the opening
        duct = duct.union(baffle).union(drain)
    white = white.cut(vents)
    room = cq.Workplane().add(inner.val())
    duct = duct.intersect(room)
    sx, sy, sz = SINK["size"]
    sink = cq.Workplane("XY").box(sx, sy, sz).translate(SINK["at"])
    for i in range(12):
        sink = sink.union(cq.Workplane("XY").box(1.6, sy - 4, 14).translate((-sx / 2 + 6 + i * (sx - 12) / 11, SINK["at"][1], SINK["at"][2] - 8.5)))
    sink = sink.intersect(room)
    batt = cq.Workplane("XY").box(*BATT["size"]).translate(BATT["at"])
    board = cq.Workplane("XY").box(*BOARD["size"]).translate(BOARD["at"])
    # tripod mount under the centre of mass
    m = [(white, 1.05e-6), (front, 1.05e-6), (face, 1.05e-6), (rings, 1.2e-6), (duct, 1.05e-6)]
    tot, mom = 0.0, 0.0
    for p, dens in m:
        v = p.val().Volume() * dens
        tot += v; mom += v * p.val().Center().y
    for d, p in ((BATT, None), (BOARD, None), (SINK, None)):
        tot += d["kg"]; mom += d["kg"] * d["at"][1]
    tot += 0.08; mom += 0.08 * -95   # two lens modules (estimate)
    com_y = mom / tot
    mount = (cq.Workplane("XY").center(0, com_y).rect(56, 46).extrude(8).edges("|Z").fillet(4).translate((0, 0, MOUNT_H - 8))
             .union(cq.Workplane("XY").center(0, com_y).rect(42, 42).extrude(MOUNT_H - 8).edges("|Z").fillet(6))
             .cut(cq.Workplane("XY").center(0, com_y).circle(3.2).extrude(14)))  # 1/4"-20 thread (insert)
    return dict(white=white, orange_frame=front, face=face, rings=rings, lenses=lenses, button=button, leds=leds,
                mount=mount, wall=wall, gasket=gasket, duct=duct, heatsink=sink, battery=batt, board=board), com_y


COLORS = dict(white=(.95, .95, .94), orange_frame=(.95, .45, .1), face=(.95, .95, .94), rings=(.95, .45, .1),
              lenses=(.05, .05, .06), button=(.95, .45, .1), leds=(.8, .8, .8), mount=(.08, .08, .08),
              wall=(.6, .6, .6), gasket=(.1, .1, .1), duct=(.5, .5, .55), heatsink=(.7, .72, .75),
              battery=(.2, .4, .8), board=(.1, .5, .2))

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(out, exist_ok=True)
    parts, com_y = build()
    asm = cq.Assembly()
    for k, p in parts.items():
        asm.add(p, name=k, color=cq.Color(*COLORS[k]))
        cq.exporters.export(p, os.path.join(out, f"pro_{k}.stl"), tolerance=0.2, angularTolerance=0.2)
    asm.export(os.path.join(out, "hauk_pro_concept.step"))
    bb = cq.Workplane().add([p.val() for p in parts.values()]).combine().val().BoundingBox()
    print(f"centre of mass y={com_y:.1f}; envelope {bb.xlen:.0f} x {bb.ylen:.0f} x {bb.zlen:.0f}")
    print({k: p.val().isValid() for k, p in parts.items()})
