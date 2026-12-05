# Pitch calibration for a panorama we did not stitch ourselves (e.g. a third-party 360/180 stitch): a single-viewpoint
# camera (cylindrical or equirectangular) at an unknown spot and height, fitted to tapped landmarks. Prints the error per
# pitch size tried. Used for the 36 min test panorama (testdata/actionstitch_points.json -> testdata/actionstitch_cam.json).
# Camera model for a single-viewpoint panorama: pixel -> (longitude, latitude) -> ray -> ground plane.
import sys, json, numpy as np
from scipy.optimize import least_squares
sys.path.insert(0, "/home/user/clip-analysis/pitchcam"); from pitchmap import landmark_xy
D = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "pitchcam/testdata/actionstitch_points.json")); P = D["points"]; Wpx, Hpx = D["size"]
def rot(yaw, tilt, roll):
    cy, sy, ct, st, cr, sr = np.cos(yaw), np.sin(yaw), np.cos(tilt), np.sin(tilt), np.cos(roll), np.sin(roll)
    Rz = np.array([[cy, -sy, 0], [sy, cy, 0], [0, 0, 1]]); Rx = np.array([[1, 0, 0], [0, ct, -st], [0, st, ct]]); Ry = np.array([[cr, 0, sr], [0, 1, 0], [-sr, 0, cr]])
    return Rz @ Rx @ Ry
def ground(p, uv, mode):
    X, Y, H, yaw, tilt, roll, f, fy, cx, cy = p[:10]
    lon = (uv[:, 0] - cx) / f; a = (uv[:, 1] - cy) / fy
    lat = a if mode == "equirect" else np.arctan(a)
    # camera frame: x right, y forward, z up; looking along +y at lon=0, lat=0; v grows downwards
    d = np.stack([np.sin(lon) * np.cos(lat), np.cos(lon) * np.cos(lat), -np.sin(lat)], 1) @ rot(yaw, tilt, roll).T
    t = -H / np.minimum(d[:, 2], -1e-6)
    return np.stack([X + t * d[:, 0], Y + t * d[:, 1]], 1)
HNW = 5.0   # weight of "any point on the halfway line, near side" (one equation, so it needs more pull)
def fit(mode, L, W):
    n = [k for k in P if k != "halfway_near"]; uv = np.float64([P[k] for k in n]); m = np.float64([landmark_xy(k, L, W) for k in n])
    hn = np.float64([P["halfway_near"]]) if "halfway_near" in P else None
    def res(p):
        g = ground(p, uv, mode); r = (g - m).ravel()
        if hn is not None: r = np.r_[r, HNW * ground(p, hn, mode)[0, 0]]
        return r
    best = None
    for f0 in (Wpx / (2 * np.pi), Wpx / (1.6 * np.pi), Wpx / np.pi):
        for H0 in (6, 10):
            p0 = [0, -W / 2 - 5, H0, 0, -0.35, 0, f0, f0, Wpx / 2, Hpx / 2]
            r = least_squares(res, p0, loss="soft_l1", f_scale=1.0, max_nfev=20000)
            if best is None or r.cost < best.cost: best = r
    g = ground(best.x, uv, mode); e = np.hypot(*(g - m).T)
    return best, dict(zip(n, e.round(2))), np.median(e), e.max()
if __name__ == "__main__":
    for mode in ("equirect", "cyl"):
        for L, W in ((99, 59), (100, 64), (105, 68), (90, 55)):
            b, e, med, mx = fit(mode, L, W); print(mode, L, W, "median %.2f m  max %.2f m" % (med, mx), "cam X,Y,H = %.1f %.1f %.1f" % tuple(b.x[:3]))
