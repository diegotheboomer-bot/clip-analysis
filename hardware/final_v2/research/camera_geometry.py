"""Camera geometry for the final Hauk Cam (two LI-IMX678-MIPI-118H cameras).

Numbers from the Leopard Imaging datasheet (see components.json, id "camera"):
  active array 3856 x 2176 px, 2.0 um pixels, EFL 4.063 mm, HFOV 118 deg,
  optical distortion -28.1 %. The datasheet gives no VFOV, so the lens mapping
  is estimated: r = f * sin(k*theta) / k with k fitted so that the half sensor
  width (3.856 mm) sits at 59 deg. A plain equidistant mapping scaled to the
  same HFOV is run as a second model to show how much the answer depends on it.

Run: python3 camera_geometry.py  -> prints the tables used in COMPONENTS.md and
writes coverage.png and camera_geometry.json next to this file.
"""
import json
import math
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))

PX = 0.002                   # mm, pixel pitch (datasheet 2.0 um)
W_PX, H_PX = 3856, 2176      # active pixels (datasheet)
HALF_W = W_PX * PX / 2       # 3.856 mm
HALF_H = H_PX * PX / 2       # 2.176 mm
EFL = 4.063                  # mm (datasheet)
HFOV = 118.0                 # deg (datasheet)
PITCH_L, PITCH_W = 105.0, 68.0   # FIFA recommended pitch, m
PLAYER_H = 1.8               # m, used to size a player in pixels


def fit_k():
    """k for r = f sin(k t)/k so that r(59 deg) = HALF_W."""
    lo, hi = 0.01, 1.4
    t = math.radians(HFOV / 2)
    for _ in range(80):
        k = (lo + hi) / 2
        r = EFL * math.sin(k * t) / k
        if r > HALF_W:
            lo = k
        else:
            hi = k
    return (lo + hi) / 2


K = fit_k()
F_EQ = HALF_W / math.radians(HFOV / 2)   # equidistant focal that gives 118 deg


def r_of_theta(theta, model):
    if model == "sine":
        return EFL * np.sin(np.clip(K * theta, 0, math.pi / 2)) / K
    return F_EQ * theta


def theta_of_r(r, model):
    if model == "sine":
        return np.arcsin(np.clip(r * K / EFL, 0, 1)) / K
    return r / F_EQ


def fovs(model):
    h = 2 * math.degrees(theta_of_r(HALF_W, model))
    v = 2 * math.degrees(theta_of_r(HALF_H, model))
    d = 2 * math.degrees(theta_of_r(math.hypot(HALF_W, HALF_H), model))
    return h, v, d


def basis(yaw_deg, tilt_deg):
    y, t = math.radians(yaw_deg), math.radians(tilt_deg)
    fwd = np.array([math.sin(y) * math.cos(t), math.cos(y) * math.cos(t), -math.sin(t)])
    right = np.array([math.cos(y), -math.sin(y), 0.0])
    down = np.cross(fwd, right)
    return fwd, right, down


def project(points, cam, yaw, tilt, model):
    """World points (N,3) -> pixel coords (N,2) and an 'inside sensor' mask."""
    fwd, right, down = basis(yaw, tilt)
    w = points - cam
    xc, yc, zc = w @ right, w @ down, w @ fwd
    rho = np.hypot(xc, yc)
    theta = np.arctan2(rho, zc)
    r = r_of_theta(theta, model)
    with np.errstate(invalid="ignore", divide="ignore"):
        u = np.where(rho > 0, r * xc / rho, 0.0)
        v = np.where(rho > 0, r * yc / rho, 0.0)
    ok = (np.abs(u) <= HALF_W) & (np.abs(v) <= HALF_H)
    if model == "sine":
        ok &= K * theta < math.pi / 2
    return np.stack([u / PX, v / PX], axis=1), ok


def pitch_grid(step=0.5):
    xs = np.arange(-PITCH_L / 2, PITCH_L / 2 + 1e-9, step)
    ys = np.arange(0, PITCH_W + 1e-9, step)
    gx, gy = np.meshgrid(xs, ys)
    return np.stack([gx.ravel(), gy.ravel(), np.zeros(gx.size)], axis=1)


def evaluate(H, d, yaw, tilt, model, pts=None):
    cam = np.array([0.0, -d, H])
    pts = pitch_grid() if pts is None else pts
    covered = np.zeros(len(pts), bool)
    both = np.zeros(len(pts), bool)
    best_h = np.zeros(len(pts))
    heads = pts + np.array([0, 0, PLAYER_H])
    for s in (1, -1):
        p_feet, ok_f = project(pts, cam, s * yaw, tilt, model)
        p_head, ok_h = project(heads, cam, s * yaw, tilt, model)
        ok = ok_f & ok_h
        both |= covered & ok
        covered |= ok
        hpx = np.linalg.norm(p_head - p_feet, axis=1)
        best_h = np.where(ok & (hpx > best_h), hpx, best_h)
    return pts, covered, both, best_h


def ground_res(H, d, yaw, tilt, model, x, y):
    """Ground metres per pixel at a point, best camera: (along the line of sight, across it).

    Along the line of sight is the poor axis at grazing angles (depth is squashed)."""
    cam = np.array([0.0, -d, H])
    los = np.array([x - cam[0], y - cam[1], 0.0])
    los /= np.linalg.norm(los)
    across = np.array([-los[1], los[0], 0.0])
    best = None
    for s in (1, -1):
        p0 = np.array([x, y, 0.0])
        p = np.stack([p0, p0 + 0.05 * los, p0 + 0.05 * across])
        uv, ok = project(p, cam, s * yaw, tilt, model)
        if not ok.all():
            continue
        along = 0.05 / np.linalg.norm(uv[1] - uv[0])
        acr = 0.05 / np.linalg.norm(uv[2] - uv[0])
        if best is None or along < best[0]:
            best = (round(float(along), 3), round(float(acr), 3))
    return best


def overlap_by_elevation(yaw, tilt, model, elevations=(5, 0, -10, -20, -30, -45)):
    """Azimuth width (deg) seen by both cameras at each elevation angle."""
    out = {}
    az = np.radians(np.arange(-150, 150.01, 0.05))
    for el in elevations:
        e = math.radians(el)
        dirs = np.stack([np.sin(az) * math.cos(e), np.cos(az) * math.cos(e),
                         np.full(az.shape, math.sin(e))], axis=1)
        _, okr = project(dirs, np.zeros(3), yaw, tilt, model)
        _, okl = project(dirs, np.zeros(3), -yaw, tilt, model)
        out[el] = {"overlap_deg": round(float((okr & okl).sum() * 0.05), 1),
                   "total_deg": round(float((okr | okl).sum() * 0.05), 1)}
    return out


def main():
    res = {"lens": {}, "yaw": {}, "pitch": [], "parallax": {}}
    print(f"fitted k = {K:.3f} (sine model);  equidistant f = {F_EQ:.3f} mm")
    for m in ("sine", "equidistant"):
        h, v, dg = fovs(m)
        res["lens"][m] = {"HFOV": round(h, 1), "VFOV": round(v, 1), "DFOV": round(dg, 1)}
        print(f"{m:12s} HFOV {h:.1f}  VFOV {v:.1f}  DFOV {dg:.1f} deg")
    pin_h = 2 * math.degrees(math.atan(HALF_W / EFL))
    print(f"pinhole check with EFL only: HFOV {pin_h:.1f} deg (datasheet says 118 -> strong barrel)")
    res["lens"]["pinhole_check_HFOV"] = round(pin_h, 1)

    for ov in (10, 12.5, 15):
        between = HFOV - ov
        res["yaw"][str(ov)] = {"axis_angle_between": between, "each_axis_yaw": between / 2,
                               "total_hfov_at_horizon": 2 * HFOV - ov}
        print(f"overlap {ov:4} deg -> axes {between:.1f} deg apart (+-{between/2:.2f}), "
              f"total {2*HFOV-ov:.1f} deg at horizon (level cameras)")

    yaw = 52.5   # 105 deg between axes -> 13 deg overlap at the horizon
    tilts = list(range(0, 51))
    cov_table = {}
    for H in (4, 6, 8, 10):
        for d in (2, 5):
            cov_table[(H, d)] = [float(evaluate(H, d, yaw, t, "sine")[1].mean()) for t in tilts]
    # one fixed tilt for every mounting case: maximise the worst coverage
    common = max(tilts, key=lambda t: (min(c[t] for c in cov_table.values()), -abs(t - 30)))
    res["common_tilt_deg"] = common
    res["common_tilt_worst_coverage_pct"] = round(100 * min(c[common] for c in cov_table.values()), 2)
    print(f"one fixed tilt for all cases: {common} deg, worst coverage "
          f"{res['common_tilt_worst_coverage_pct']} %")
    for (H, d), covs in cov_table.items():
        top = max(covs)
        good = [t for t in tilts if covs[t] >= top - 0.0005]
        tilt = good[len(good) // 2]
        pts, cov, both, hpx = evaluate(H, d, yaw, tilt, "sine")
        corner_h = min(hpx[(np.abs(pts[:, 0]) == 52.5) & (pts[:, 1] == 68)])
        mid_far = hpx[(pts[:, 0] == 0) & (pts[:, 1] == 68)][0]
        miss = pts[~cov]
        _, cov_eq, _, _ = evaluate(H, d, yaw, tilt, "equidistant")
        row = {"H_m": H, "d_m": d, "tilt_range_full_coverage_deg": [good[0], good[-1]],
               "tilt_used_deg": tilt,
               "pitch_covered_pct": round(100 * top, 2),
               "covered_pct_equidistant_model": round(float(100 * cov_eq.mean()), 2),
               "covered_pct_at_common_tilt": round(100 * covs[common], 2),
               "missed_area": None if len(miss) == 0 else
                   f"x {miss[:, 0].min():.1f}..{miss[:, 0].max():.1f} m, y {miss[:, 1].min():.1f}..{miss[:, 1].max():.1f} m",
               "seen_by_both_pct": round(float(100 * both.mean()), 1),
               "player_px_far_corner": int(round(float(corner_h))),
               "player_px_far_centre": int(round(float(mid_far))),
               "m_per_px_far_corner_along_across": ground_res(H, d, yaw, tilt, "sine", 52.5, 68),
               "m_per_px_far_centre_along_across": ground_res(H, d, yaw, tilt, "sine", 0, 68)}
        res["pitch"].append(row)
        print(row)

    res["overlap_by_elevation_at_common_tilt"] = overlap_by_elevation(yaw, common, "sine", (5, 0, -5, -10, -20, -30, -40, -50, -60))
    print("overlap vs elevation (yaw +-52.5, common tilt):", res["overlap_by_elevation_at_common_tilt"])

    px_per_deg = W_PX / HFOV
    for b in (30, 40, 60):
        for R in (5, 10, 20):
            ang = math.degrees(b / 1000 / R)
            res["parallax"][f"b{b}mm_R{R}m"] = {"deg": round(ang, 3), "px_approx": round(ang * px_per_deg, 1)}
    print("parallax (baseline, range -> deg, px):", res["parallax"])

    with open(os.path.join(HERE, "camera_geometry.json"), "w") as f:
        json.dump(res, f, indent=1)
    plot(yaw)


def plot(yaw):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axs = plt.subplots(2, 2, figsize=(11, 7.4), dpi=110)
    for ax, H in zip(axs.ravel(), (4, 6, 8, 10)):
        d = 2
        tilt = next(r["tilt_used_deg"] for r in json.load(open(os.path.join(HERE, "camera_geometry.json")))["pitch"]
                    if r["H_m"] == H and r["d_m"] == d)
        xs = np.arange(-70, 70.01, 0.5)
        ys = np.arange(-6, 90.01, 0.5)
        gx, gy = np.meshgrid(xs, ys)
        pts = np.stack([gx.ravel(), gy.ravel(), np.zeros(gx.size)], axis=1)
        cam = np.array([0.0, -d, H])
        _, okr = project(pts, cam, yaw, tilt, "sine")
        _, okl = project(pts, cam, -yaw, tilt, "sine")
        img = np.zeros(gx.shape + (3,))
        img[:] = (0.93, 0.93, 0.93)
        r_only, l_only, bothm = okr & ~okl, okl & ~okr, okr & okl
        for mask, col in ((r_only, (0.55, 0.72, 0.95)), (l_only, (0.98, 0.72, 0.45)), (bothm, (0.6, 0.85, 0.6))):
            img.reshape(-1, 3)[mask] = col
        ax.imshow(img, origin="lower", extent=(xs[0], xs[-1], ys[0], ys[-1]))
        ax.add_patch(plt.Rectangle((-52.5, 0), 105, 68, fill=False, lw=1.4, color="k"))
        ax.plot([0, 0], [0, 68], color="k", lw=0.8)
        ax.plot(0, -d, "r^", ms=7)
        ax.set_title(f"camera {H} m high, {d} m behind touchline, tilt {tilt} deg", fontsize=9)
        ax.set_xlim(xs[0], xs[-1]); ax.set_ylim(ys[0], ys[-1]); ax.set_aspect("equal")
        ax.tick_params(labelsize=7)
    fig.suptitle("Ground coverage, two cameras at +-52.5 deg yaw (blue = right cam, orange = left cam, "
                 "green = both). Lens mapping estimated (see COMPONENTS.md).", fontsize=9)
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, "coverage.png"))


if __name__ == "__main__":
    main()
