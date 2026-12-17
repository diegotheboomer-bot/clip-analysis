"""Offscreen product renders with VTK (EGL): smooth shading, studio lights,
ambient occlusion, supersampled anti-aliasing.  No facets: meshes come from
fine B-rep tessellation and get feature-angle normals (sharp edges stay
sharp, fillets and curves shade smoothly)."""
import numpy as np
import vtk
from vtk.util import numpy_support as ns
from PIL import Image, ImageDraw, ImageFont

WHITE = (0.955, 0.955, 0.945)
GREY = (0.77, 0.785, 0.80)
DARK = (0.075, 0.08, 0.09)
GLASS = (0.02, 0.025, 0.035)
ORANGE = (0.949, 0.549, 0.157)     # #f28c28
ALU = (0.72, 0.735, 0.75)
PCB = (0.09, 0.32, 0.22)
CELL = (0.20, 0.36, 0.70)
SOM = (0.55, 0.57, 0.6)

MAT = {
    "white": dict(color=WHITE, amb=0.18, dif=0.78, spec=0.22, power=28),
    "grey": dict(color=GREY, amb=0.16, dif=0.8, spec=0.16, power=22),
    "dark": dict(color=DARK, amb=0.25, dif=0.7, spec=0.45, power=55),
    "matte_dark": dict(color=(0.11, 0.115, 0.125), amb=0.25, dif=0.75, spec=0.12, power=12),
    "glass": dict(color=GLASS, amb=0.2, dif=0.4, spec=1.0, power=120),
    "orange": dict(color=ORANGE, amb=0.2, dif=0.8, spec=0.3, power=35),
    "alu": dict(color=ALU, amb=0.15, dif=0.72, spec=0.55, power=38),
    "pcb": dict(color=PCB, amb=0.2, dif=0.8, spec=0.2, power=20),
    "cell": dict(color=CELL, amb=0.2, dif=0.8, spec=0.3, power=30),
    "som": dict(color=SOM, amb=0.2, dif=0.8, spec=0.4, power=40),
    "brass": dict(color=(0.75, 0.62, 0.3), amb=0.2, dif=0.75, spec=0.6, power=50),
    "tpe": dict(color=(0.16, 0.165, 0.175), amb=0.25, dif=0.8, spec=0.08, power=8),
    "fov": dict(color=ORANGE, amb=0.6, dif=0.4, spec=0.0, power=1),
    "fov2": dict(color=(0.2, 0.55, 0.95), amb=0.6, dif=0.4, spec=0.0, power=1),
    "ghost": dict(color=GREY, amb=0.3, dif=0.6, spec=0.1, power=10),
}


def polydata(V, F, feature=38.0):
    pts = vtk.vtkPoints()
    pts.SetData(ns.numpy_to_vtk(np.ascontiguousarray(V, dtype=np.float64), deep=True))
    cells = vtk.vtkCellArray()
    F = np.asarray(F, dtype=np.int64)
    off = np.arange(0, 3 * len(F) + 1, 3, dtype=np.int64)
    cells.SetData(ns.numpy_to_vtkIdTypeArray(off, deep=True), ns.numpy_to_vtkIdTypeArray(F.ravel(), deep=True))
    pd = vtk.vtkPolyData()
    pd.SetPoints(pts)
    pd.SetPolys(cells)
    clean = vtk.vtkCleanPolyData()
    clean.SetInputData(pd)
    clean.SetTolerance(1e-7)
    clean.Update()
    nrm = vtk.vtkPolyDataNormals()
    nrm.SetInputConnection(clean.GetOutputPort())
    nrm.SetFeatureAngle(feature)
    nrm.SplittingOn()
    nrm.ConsistencyOn()
    nrm.Update()
    return nrm.GetOutput()


def actor(item):
    pd = item.get("pd") or polydata(item["V"], item["F"], item.get("feature", 38.0))
    m = vtk.vtkPolyDataMapper()
    m.SetInputData(pd)
    for pl in item.get("clip", []):
        p = vtk.vtkPlane()
        p.SetOrigin(*pl[0])
        p.SetNormal(*pl[1])
        m.AddClippingPlane(p)
    a = vtk.vtkActor()
    a.SetMapper(m)
    mat = dict(MAT[item.get("mat", "grey")])
    if "color" in item:
        mat["color"] = item["color"]
    pr = a.GetProperty()
    pr.SetColor(*mat["color"])
    pr.SetAmbient(mat["amb"])
    pr.SetDiffuse(mat["dif"])
    pr.SetSpecular(mat["spec"])
    pr.SetSpecularPower(mat["power"])
    pr.SetInterpolationToPhong()
    op = item.get("opacity", 1.0)
    pr.SetOpacity(op)
    if item.get("backface"):
        bp = vtk.vtkProperty()
        bp.SetColor(*item["backface"])
        bp.SetAmbient(0.5)
        bp.SetDiffuse(0.5)
        a.SetBackfaceProperty(bp)
    if item.get("edges"):
        pr.EdgeVisibilityOn()
        pr.SetEdgeColor(*item["edges"])
        pr.SetLineWidth(1.0)
    return a


def render(items, out, view, size=(1600, 1200), ss=2, bg=((0.93, 0.935, 0.94), (0.99, 0.99, 0.99)),
           ground=True, ssao=False, ortho=False, title=None, notes=None, scale_bar=None, light_dir=None):
    """view = dict(dir=(dx,dy,dz) from target to camera, target=(x,y,z), dist=mm, up=(0,0,1), angle=deg)"""
    ren = vtk.vtkRenderer()
    ren.SetBackground(*bg[0])
    ren.SetBackground2(*bg[1])
    ren.GradientBackgroundOn()
    acts = [actor(it) for it in items]
    bounds = np.array([a.GetBounds() for a in acts if a.GetProperty().GetOpacity() > 0.5])
    lo = bounds[:, [0, 2, 4]].min(0)
    hi = bounds[:, [1, 3, 5]].max(0)
    for a in acts:
        ren.AddActor(a)
    if ground:
        ren.AddActor(shadow_ground(acts, lo, hi, view))
    cam = ren.GetActiveCamera()
    tgt = np.array(view.get("target", (lo + hi) / 2), dtype=float)
    d = np.array(view["dir"], dtype=float)
    d /= np.linalg.norm(d)
    dist = view.get("dist", 600.0)
    cam.SetFocalPoint(*tgt)
    cam.SetPosition(*(tgt + d * dist))
    cam.SetViewUp(*view.get("up", (0, 0, 1)))
    cam.SetViewAngle(view.get("angle", 22.0))
    if ortho or view.get("ortho"):
        cam.ParallelProjectionOn()
        cam.SetParallelScale(view.get("pscale", 120.0))
    span = float(np.linalg.norm(hi - lo))
    cam.SetClippingRange(max(1.0, dist - span * 1.5), dist + span * 4)
    # studio lights (scene lights, fixed relative to the camera direction)
    ren.AutomaticLightCreationOff()
    kit = vtk.vtkLightKit()
    kit.SetKeyLightIntensity(view.get("key", 0.95))
    kit.SetKeyToFillRatio(2.6)
    kit.SetKeyToHeadRatio(3.2)
    kit.SetKeyToBackRatio(2.8)
    kit.SetKeyLightWarmth(0.53)
    kit.SetFillLightWarmth(0.48)
    kit.SetKeyLightElevation(view.get("key_el", 48))
    kit.SetKeyLightAzimuth(view.get("key_az", -25))
    kit.AddLightsToRenderer(ren)
    win = vtk.vtkRenderWindow()
    win.SetOffScreenRendering(1)
    win.AddRenderer(ren)
    W, H = size
    win.SetSize(W * ss, H * ss)
    win.SetMultiSamples(0)
    if ssao:
        basic = vtk.vtkRenderStepsPass()
        so = vtk.vtkSSAOPass()
        so.SetRadius(view.get("ao_r", 18.0))
        so.SetBias(0.15)
        so.SetKernelSize(96)
        so.BlurOn()
        so.SetDelegatePass(basic)
        ren.SetPass(so)
    ren.SetUseDepthPeeling(1)
    ren.SetMaximumNumberOfPeels(8)
    win.SetAlphaBitPlanes(1)
    win.Render()
    f = vtk.vtkWindowToImageFilter()
    f.SetInput(win)
    f.ReadFrontBufferOff()
    f.Update()
    img = f.GetOutput()
    w, h, _ = img.GetDimensions()
    arr = ns.vtk_to_numpy(img.GetPointData().GetScalars()).reshape(h, w, -1)[::-1, :, :3]
    im = Image.fromarray(arr.astype(np.uint8)).resize((W, H), Image.LANCZOS)
    if title or notes:
        annotate(im, title, notes)
    im.save(out)
    win.Finalize()
    return out


def font(sz, bold=False):
    for p in (["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"] if bold else []) + [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"]:
        try:
            return ImageFont.truetype(p, sz)
        except Exception:
            pass
    return ImageFont.load_default()


def annotate(im, title=None, notes=None):
    d = ImageDraw.Draw(im)
    W, H = im.size
    if title:
        d.text((40, 30), title, fill=(25, 27, 30), font=font(int(H * 0.034), True))
    if notes:
        y = H - 40 - len(notes) * int(H * 0.026)
        for n in notes:
            d.text((40, y), n, fill=(70, 74, 80), font=font(int(H * 0.021)))
            y += int(H * 0.026)


def grid(paths, out, cols=2, pad=8, bg=(255, 255, 255)):
    ims = [Image.open(p) for p in paths]
    w, h = ims[0].size
    rows = (len(ims) + cols - 1) // cols
    G = Image.new("RGB", (cols * w + (cols + 1) * pad, rows * h + (rows + 1) * pad), bg)
    for i, im in enumerate(ims):
        r, c = divmod(i, cols)
        G.paste(im.resize((w, h)), (pad + c * (w + pad), pad + r * (h + pad)))
    G.save(out)
    return out


def shadow_ground(acts, lo, hi, view):
    """Ground plane with a soft contact shadow: top-down silhouette of the
    opaque parts, blurred, used as the plane's texture (no SSAO banding)."""
    from PIL import ImageFilter
    zg = view.get("ground_z", lo[2] - 0.2)
    c = (lo + hi) / 2
    R = float(max(hi[0] - lo[0], hi[1] - lo[1]) * 2.2 + 200)
    N = 1024
    ren = vtk.vtkRenderer()
    ren.SetBackground(1, 1, 1)
    for a in acts:
        if a.GetProperty().GetOpacity() < 0.5:
            continue
        b = vtk.vtkActor()
        b.SetMapper(a.GetMapper())
        b.GetProperty().SetColor(0, 0, 0)
        b.GetProperty().SetAmbient(1)
        b.GetProperty().SetDiffuse(0)
        b.GetProperty().LightingOff()
        ren.AddActor(b)
    cam = ren.GetActiveCamera()
    cam.ParallelProjectionOn()
    cam.SetFocalPoint(c[0], c[1], zg)
    cam.SetPosition(c[0], c[1], hi[2] + 1000)
    cam.SetViewUp(0, 1, 0)
    cam.SetParallelScale(R)
    cam.SetClippingRange(1, 5000)
    w = vtk.vtkRenderWindow()
    w.SetOffScreenRendering(1)
    w.AddRenderer(ren)
    w.SetSize(N, N)
    w.Render()
    f = vtk.vtkWindowToImageFilter()
    f.SetInput(w)
    f.Update()
    im = f.GetOutput()
    arr = ns.vtk_to_numpy(im.GetPointData().GetScalars()).reshape(N, N, -1)[:, :, 0]
    w.Finalize()
    pil = Image.fromarray(arr.astype(np.uint8))
    px = float(N / (2 * R))
    soft = pil.filter(ImageFilter.GaussianBlur(view.get("shadow_blur", 22) * px))
    tight = pil.filter(ImageFilter.GaussianBlur(4 * px))
    a = np.asarray(soft, dtype=float) / 255
    t = np.asarray(tight, dtype=float) / 255
    dark = 1 - (0.30 * (1 - a) + 0.25 * (1 - t))
    gc = np.array(view.get("ground_color", (0.93, 0.935, 0.94)))
    rgb = (dark[:, :, None] * gc[None, None, :] * 255).clip(0, 255).astype(np.uint8)
    img = vtk.vtkImageData()
    img.SetDimensions(N, N, 1)
    sc = ns.numpy_to_vtk(rgb.reshape(-1, 3), deep=True, array_type=vtk.VTK_UNSIGNED_CHAR)
    sc.SetNumberOfComponents(3)
    img.GetPointData().SetScalars(sc)
    tex = vtk.vtkTexture()
    tex.SetInputData(img)
    tex.InterpolateOn()
    g = vtk.vtkPlaneSource()
    g.SetOrigin(c[0] - R, c[1] - R, zg)
    g.SetPoint1(c[0] + R, c[1] - R, zg)
    g.SetPoint2(c[0] - R, c[1] + R, zg)
    gm = vtk.vtkPolyDataMapper()
    gm.SetInputConnection(g.GetOutputPort())
    ga = vtk.vtkActor()
    ga.SetMapper(gm)
    ga.SetTexture(tex)
    ga.GetProperty().LightingOff()
    return ga
