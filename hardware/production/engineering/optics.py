"""HAUK optical clearance checks. All dimensions in mm, +Z up and -Y forward."""
import argparse
from math import cos, radians, sin, tan
from pathlib import Path

import numpy as np
from embreex import rtcore_scene
from embreex.mesh_construction import TriangleMesh

ROOT = Path(__file__).resolve().parents[1]
HFOV, YAW, ASPECT = 75.0, radians(32.5), 16 / 9
SLOPE = tan(radians(HFOV / 2))
PUPIL = 3.0
# Pupil setback from inside surface of 2 mm window, lens body prefix
EYES = {"arc": (2.0, "Lens"), "ridge": (2.5, "Barrel")}


def axes(side):
    return np.array([[side * sin(YAW), -cos(YAW), 0],
                     [cos(YAW), side * sin(YAW), 0], [0, 0, 1]])


def pupil_center(variant, meshes, side):
    # Centre on the *built* window, so layout changes move the ray bundle too.
    setback, lens = EYES[variant]
    suffix = "L" if side < 0 else "R"
    frame = axes(side)
    window = meshes["Glass" + suffix][0] @ frame.T
    barrel = meshes[lens + suffix][0] @ frame.T
    origin = (window.max(0) + window.min(0)) / 2
    centerline = (barrel.max(0) + barrel.min(0)) / 2
    origin[0] = window[:, 0].min() - setback
    if not np.isclose(np.ptp(window[:, 0]), 2, atol=.02):
        raise ValueError(f"{variant} {suffix}: check window thickness and yaw")
    if not np.allclose(origin[1:], centerline[1:], atol=.05):
        raise ValueError(f"{variant} {suffix}: barrel and window off axis")
    if not barrel[:, 0].min() <= origin[0] <= barrel[:, 0].max():
        raise ValueError(f"{variant} {suffix}: pupil outside barrel")
    return origin @ frame


def rays(center, side, radius):
    forward, right, up = axes(side)
    # Uniform pixel grid includes all four image corners and centre.
    u, v = np.meshgrid(np.linspace(-SLOPE, SLOPE, 61),
                       np.linspace(-SLOPE / ASPECT, SLOPE / ASPECT, 35))
    directions = forward + u.reshape(-1, 1) * right + v.reshape(-1, 1) * up
    angles = np.arange(24).reshape(-1, 1) * np.pi / 12
    rim = center + radius * (np.cos(angles) * right + np.sin(angles) * up)
    pupil = np.vstack([center, rim])
    return (np.repeat(pupil, len(directions), axis=0).astype("f"),
            np.tile(directions, (len(pupil), 1)).astype("f"))


def trace(opaque, bundles):
    names, triangles = zip(*opaque.items())
    ends = np.cumsum([len(tris) for tris in triangles])
    scene = rtcore_scene.EmbreeScene()
    # Keep both the input geometry and its Embree wrapper alive through tracing.
    vertices = np.ascontiguousarray(np.vstack(triangles), dtype="f")
    mesh = TriangleMesh(scene, vertices)
    for origins, vectors in bundles:
        hits = scene.run(origins, vectors)
        indices = np.searchsorted(ends, hits[hits >= 0], side="right")
        counts = np.bincount(indices, minlength=len(names))
        yield len(hits), {k: int(n) for k, n in zip(names, counts) if n}


def check(variant, meshes):
    _, lens = EYES[variant]
    excluded = {prefix + s for prefix in ("Glass", lens) for s in ("L", "R")}
    if not excluded <= meshes.keys():
        raise ValueError(f"Optical parts missing: {sorted(excluded - meshes.keys())}")
    opaque = {k: vs[fs] for k, (vs, fs) in meshes.items() if k not in excluded}
    scenarios = [(side, r) for side in (-1, 1) for r in (PUPIL, PUPIL + 1)]
    centers = {s: pupil_center(variant, meshes, s) for s in (-1, 1)}
    bundles = [rays(centers[s], s, radius) for s, radius in scenarios]
    baseline = np.linalg.norm(centers[-1] - centers[1])
    print(f"{variant} baseline {baseline:.2f} mm, pupil height {centers[1][2]:.2f} mm, {len(opaque)} opaque groups")
    passed = True
    for (side, r), (total, counts) in zip(scenarios, trace(opaque, bundles)):
        print(f"  {'L' if side < 0 else 'R'} radius {r:g} mm, "
              f"{sum(counts.values())}/{total} blocked", counts)
        if r == PUPIL and counts:
            passed = False
    return passed


def self_test():
    # A finite wall in front must block ALL rays while the same wall behind
    # must block none. A centre-only mask checks first-hit group attribution.
    def wall(y, w):
        a, b, c, d = [(-w, y, -w), (w, y, -w), (w, y, w), (-w, y, w)]
        return np.array([[a, b, c], [c, d, a]])
    for x, depth in [(30, 74), (46, 47)]:
        for side in (-1, 1):
            bundle = rays(np.array([side*x, -depth, 42]), side, PUPIL)
            n, clear = next(trace({"behind": wall(0, 200)}, [bundle]))
            assert n == 53375 and not clear
            walls = {"near": wall(-110, 75), "far": wall(-135, 500)}
            _, hits = next(trace(walls, [bundle]))
            assert hits["near"] + hits["far"] == n and min(hits.values()) > 0
    print("Both designs passed synthetic plane and first-hit tests.")


def load_meshes(variant):
    with np.load(ROOT / variant / "mesh.npz", allow_pickle=False) as data:
        return {key[:-2]: (data[key], data[key[:-2] + "_f"])
                for key in data.files if key.endswith("_v")}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--variant", choices=EYES)
    args = parser.parse_args()
    if args.self_test:
        self_test()
    else:
        names = [args.variant] if args.variant else EYES
        results = [check(name, load_meshes(name)) for name in names]
        raise SystemExit(0 if all(results) else 1)
