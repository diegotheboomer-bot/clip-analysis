"""Shared parts, camera geometry, checks and mass properties for the Hauk Cam
final-unit concept studies.

Coordinates (mm): +Y forward (towards the pitch), +X to the right when you
stand behind the unit, +Z up.  Origin = centre of the mount face (bottom).

Every internal size here is a planning envelope (component research is done
by another agent) with ~10 % growth room.  Values marked EST are estimates.
"""
import math
import numpy as np
import cadquery as cq
import trimesh

# ---------------------------------------------------------------- optics
YAW = 42.5          # deg each camera is yawed off the centre line (brief: +-40..45)
TILT = 25.0         # deg optical axes look down (EST: 4-10 m mast, see CONCEPTS.md)
HFOV = 115.0        # deg horizontal FOV of the wider lens option (brief: 105-115)
ASPECT = 9 / 16     # sensor aspect (EST: 16:9 video sensor)
FOV_MARGIN = 4.0    # deg added all round for tolerance, flare and lens choice
AP_R = 8.0          # mm radius of the lens front clear aperture (EST, M12 wide lens)

# ---------------------------------------------------------------- parts (EST)
CAM_BOARD = 42.0    # 38 mm board + 10 %
CAM_DEPTH = 32.0    # board back to lens front vertex
LENS_D = 18.0       # M12 barrel / front element housing
CARRIER = (110.0, 77.0)   # 100 x 70 + 10 %
FIN = dict(w=120.0, h=80.0, base=4.0, fin=20.0, pitch=8.0, t=1.8)  # thermal agent sizes it

# battery: four 21700 cells (21.7 dia x 70.x long, EST from the brief).
# NOTE: the brief's "92 x 48 x 24" only holds TWO cells side by side.
CELL_D, CELL_L = 21.7, 70.5
PACK_FLAT = (92.0, 80.0, 26.0)     # 4 cells in a row, flat  (w, d, h) EST incl. housing
PACK_BLOCK = (50.0, 50.0, 88.0)    # 2 x 2 block, cells vertical EST incl. housing

DENS = dict(asa=1.07, pc=1.20, al=2.70, glass=2.50, steel=7.9, cellpack=2.75,
            pcb=1.85, tpe=1.1)    # g/cm3; cellpack: 21700 cell ~68-70 g / 26 cm3 (EST)


def rot(yaw_deg, tilt_deg):
    """Camera-to-world rotation: yaw about Z, then look down by tilt about the
    camera's own X axis (keeps each image's horizon level for stitching)."""
    y, t = math.radians(yaw_deg), math.radians(-tilt_deg)
    Rz = np.array([[math.cos(y), -math.sin(y), 0], [math.sin(y), math.cos(y), 0], [0, 0, 1]])
    Rx = np.array([[1, 0, 0], [0, math.cos(t), -math.sin(t)], [0, math.sin(t), math.cos(t)]])
    return Rz @ Rx


def loc(origin, R):
    """cadquery Location from origin + 3x3 rotation."""
    m = np.eye(4)
    m[:3, :3] = R
    m[:3, 3] = origin
    gp = cq.occ_impl.geom.gp_Trsf()
    gp.SetValues(*m[0], *m[1], *m[2])
    return cq.Location(gp)


def place(shape, origin, R):
    return shape.moved(loc(origin, R))


# ---------------------------------------------------------------- FOV
def fov_dirs(n=24, margin=FOV_MARGIN):
    """Unit ray directions (camera frame, +Y = optical axis) along the image
    border for an f-theta (equidistant) wide lens, with an angular margin."""
    k = math.radians(HFOV / 2 + margin)  # angle at the image's horizontal edge
    pts = []
    a = ASPECT
    border = ([(u, a) for u in np.linspace(-1, 1, n)] + [(1, v) for v in np.linspace(a, -a, n // 2)]
              + [(u, -a) for u in np.linspace(1, -1, n)] + [(-1, v) for v in np.linspace(-a, a, n // 2)])
    for u, v in border:
        r = math.hypot(u, v)
        th = k * r
        ph = math.atan2(v, u)
        pts.append((math.sin(th) * math.cos(ph), math.cos(th), math.sin(th) * math.sin(ph)))
    return np.array(pts)


def fov_envelope(origin, R, length=260.0, ap_r=AP_R):
    """Convex envelope of every ray that can enter the lens: the front clear
    aperture swept along the FOV border directions.  Returned as a trimesh in
    world coordinates (conservative: convex hull)."""
    d = fov_dirs()
    ring = np.array([(ap_r * math.cos(a), 0, ap_r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 24, endpoint=False)])
    pts = [ring]
    for di in d:
        pts.append(ring + di * length)
    P = np.vstack(pts) @ R.T + np.asarray(origin)
    return trimesh.convex.convex_hull(P)


def fov_surface(origin, R, length=260.0):
    """Thin visual cone (apex at the lens) for renders."""
    d = fov_dirs(n=40)
    V = np.vstack([[0, 0, 0], d * length]) @ R.T + np.asarray(origin)
    n = len(d)
    F = [[0, 1 + i, 1 + (i + 1) % n] for i in range(n)]
    return V, np.array(F)


# ---------------------------------------------------------------- components
def camera_module():
    """Camera board + M12 holder + lens, in camera frame (lens front vertex at
    origin, optical axis +Y).  Returns dict of named solids."""
    b = CAM_BOARD
    pcb = cq.Workplane("XZ").rect(b, b).extrude(1.6).translate((0, -CAM_DEPTH + 4.0 + 1.6, 0))
    back = cq.Workplane("XZ").rect(b - 10, b - 10).extrude(4.0).translate((0, -CAM_DEPTH + 4.0, 0))
    holder = (cq.Workplane("XZ").rect(22, 22).extrude(13.0).edges("|Y").fillet(2.0)
              .translate((0, -CAM_DEPTH + 4.0 + 1.6 + 13.0, 0)))
    barrel = (cq.Workplane("XZ").circle(LENS_D / 2).extrude(CAM_DEPTH - 4.0 - 1.6 - 13.0 + 2.0)
              .translate((0, -1.0 + 0.0, 0)).translate((0, 0, 0)))
    barrel = cq.Workplane("XZ").circle(LENS_D / 2).extrude(13.4).translate((0, -0.6, 0))
    barrel = barrel.faces(">Y").edges().chamfer(1.0)
    glass = cq.Workplane("XZ").circle(AP_R).extrude(0.6).translate((0, 0.0, 0))
    return dict(cam_pcb=pcb.val(), cam_back=back.val(), cam_holder=holder.val(),
                cam_barrel=barrel.val(), cam_glass=glass.val())


def carrier_board():
    """Main carrier with SoM, M.2 modem and SD/USB area. Board in XZ plane,
    components on +Y side (front), SoM on -Y side (towards the fin plate)."""
    W, H = CARRIER
    pcb = cq.Workplane("XZ").rect(W, H).extrude(1.6)          # y in [-1.6, 0]
    pcb = pcb.edges("|Y").fillet(3)
    som = cq.Workplane("XZ").rect(70, 45).extrude(5.0).translate((0, -1.6 - 0.0, 0))  # y in [-6.6,-1.6]
    som = som.translate((0, 0, 0))
    spreader = cq.Workplane("XZ").rect(40, 40).extrude(2.0).translate((0, -6.6, 0))   # thermal pad stack
    modem = cq.Workplane("XZ").rect(52, 30).extrude(4.0).translate((0, 4.0 + 1.0, H / 2 - 22))
    conn = cq.Workplane("XZ").rect(80, 10).extrude(8.0).translate((0, 8.0, -H / 2 + 10))
    return dict(pcb=pcb.val(), som=som.val(), pad=spreader.val(), modem=modem.val(), conn=conn.val())


def fin_plate(w=FIN["w"], h=FIN["h"], base=FIN["base"], fin=FIN["fin"], pitch=FIN["pitch"], t=FIN["t"],
              flange=7.0, r=6.0):
    """Aluminium fin plate in the XZ plane; base at y in [-base, 0] facing -Y
    (fins grow towards -Y).  Fins vertical (run along Z).  Flange carries the
    O-ring seal to the plastic shell."""
    plate = (cq.Workplane("XZ").rect(w + 2 * flange, h + 2 * flange).extrude(-base)
             .edges("|Y").fillet(r))
    n = int((w - t) // pitch) + 1
    xs = [-(n - 1) * pitch / 2 + i * pitch for i in range(n)]
    fins = None
    for x in xs:
        f = (cq.Workplane("XZ").center(x, 0).rect(t, h).extrude(-fin).translate((0, base, 0))
             .translate((0, 0, 0)))
        f = cq.Workplane("XZ").center(x, 0).rect(t, h).extrude(fin).translate((0, -base - fin, 0))
        f = f.edges(">Y or <Y").edges("|Z").fillet(t / 2 - 0.05) if False else f
        fins = f if fins is None else fins.union(f)
    return plate.translate((0, base, 0)).union(fins).translate((0, -base, 0)).val(), n


def battery_flat():
    """4 x 21700 in a row, cells along Y. Sealed pack housing."""
    w, d, h = PACK_FLAT
    body = cq.Workplane("XY").rect(w, d).extrude(h).edges("|Z").fillet(4).edges(">Z or <Z").fillet(2)
    cells = None
    for i in range(4):
        x = -1.5 * (CELL_D + 0.6) + i * (CELL_D + 0.6)
        c = cq.Workplane("XZ").center(x, h / 2).circle(CELL_D / 2).extrude(CELL_L / 2, both=True)
        cells = c if cells is None else cells.union(c)
    return body.val(), cells.val()


def battery_block():
    """2 x 2 block of 21700, cells vertical (Z)."""
    w, d, h = PACK_BLOCK
    body = cq.Workplane("XY").rect(w, d).extrude(h).edges("|Z").fillet(6).edges(">Z or <Z").fillet(2)
    cells = None
    for sx in (-1, 1):
        for sy in (-1, 1):
            c = (cq.Workplane("XY").center(sx * (CELL_D / 2 + 0.4), sy * (CELL_D / 2 + 0.4))
                 .circle(CELL_D / 2).extrude(CELL_L).translate((0, 0, (h - CELL_L) / 2)))
            cells = c if cells is None else cells.union(c)
    return body.val(), cells.val()


def mount_insert(depth=12.0):
    """Brass/steel insert with 3/8"-16 outer and 1/4"-20 adapter (EST size)."""
    return cq.Workplane("XY").circle(8.0).extrude(depth).val()


# ---------------------------------------------------------------- meshes
def tess(shape, tol=0.03, ang=0.08):
    """Fine tessellation (no visible facets at render size)."""
    if isinstance(shape, cq.Workplane):
        shape = shape.val()
    v, f = shape.tessellate(tol, ang)
    V = np.array([(p.x, p.y, p.z) for p in v], dtype=float)
    F = np.array(f, dtype=np.int64)
    return V, F


def to_tm(shape, tol=0.1, ang=0.2):
    V, F = tess(shape, tol, ang)
    m = trimesh.Trimesh(V, F, process=True)
    m.merge_vertices()
    return m


def overlap_volume(a, b):
    """Exact-ish intersection volume between two solids (OCC boolean)."""
    try:
        sa = a.val() if isinstance(a, cq.Workplane) else a
        sb = b.val() if isinstance(b, cq.Workplane) else b
        r = sa.intersect(sb)
        return r.Volume()
    except Exception as e:  # pragma: no cover
        return float("nan")


def mesh_overlap(m1, m2):
    """Intersection volume of two meshes with manifold3d (for FOV checks)."""
    import manifold3d as mf
    def M(m):
        return mf.Manifold(mf.Mesh(np.asarray(m.vertices, dtype=np.float32), np.asarray(m.faces, dtype=np.uint32)))
    try:
        r = M(m1) ^ M(m2)
        return r.volume()
    except Exception:
        return float("nan")


def solid_from_mesh(m):
    """OCC solid from a closed convex trimesh (used for FOV envelopes)."""
    faces = []
    for tri in m.faces:
        pts = [cq.Vector(*m.vertices[i]) for i in tri]
        w = cq.Wire.makePolygon(pts + [pts[0]])
        faces.append(cq.Face.makeFromWires(w))
    sh = cq.Shell.makeShell(faces)
    return cq.Solid.makeSolid(sh)


def mass_props(parts):
    """parts: list of (name, solid, density g/cm3). Returns total g and CoG (mm)."""
    tot, mom = 0.0, np.zeros(3)
    rows = []
    for name, s, rho in parts:
        if s is None:
            continue
        sh = s.val() if isinstance(s, cq.Workplane) else s
        vol = sh.Volume() / 1000.0  # cm3
        c = sh.Center() if not hasattr(sh, "centerOfMass") else cq.Shape.centerOfMass(sh)
        m = vol * rho
        tot += m
        mom += m * np.array([c.x, c.y, c.z])
        rows.append((name, round(vol, 1), round(m, 1)))
    return tot, mom / max(tot, 1e-9), rows


def projected_area(mesh, axis):
    """Silhouette area (mm2) of a mesh seen along axis 0=X (side), 1=Y (front), 2=Z (top)."""
    from shapely.geometry import Polygon
    from shapely.ops import unary_union
    keep = [i for i in range(3) if i != axis]
    P = mesh.vertices[:, keep]
    polys = []
    for f in mesh.faces:
        tri = P[f]
        a = 0.5 * abs((tri[1, 0] - tri[0, 0]) * (tri[2, 1] - tri[0, 1]) - (tri[2, 0] - tri[0, 0]) * (tri[1, 1] - tri[0, 1]))
        if a > 1e-6:
            polys.append(Polygon(tri))
    return unary_union(polys).area
