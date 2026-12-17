"""Load the real HAUK brand SVGs (pitchcam/brand/) as shapely polygons.

Nothing is redrawn: the SVG path data is parsed (svgelements, transforms
applied) and sampled finely so the outline stays smooth at any size.
"""
import os
import numpy as np
import svgelements as se
from shapely.geometry import Polygon, MultiPolygon
from shapely.ops import unary_union

BRAND = os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", "pitchcam", "brand")


def _subpaths(path, step):
    """Yield closed point rings for every sub-path (sampled every `step` svg units)."""
    for sp in path.as_subpaths():
        pts = []
        for seg in se.Path(sp):
            if isinstance(seg, se.Move):
                continue
            L = seg.length(error=1e-3) if hasattr(seg, "length") else 0
            n = max(2, int(np.ceil(L / step)))
            for t in np.linspace(0, 1, n, endpoint=False):
                p = seg.point(t)
                pts.append((p.x, p.y))
        if len(pts) >= 3:
            yield np.array(pts)


def _rings_to_polys(rings):
    """Even-odd fill: nest rings by containment (holes inside shells)."""
    polys = [Polygon(r).buffer(0) for r in rings]
    polys = [p for p in polys if p.area > 0]
    polys.sort(key=lambda p: -p.area)
    depth = []
    for i, p in enumerate(polys):
        d = sum(1 for q in polys[:i] if q.contains(p.representative_point()))
        depth.append(d)
    out = None
    for p, d in zip(polys, depth):
        if out is None:
            out = p
        elif d % 2 == 0:
            out = out.union(p)
        else:
            out = out.difference(p)
    return out


def load(name, fills=None, step=4.0):
    """Return {fill_colour: shapely geometry} in SVG user units, y down flipped to y up."""
    svg = se.SVG.parse(os.path.join(BRAND, name))
    groups = {}
    for el in svg.elements():
        if isinstance(el, se.Path) and len(el) > 0:
            fill = str(el.fill) if el.fill is not None else "none"
            rings = list(_subpaths(el, step))
            g = _rings_to_polys(rings)
            if g is None:
                continue
            groups.setdefault(fill, []).append(g)
        elif isinstance(el, se.Rect):
            groups.setdefault("rect:" + str(el.fill), []).append(
                Polygon([(el.x, el.y), (el.x + el.width, el.y), (el.x + el.width, el.y + el.height), (el.x, el.y + el.height)]))
    out = {}
    H = svg.height
    for k, gs in groups.items():
        g = unary_union(gs)
        # flip y (SVG y grows down)
        from shapely import affinity
        g = affinity.scale(g, 1, -1, origin=(0, H / 2))
        out[k] = g
    return out, (svg.width, svg.height)


def fit(geom, width=None, height=None, center=(0, 0), bounds=None):
    """Scale geometry (uniformly) to a target width or height (mm) and centre it."""
    from shapely import affinity
    minx, miny, maxx, maxy = bounds if bounds else geom.bounds
    w, h = maxx - minx, maxy - miny
    s = width / w if width else height / h
    g = affinity.translate(geom, -(minx + maxx) / 2, -(miny + maxy) / 2)
    g = affinity.scale(g, s, s, origin=(0, 0))
    return affinity.translate(g, *center), s


if __name__ == "__main__":
    for n in ["hauk-icon.svg", "hauk-wordmark-mono.svg"]:
        g, size = load(n)
        for k, v in g.items():
            print(n, k, v.geom_type, round(v.area), [round(b) for b in v.bounds])
