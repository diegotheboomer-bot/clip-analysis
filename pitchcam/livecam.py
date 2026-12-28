"""Live stitch and follow cam for the two-camera rig.

The follow picture is drawn straight from the two camera pictures: there is no full panorama in between, so only the
1920x1080 pixels people see are computed. The output runs DELAY seconds behind the pitch, which lets the follow cam see
where the ball goes before it has to move.

    python3 pitchcam/livecam.py files LEFT.mp4 RIGHT.mp4 --cal rig.json -o out.mp4     test on a recording
    python3 pitchcam/livecam.py speed --cal rig.json                                    how fast this computer draws it
On the camera, server.py starts it (see README, "Live on the new camera").

What it does when things go wrong:
  ball lost         goes to where the players are and zooms out, does not chase other things
  not on the pitch  detections outside the marked pitch are ignored (pitch corners in the rig file)
  internet lost     recording goes on, the stream reconnects by itself
  frames dropped    pictures are paired by capture time, never by number
"""
import argparse
import json
import os
import subprocess
import threading
import time
from collections import deque
from pathlib import Path

import cv2
import numpy as np

from rigstitch import _rodrigues

OW, OH, FPS = 1920, 1080, 30
DELAY = 1.5                    # seconds the picture runs behind, so the follow cam can look ahead
GRID = 16                      # lookup tables are computed every 16 px and stretched: error below 0.1 px, 100x cheaper
FULL_MBIT = 16                 # recording of each full camera picture, H.265. A match day of 2.5 hours then fits on the board's own 64 GB
PANO = 1000.0                  # px per radian of the wide view the detectors see (the scale they were trained on)
FOV_MIN, FOV_MAX = np.radians(28), np.radians(60)   # closest and widest follow picture
rad = np.radians


# ---------------------------------------------------------------- our name in the picture
class Mark:
    """The Hauk name, half see-through, bottom right in every follow picture: in the recording and in the live video."""

    def __init__(self, right=34, bottom=30):
        im = cv2.imread(str(Path(__file__).with_name("brand") / "hauk-mark.png"), cv2.IMREAD_UNCHANGED)
        self.on = im is not None                    # a missing picture must never stop a match
        if not self.on:
            return
        self.h, self.w = im.shape[:2]
        self.x, self.y = OW - right - self.w, OH - bottom - self.h
        a = im[..., 3].astype(np.float32) / 255
        self.keep, self.add = 1 - a, a * (16 + im[..., 0] * (219 / 255)) + .5
        self.keep2 = 1 - cv2.resize(a, (self.w // 2, self.h // 2), interpolation=cv2.INTER_AREA)[..., None]

    def put(self, im):
        if not self.on:
            return
        y = im[self.y:self.y + self.h, self.x:self.x + self.w]
        y[:] = y * self.keep + self.add
        c = im[OH + self.y // 2:OH + (self.y + self.h) // 2].reshape(self.h // 2, OW // 2, 2)[:, self.x // 2:(self.x + self.w) // 2]
        c[:] = (c - 128.0) * self.keep2 + 128.5


# ---------------------------------------------------------------- the two cameras as one
_rigs = {}


def rig_for(cal, w, h):
    """The limits table takes seconds to work out on the camera, so keep it: Start must be quick."""
    key = json.dumps([{k: v for k, v in cal.items() if k != "pitch"}, w, h], sort_keys=True)
    if key not in _rigs:
        _rigs.clear()
        _rigs[key] = Rig(cal, w, h)
    r = _rigs[key]
    r.pitch = np.float32(cal["pitch"]) if cal.get("pitch") else None
    return r


class Rig:
    """Directions on the pitch <-> pixels of both cameras. yaw: + is right, tilt: + is down; (0, 0) is midway between them."""

    def __init__(self, cal, w, h):
        self.w, self.h, self.f, self.k1 = w, h, cal["f_over_width"] * w, cal.get("k1", 0.0)
        self.fish, self.over = cal.get("lens") == "fisheye", bool(cal.get("upside_down"))    # cameras mounted upside down: read the picture the other way round
        Rh = _rodrigues(np.float64(cal["rotation"]) / 2)
        self.R = (Rh, Rh.T)                         # world -> left camera, world -> right camera
        self.pitch = np.float32(cal["pitch"]) if cal.get("pitch") else None    # corners as [yaw, tilt], once marked
        self._limits()

    def pixels(self, d, cam):
        c = d @ self.R[cam].T
        x, y, z = c[..., 0], c[..., 1], c[..., 2]
        r = np.hypot(x, y)
        if self.fish:
            a = np.arctan2(r, z)
            s = self.f * a * (1 + self.k1 * a * a) / np.maximum(r, 1e-9)
            bad = a > 1.35
        else:
            q = np.minimum(r / np.maximum(z, 1e-6), 3.0)
            rd = q.copy()
            if self.k1:
                for _ in range(8):                  # invert the lens model with Newton steps, as in rigstitch.py
                    m = 1 + self.k1 * rd * rd
                    rd = rd - (rd / m - q) / ((1 - self.k1 * rd * rd) / (m * m))
            s = self.f * rd / np.maximum(r, 1e-9)
            bad = z < 0.05
        s = -s if self.over else s
        return np.where(bad, -1e4, x * s + self.w / 2).astype(np.float32), np.where(bad, -1e4, y * s + self.h / 2).astype(np.float32)

    def seen(self, d, margin=3):
        out = np.zeros(d.shape[:-1], bool)
        for cam, side in ((0, d[..., 0] <= 0), (1, d[..., 0] >= 0)):
            u, v = self.pixels(d, cam)
            out |= side & (u > margin) & (u < self.w - margin) & (v > margin) & (v < self.h - margin)
        return out

    def _limits(self):
        """Table of how far up and down each view may look before black would show: tilt range per (yaw, zoom)."""
        self.ly, self.lf, tl = np.linspace(-1.6, 1.6, 81), np.linspace(FOV_MIN, FOV_MAX, 8), np.linspace(-0.8, 0.9, 86)
        s = np.linspace(-1, 1, 33)                  # close together: near the join a small corner can be missing
        edge = np.array([(a, b) for a in s for b in s if max(abs(a), abs(b)) == 1])
        self.lo, self.hi = np.full((81, 8), np.nan), np.full((81, 8), np.nan)
        for j, f in enumerate(self.lf):
            Y, T = np.meshgrid(self.ly, tl, indexing="ij")
            t = np.tan(f / 2)
            rays = np.stack([np.broadcast_to(edge[:, 0] * t, Y.shape + (len(edge),)), np.broadcast_to(edge[:, 1] * t * OH / OW, Y.shape + (len(edge),)),
                             np.ones(Y.shape + (len(edge),))], -1)
            ok = self.seen(turn(rays, Y[..., None], T[..., None])).all(-1)
            for i in range(81):
                k = np.nonzero(ok[i])[0]
                if len(k):
                    self.lo[i, j], self.hi[i, j] = tl[k[0]], tl[k[-1]]
        good = ~np.isnan(self.lo)
        self.yaw_range = [(self.ly[good[:, j]].min(), self.ly[good[:, j]].max()) if good[:, j].any() else (0, 0) for j in range(8)]

    def clamp(self, yaw, tilt, fov):
        """Nearest view that shows no black."""
        j = int(np.clip(np.searchsorted(self.lf, fov), 0, 7))
        a, b = self.yaw_range[j]
        yaw = float(np.clip(yaw, a, b))
        i = int(np.abs(self.ly - yaw).argmin())
        lo, hi = (np.interp(yaw, self.ly, np.where(np.isnan(t[:, j]), t[i, j], t[:, j])) for t in (self.lo, self.hi))
        return yaw, float(np.clip(tilt, lo, hi)) if lo == lo else tilt, fov

    def on_pitch(self, yaw, tilt, margin=0.03):
        if self.pitch is None:
            return True
        return cv2.pointPolygonTest(self.pitch.reshape(-1, 1, 2), (float(yaw), float(tilt)), True) > -margin


def turn(v, yaw, tilt):
    """Rays of a camera looking straight ahead -> looking at (yaw, tilt)."""
    ct, st, cy, sy = np.cos(tilt), np.sin(tilt), np.cos(yaw), np.sin(yaw)
    x, y, z = v[..., 0], v[..., 1], v[..., 2]
    y, z = ct * y + st * z, -st * y + ct * z
    return np.stack(np.broadcast_arrays(cy * x + sy * z, y, -sy * x + cy * z), -1)


class Painter:
    """Draws any view from a pair of NV12 pictures. NV12 is what the camera gives and the encoder wants, so no colour conversion."""

    def __init__(self, rig, ow=OW, oh=OH):
        self.rig, self.ow, self.oh = rig, ow, oh
        self.nx, self.ny = ow // GRID + 2, oh // GRID + 3
        self.gx = ((np.arange(self.nx) - .5) * GRID - ow / 2) / (ow / 2)
        self.gy = ((np.arange(self.ny) - .5) * GRID - oh / 2) / (ow / 2)
        self.lut, self.uv, self.gain = [None, None], [0, 0], None

    def _big(self, m, half):
        k = GRID // 2 if half else GRID
        w, h = (self.ow // 2, self.oh // 2) if half else (self.ow, self.oh)
        return cv2.resize(m, (self.nx * k, self.ny * k), interpolation=cv2.INTER_LINEAR)[k:k + h, k:k + w]

    def match(self, L, R):
        """Brightness and colour of the two cameras drift apart (each has its own exposure): measure it where both see the same."""
        if not hasattr(self, "pts"):
            Y, T = np.meshgrid(np.linspace(-.08, .08, 60), np.linspace(-.3, .6, 120))
            d = np.stack([np.sin(Y), np.tan(T), np.cos(Y)], -1).reshape(-1, 3)
            p = [self.rig.pixels(d, c) for c in (0, 1)]
            ok = np.all([(u > 8) & (u < self.rig.w - 8) & (v > 8) & (v < self.rig.h - 8) for u, v in p], 0)
            self.pts = [(u[ok].astype(int), v[ok].astype(int)) for u, v in p]
        if len(self.pts[0][0]) < 60:
            return
        h, s = self.rig.h, []
        for im, (u, v) in zip((L, R), self.pts):
            c = im[h:].reshape(h // 2, -1, 2)[v // 2, u // 2].astype(np.float32)
            s.append((im[v, u].astype(np.float32), c))
        (a, ca), (b, cb) = s
        q = np.linspace(4, 96, 24)                  # the same dark, middle and bright parts in both pictures
        qa, qb = np.percentile(a, q), np.percentile(b, q)
        x, new = np.arange(256, dtype=np.float32), []
        for own, other in ((qa, qb), (qb, qa)):     # each camera goes half way
            own = own + np.arange(len(own)) * 1e-3
            new.append(np.interp(x, np.r_[0, own, 255], np.r_[0, np.clip(other - own, -60, 60) / 2, 0]))
        new = np.r_[cv2.blur(np.float32(new), (31, 1)).ravel(), np.median(ca - cb, 0)]
        self.gain = new if self.gain is None else self.gain * .8 + new * .2
        for cam, sgn in ((0, -.5), (1, .5)):
            curve = np.maximum.accumulate(x + self.gain[cam * 256:cam * 256 + 256])         # never turns dark into bright
            self.lut[cam] = np.clip(curve + .5, 0, 255).astype(np.uint8)
            self.uv[cam] = tuple(float(v) for v in np.round(sgn * self.gain[-2:])) + (0, 0)

    def draw(self, L, R, yaw, tilt, fov):
        t = np.tan(fov / 2)
        X, Y = np.meshgrid(self.gx * t, self.gy * t)
        d = turn(np.stack([X, Y, np.ones_like(X)], -1), yaw, tilt)
        side = (np.arctan2(d[..., 0], d[..., 2]) * (self.ow / 2 / t)).astype(np.float32)    # px right of the join
        need = side.min(0) < 8, side.max(0) > -8                                            # which columns each camera fills
        maps = [np.dstack(self.rig.pixels(d, cam)) if need[cam].any() else None for cam in (0, 1)]
        out = np.empty((self.oh * 3 // 2, self.ow), np.uint8)
        for half in (False, True):
            k = GRID // 2 if half else GRID
            w, h = (self.ow // 2, self.oh // 2) if half else (self.ow, self.oh)
            dst = out[self.oh:].reshape(h, w, 2) if half else out[:self.oh]
            parts = []
            for cam in (0, 1):
                c = np.nonzero(need[cam])[0]
                if not len(c):
                    continue
                a, b = max(0, (c[0] - 2) * k), min(w, (c[-1] + 1) * k)
                if b <= a:
                    continue
                uv = maps[cam]
                im = (L, R)[cam]
                if half:
                    p = cv2.remap(im[self.rig.h:].reshape(self.rig.h // 2, -1, 2), self._big((uv - .5) / 2, half)[:, a:b], None, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(128, 128))
                    if any(self.uv[cam][:2]) if self.gain is not None else False:
                        p = cv2.add(p, self.uv[cam], dtype=cv2.CV_8U)
                else:
                    p = cv2.remap(im[:self.rig.h], self._big(uv, half)[:, a:b], None, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=16)
                    if self.lut[cam] is not None:
                        p = cv2.LUT(p, self.lut[cam])
                parts.append((a, b, p))
            if len(parts) == 1:
                a, b, p = parts[0]
                dst[:, a:b] = p
                continue
            (a0, b0, p0), (a1, b1, p1) = parts
            dst[:, a0:b0] = p0
            dst[:, b0:b1] = p1[:, b0 - a1:]
            if b0 > a1:                             # the join: a 6 px blend, as in rigstitch.py
                m = np.clip(self._big(side, half)[:, a1:b0] / (3 if half else 6) + .5, 0, 1)
                m = m[..., None] if half else m
                dst[:, a1:b0] = p0[:, a1 - a0:] * (1 - m) + p1[:, :b0 - a1] * m + .5
        return out

    def wide(self, L, R, x0, y0, w, h, scale=1.0):
        """Part of the wide view (PANO px per radian, x 0 = straight ahead) as a colour picture, for the detectors only: clubs never see a wide picture."""
        key = (x0, y0, w, h, scale)
        maps = getattr(self, "_wide", None)
        if maps is None:
            maps = self._wide = {}
        if key not in maps:
            if len(maps) > 80:
                maps.clear()
            xs = (np.arange(int(w * scale)) + .5) / scale + x0
            ys = ((np.arange(int(h * scale)) + .5) / scale + y0) / PANO
            T, V = np.meshgrid(xs / PANO, ys)
            d = np.stack([np.sin(T), V, np.cos(T)], -1)
            m = T > 0
            u, v = (np.where(m, b, a) for a, b in zip(self.rig.pixels(d, 0), self.rig.pixels(d, 1)))
            maps[key] = [cv2.convertScaleAbs(m.astype(np.uint8), alpha=255), u, v]
        m, u, v = maps[key]
        H, out = self.rig.h, None
        for cam, im in ((0, L), (1, R)):
            if (m == (0 if cam == 0 else 255)).any():
                y = cv2.remap(im[:H], u, v, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=16)
                c = cv2.remap(im[H:].reshape(H // 2, -1, 2), (u - .5) / 2, (v - .5) / 2, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(128, 128))
                y = cv2.LUT(y, self.lut[cam]) if self.lut[cam] is not None else y
                c = cv2.add(c, self.uv[cam], dtype=cv2.CV_8U) if self.gain is not None and any(self.uv[cam][:2]) else c
                p = cv2.cvtColor(cv2.merge([y, c]), cv2.COLOR_YUV2BGR)
                out = p if out is None else np.where(m[..., None] > 0, p, out)
        return out


# ---------------------------------------------------------------- where to look
class Follow:
    """Turns ball and player sightings into a calm camera path. Angles in radians, times in seconds.

    Several possible balls are kept at once and each collects points: sightings that fit its movement, players near it.
    Things that never move (a penalty spot, a cone, a post base) are learned and lose points, so the view does not get
    stuck on them. The view changes to another ball only when that one is clearly better."""
    CELL, KEEP = .012, 14

    def __init__(self, rig=None):
        self.rig, self.balls, self.main = rig, [], None
        self.spots, self.path = {}, deque(maxlen=200)
        self.look = np.array([0.0, 0.12, FOV_MAX])
        self.manual, self.last = None, None         # manual: (yaw, until) when the coach drags the view

    ball = property(lambda s: None if s.main is None else s.main["p"])
    seen = property(lambda s: -9.0 if s.main is None else s.main["t"])
    vel = property(lambda s: np.zeros(2) if s.main is None else s.main["v"])

    def where(self, t, b=None):
        """Best guess of a ball at time t, and how far off it may be."""
        b = b or self.main
        if b is None:
            return np.zeros(2), 1.0
        gap = max(0.0, t - b["t"])
        return b["p"] + b["v"] * min(gap, .5) * .7, .03 + .5 * min(gap, 1.4)

    def fixed(self, p):
        """0 = moves or new, 1 = has been seen in this exact spot over and over for a long time."""
        c = self.spots.get((round(p[0] / self.CELL), round(p[1] / self.CELL)))
        return 0.0 if c is None else float(np.clip((c[0] - 14) / 20, 0, 1))

    def _learn(self, t, balls):
        """Every spot counts how often something was seen there; the count fades (half in 40 s) when nothing is."""
        for b in balls:
            i, j = round(b[0] / self.CELL), round(b[1] / self.CELL)
            for k in ((i, j), (i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
                n, at = self.spots.get(k, (0.0, t))
                self.spots[k] = (min(60, n * .5 ** ((t - at) / 40) + (1 if k == (i, j) else .5)), t)
        if len(self.spots) > 4000:
            self.spots = {k: c for k, c in self.spots.items() if t - c[1] < 60}

    def update(self, t, balls, players, looked=None):
        """balls: [(yaw, tilt, conf)], players: [(yaw, tilt of the feet)], looked: the squares searched, [(yaw0, yaw1)]"""
        ok = (lambda a, b: True) if self.rig is None else self.rig.on_pitch
        balls = [b for b in balls if ok(b[0], b[1])]
        players = np.array([p for p in players if ok(p[0], p[1])]).reshape(-1, 2)
        self._learn(t, balls)
        dt, self.last = .2 if self.last is None else min(1.0, t - self.last), t
        near = lambda b: float(np.clip(1 - np.abs(players - np.array(b[:2])).max(1).min() / .12, 0, 1)) if len(players) else 0.0
        worth = [min(1.3, np.log(b[2] / .12)) + .5 * near(b) - 3.0 * self.fixed(b) for b in balls]
        fade, out = .5 ** (dt / 1.6), []
        for h in self.balls:
            g, gate = self.where(t, h)
            hidden = looked is not None and not any(a < g[0] < b for a, b in looked)
            out.append({**h, "s": h["s"] * fade - (.05 if hidden else .55)})           # not seen this time
            for b, w in zip(balls, worth):
                far = np.hypot(b[0] - g[0], b[1] - g[1]) / gate
                if far >= 1:
                    continue
                p, gap = np.array(b[:2]), max(t - h["t"], 1e-3)
                v = np.clip(h["v"] * .4 + (p - h["p"]) / gap * .6, -1.6, 1.6) if gap < 1 else np.zeros(2)
                far0 = .5 ** (dt / 2.5)
                m = h["m"] * far0 + p * (1 - far0)                                      # where it was on average lately
                moving = float(np.clip(np.hypot(*(p - m)) / .03, 0, 1))
                out.append(dict(p=p, v=v, t=t, m=m, s=h["s"] * fade + w - 1.0 * far + .5 * moving - .15, id=h["id"]))
        for b, w in zip(balls, worth):
            out.append(dict(p=np.array(b[:2]), v=np.zeros(2), t=t, m=np.array(b[:2]), s=w - 1.2, id=(t, b[0])))
        out.sort(key=lambda h: -h["s"])
        self.balls = []
        for h in out:
            if len(self.balls) < self.KEEP and t - h["t"] < 3 and all(np.hypot(*(h["p"] - q["p"])) > .012 or abs(h["t"] - q["t"]) > .5 for q in self.balls):
                self.balls.append(h)
        mine = max((h for h in self.balls if self.main and h["id"] == self.main["id"]), key=lambda h: h["s"], default=None)
        top = self.balls[0] if self.balls else None
        if top and (mine is None and top["s"] > .8 or mine is not None and top["s"] > max(mine["s"] + 1.0, 1.2)):
            mine = top
        self.main = mine or self.main
        self._aim(t, players)

    def tiles(self, t, n=2):
        """Where to look next: at the ball, and at the next best possible ball."""
        out = []
        for h in ([self.main] if self.main else []) + self.balls:
            g = self.where(t, h)[0]
            if t - h["t"] < 2.5 and all(abs(g[0] - q[0]) > .25 for q in out):
                out.append(g)
        return out[:n]

    def _aim(self, t, players):
        lost = t - self.seen
        if self.ball is not None and lost < .8:
            y, h = self.where(t)[0]
            close = players[np.abs(players[:, 0] - y) < .3] if len(players) else players
            if len(close) > 1:                      # show the players around the ball, a little towards the crowd
                y = .8 * y + .2 * float(np.median(close[:, 0]))
                spread = float(np.percentile(np.abs(close[:, 0] - y), 80)) * 2.3
            else:
                spread = .5
            least = np.interp(h, [.13, .32], [rad(31), rad(48)])      # play far away: closer, play in front of the camera: wider
            fov = np.clip(min(spread, least * 1.25) + .28 * abs(self.vel[0]), least, FOV_MAX * .92)
            tilt = h - .02
        else:                                       # ball gone: the crowd of players nearest to where we look, and zoom out
            y, tilt, fov = self.look[0], self.look[1], FOV_MAX
            if len(players):
                for _ in range(4):
                    w = np.exp(-.5 * ((players[:, 0] - y) / .28) ** 2)
                    if w.sum() < .05:
                        y = float(np.median(players[:, 0]))
                        break
                    y = float((w * players[:, 0]).sum() / w.sum())
                w = np.exp(-.5 * ((players[:, 0] - y) / .28) ** 2) + 1e-6
                tilt = float((w * players[:, 1]).sum() / w.sum()) - .02
            y = np.clip(y, self.look[0] - .25, self.look[0] + .25)
        self.look = np.array([y, tilt, fov])
        self.path.append((t, y, tilt, fov, *((self.ball if lost < .4 and self.ball is not None else (np.nan, np.nan)))))

    def view(self, t):
        """Smooth view for time t, using sightings before and after it."""
        if self.manual and t < self.manual[1]:
            y, u = self.manual[0], FOV_MAX * .85
            P = np.array([(q[2]) for q in self.path]) if self.path else np.array([.12])
            return self._ok(y, float(np.median(P)), u)
        if not self.path:
            return self._ok(0, .12, FOV_MAX)
        P = np.array(self.path)
        d = P[:, 0] - t
        w = np.exp(-.5 * (d / .55) ** 2) + 1e-9
        yaw, tilt = (w[:, None] * P[:, 1:3]).sum(0) / w.sum()
        wz = np.exp(-.5 * (d / 1.1) ** 2) + 1e-9
        fov = float((wz * P[:, 3]).sum() / wz.sum())
        near = np.abs(d) < .5                       # the ball itself must stay in the picture: zoom out when it runs ahead
        off = np.nanmax(np.abs(P[near, 4] - yaw)) if near.any() and not np.isnan(P[near, 4]).all() else 0
        return self._ok(yaw, tilt, float(np.clip(max(fov, off * 2.5), FOV_MIN, FOV_MAX)))

    def _ok(self, yaw, tilt, fov):
        return self.rig.clamp(yaw, tilt, fov) if self.rig else (yaw, tilt, fov)


class Finder:
    """Looks for the ball and the players. The ball model sees `per_look` squares of 640 px each time, not the whole pitch: that is
    what should fit the camera's computer (measure it there with `speed`)."""

    def __init__(self, ball_model, player_model, half=1.62, per_look=2):
        self.per_look = per_look
        self.ball, self.player, self.n, self.half = load_model(ball_model), load_model(player_model), 0, half
        self.tiles = [(x, y) for x in range(-1600, 1000, 480) for y in (-180, 60)]

    def look(self, paint, L, R, follow, t):
        spots = [(int(g[0] * PANO) - 320, int(np.tan(g[1]) * PANO) - 320) for g in follow.tiles(t, self.per_look)]
        while len(spots) < self.per_look:           # nothing else to check: search the pitch, square by square
            spots.append(self.tiles[self.n * 3 % len(self.tiles)])
            self.n += 1
        balls = []
        for x, y in spots:
            x, y = x // 40 * 40, y // 40 * 40       # snap, so the lookup tables are reused
            for a, b, c in boxes(self.ball, cv2.resize(paint.wide(L, R, x, y, 640, 640), (1280, 1280)), .05):
                balls.append(((x + a / 2) / PANO, float(np.arctan((y + b[1] / 2) / PANO)), c))
        w = int(self.half * 2 * PANO) // 64 * 64
        feet = [((x * 2 - w / 2) / PANO, float(np.arctan((b[3] * 2 - 320) / PANO)))
                for x, b, c in boxes(self.player, paint.wide(L, R, -w // 2, -320, w, 1088, .5), .35)]
        return balls, feet, [(x / PANO, (x + 640) / PANO) for x, _ in spots]


def load_model(path):
    """.onnx on any computer; .rknn on the camera's own AI chip (convert it once on a PC, see README)."""
    if path is None:
        return None
    if str(path).endswith(".rknn"):
        from rknnlite.api import RKNNLite
        m = RKNNLite()
        if m.load_rknn(str(path)) or m.init_runtime(core_mask=RKNNLite.NPU_CORE_AUTO):
            raise RuntimeError(f"cannot start {path}")
        return lambda im: np.asarray(m.inference(inputs=[im[None, :, :, ::-1]])[0])[0]     # the conversion does the scaling to 0..1
    import onnxruntime as ort
    s = ort.InferenceSession(str(path), providers=ort.get_available_providers())
    name = s.get_inputs()[0].name
    return lambda im: s.run(None, {name: (im[:, :, ::-1].astype(np.float32) / 255).transpose(2, 0, 1)[None]})[0][0]


def boxes(model, im, conf):
    """[(centre x, (x0, y centre, x1, bottom), conf)]"""
    if model is None:
        return []
    o = model(im)
    o = o[:, o[4] > conf]
    b = [[float(c[0] - c[2] / 2), float(c[1] - c[3] / 2), float(c[2]), float(c[3])] for c in o.T]
    keep = np.array(cv2.dnn.NMSBoxes(b, o[4].astype(float).tolist(), conf, .5)).flatten() if b else []
    return [(float(o[0, i]), (b[i][0], float(o[1, i]), b[i][0] + b[i][2], b[i][1] + b[i][3]), float(o[4, i])) for i in keep]


# ---------------------------------------------------------------- pictures in
class Pairs:
    """Puts left and right pictures together by capture time. A dropped picture costs one frame, it never shifts the rest."""

    def __init__(self, fps=FPS):
        self.q, self.tol, self.lone = (deque(), deque()), .5 / fps, [0, 0]

    def put(self, cam, t, im):
        self.q[cam].append((t, im))
        a, b = self.q
        while a and b:
            d = a[0][0] - b[0][0]
            if abs(d) <= self.tol:
                (t, L), (_, R) = a.popleft(), b.popleft()
                yield t, L, R
            else:
                old = 0 if d < 0 else 1
                self.q[old].popleft()
                self.lone[old] += 1


class FileSource:
    """Two recordings, for tests."""

    def __init__(self, left, right, start=0, seconds=None, shift=0.0):
        self.p, i = [], json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width,height", "-of", "json", left]))["streams"][0]
        self.w, self.h = i["width"], i["height"]
        for f, s in ((left, start), (right, start + shift)):
            self.p.append(subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(s), "-i", f] + (["-t", str(seconds)] if seconds else []) +
                                           ["-r", str(FPS), "-pix_fmt", "nv12", "-f", "rawvideo", "-"], stdout=subprocess.PIPE, bufsize=1 << 22))

    def __iter__(self):
        n, k = self.w * self.h * 3 // 2, 0
        while True:
            f = [p.stdout.read(n) for p in self.p]
            if min(map(len, f)) < n:
                return
            yield (k / FPS, *(np.frombuffer(b, np.uint8).reshape(self.h * 3 // 2, self.w) for b in f))
            k += 1

    def close(self):
        for p in self.p:
            p.kill()
            p.wait()


class GstSource:
    """Both cameras on the new board. One GStreamer pipeline, so both share one clock; the 4K recording runs in it too and does not
    wait for the live part (the live queue throws pictures away when it is behind)."""

    def __init__(self, left, right, w=3840, h=2160, record=None, mbit=FULL_MBIT, test=False):
        import gi
        gi.require_version("Gst", "1.0")
        from gi.repository import Gst
        Gst.init(None)
        self.Gst, self.w, self.h = Gst, w, h
        self.items, self.ready, self.pairs, self.stop = deque(), threading.Condition(), Pairs(), False
        text = ""
        for name, dev in (("left", left), ("right", right)):
            src = f"videotestsrc is-live=true pattern={dev}" if test else f"v4l2src device={dev} io-mode=dmabuf"
            text += (f"{src} ! video/x-raw,format=NV12,width={w},height={h},framerate={FPS}/1 ! tee name={name} "
                     f"{name}. ! queue leaky=downstream max-size-buffers=3 ! appsink name=s_{name} emit-signals=true sync=false max-buffers=2 drop=true ")
            if record:
                enc = "x264enc speed-preset=ultrafast tune=zerolatency ! video/x-h264,stream-format=avc,alignment=au" if test else f"mpph265enc bps={mbit * 1000000} gop={FPS * 2} ! h265parse"
                text += f"{name}. ! queue max-size-buffers=30 ! {enc} ! splitmuxsink muxer=matroskamux max-size-time=300000000000 location={record}/{name}_%03d.mkv "
        self.pipe = Gst.parse_launch(text)
        for cam, name in enumerate(("left", "right")):
            self.pipe.get_by_name("s_" + name).connect("new-sample", self._new, cam)
        self.pipe.set_state(Gst.State.PLAYING)

    def _new(self, sink, cam):
        s = sink.emit("pull-sample")
        b = s.get_buffer()
        ok, m = b.map(self.Gst.MapFlags.READ)
        if ok:
            im = np.frombuffer(m.data, np.uint8)[:self.w * self.h * 3 // 2].reshape(-1, self.w).copy()
            b.unmap(m)
            with self.ready:
                self.items.extend(self.pairs.put(cam, b.pts / 1e9, im))
                while len(self.items) > 8:          # live part too slow: skip pictures, never fall behind
                    self.items.popleft()
                self.ready.notify()
        return self.Gst.FlowReturn.OK

    def __iter__(self):
        while not self.stop:
            with self.ready:
                if not self.items and not self.ready.wait(5):
                    raise RuntimeError("no picture from the cameras for 5 seconds")
                item = self.items.popleft() if self.items else None
            if item:
                yield item

    def close(self):
        self.stop = True
        self.pipe.send_event(self.Gst.Event.new_eos())
        self.pipe.get_bus().timed_pop_filtered(5 * self.Gst.SECOND, self.Gst.MessageType.EOS | self.Gst.MessageType.ERROR)
        self.pipe.set_state(self.Gst.State.NULL)


# ---------------------------------------------------------------- pictures out
def encoder():
    """The board's own video chip when ffmpeg has it, otherwise the processor."""
    have = subprocess.run(["ffmpeg", "-hide_banner", "-encoders"], capture_output=True, text=True).stdout
    return ["-c:v", "h264_rkmpp"] if "h264_rkmpp" in have and os.path.exists("/dev/mpp_service") else ["-c:v", "libx264", "-preset", "veryfast", "-tune", "zerolatency"]


class Sender:
    """One encode, two places: a file that always grows, and the live address. When the internet drops only the live part stops, and it
    tries again every 2 seconds. Without a microphone a silent track is sent: YouTube expects sound."""

    def __init__(self, file, url=None, mbit=6, mic=None, w=OW, h=OH):
        out = [f"[f=matroska:onfail=ignore]{file}"]
        if url:
            out.append("[f=fifo:fifo_format=flv:drop_pkts_on_overflow=1:attempt_recovery=1:recover_any_error=1:recovery_wait_time=2"
                       f":restart_with_keyframe=1:queue_size=600:onfail=ignore:format_opts=flvflags=no_duration_filesize]{url}")
        sound = ["-f", "alsa", "-itsoffset", str(DELAY), "-i", mic] if mic else ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
        self.err = deque(maxlen=20)
        self.p = subprocess.Popen(["ffmpeg", "-hide_banner", "-loglevel", "warning", "-y", "-f", "rawvideo", "-pix_fmt", "nv12", "-s", f"{w}x{h}", "-r", str(FPS), "-i", "-"] + sound +
                                  ["-map", "0:v", "-map", "1:a"] + encoder() + ["-b:v", f"{mbit}M", "-maxrate", f"{mbit}M", "-bufsize", f"{mbit * 2}M", "-g", str(FPS * 2), "-pix_fmt", "nv12",
                                   "-c:a", "aac", "-b:a", "128k", "-shortest", "-flags", "+global_header", "-f", "tee", "|".join(out)], stdin=subprocess.PIPE, stderr=subprocess.PIPE, text=False)
        self.file, self.url, self.bad, self.n, self.lost = Path(file), url, 0.0, 0, 0
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self):
        for line in self.p.stderr:
            line = line.decode(errors="replace").strip()
            if self.url:
                line = line.replace(self.url, "<live address>")      # the address holds the secret stream key
            self.err.append(line)
            if "ecover" in line or "Connection" in line or "Broken pipe" in line or "rror" in line:
                self.bad = 0.0 if "Recovery successful" in line else time.time()

    def write(self, im):
        self.n += 1
        self.lost += not self.url or time.time() - self.bad < 5
        self.p.stdin.write(im.data)

    def close(self):
        self.p.stdin.close()
        try:
            self.p.wait(15)
        except subprocess.TimeoutExpired:
            self.p.kill()
        self.file.with_name("live.json").write_text(json.dumps({"pictures": self.n, "not_live": self.lost}))   # upload.py: is all of it on YouTube?


class Live(threading.Thread):
    """Cameras -> follow cam -> file and stream (without a file: only the preview). status() is what the phone page shows."""

    def __init__(self, source, cal, file, url=None, finder=None, mbit=6, mic=None, looks=3, paced=True):
        super().__init__(daemon=True)
        self.src, self.rig = source, rig_for(cal, source.w, source.h)
        self.paint, self.eyes, self.follow = Painter(self.rig), Painter(self.rig), Follow(self.rig)
        self.out, self.finder, self.looks, self.paced = Sender(file, url, mbit, mic) if file else None, finder, looks, paced
        self.buf, self.last, self.n, self.t0, self.err, self.halt = deque(), None, 0, time.time(), "", False
        self.mark = Mark()
        self.ms, self.look_ms, self.now, self.first, self.sent = 0.0, 0.0, None, None, 0

    def _eyes(self):
        seen = -1
        while not self.halt:
            now = self.now
            if now is None or now[0] - seen < 1 / self.looks:
                time.sleep(.004)
                continue
            a = time.time()
            seen = now[0]
            self.eyes.lut, self.eyes.uv, self.eyes.gain = self.paint.lut, self.paint.uv, self.paint.gain
            self.follow.update(now[0], *self.finder.look(self.eyes, now[1], now[2], self.follow, now[0]))
            self.look_ms = self.look_ms * .8 + (time.time() - a) * 200

    def step(self, t, L, R):
        """One picture in, one picture out: the one from DELAY seconds ago."""
        self.buf.append((t, L, R))
        if t - self.buf[0][0] >= DELAY:
            self._out(*self.buf.popleft())

    def _out(self, t, L, R):
        a = time.time()
        self.n += 1
        if not self.out and self.n % 3:             # only a preview: 10 pictures a second keep the camera cool
            return
        if self.n % 15 == 0 or self.paint.gain is None:
            self.paint.match(L, R)
        v = self.follow.view(t)
        im = self.paint.draw(L, R, *v)
        self.mark.put(im)
        self.last = im
        self.view = v
        self.ms = self.ms * .95 + (time.time() - a) * 50
        if self.out:                                # a picture lost by a camera is shown twice, so sound and clock stay right
            self.first = t if self.first is None else self.first
            for _ in range(min(90, max(1, round((t - self.first) * FPS) + 1 - self.sent))):
                self.out.write(self.last)
                self.sent += 1

    def run(self):
        if self.finder and self.paced:
            threading.Thread(target=self._eyes, daemon=True).start()
        try:
            for t, L, R in self.src:
                if self.halt:
                    break
                self.now = (t, L, R)
                if self.finder and not self.paced and round(t * FPS) % round(FPS / self.looks) == 0:
                    self.follow.update(t, *self.finder.look(self.eyes, L, R, self.follow, t))
                self.step(t, L, R)
            while self.buf and self.out:            # the last seconds are still waiting
                self._out(*self.buf.popleft())
        except Exception as e:
            self.err = f"{type(e).__name__}: {e}"
        finally:
            self.halt = True
            self.src.close()
            if self.out:
                self.out.close()

    def finish(self):
        self.halt = True
        self.join(25)

    def jpeg(self, width=960):
        if self.last is None:
            return None
        im = cv2.resize(cv2.cvtColor(self.last, cv2.COLOR_YUV2BGR_NV12), (width, width * 9 // 16))
        return cv2.imencode(".jpg", im, [cv2.IMWRITE_JPEG_QUALITY, 72])[1].tobytes()

    def status(self):
        s, f = max(1e-3, time.time() - self.t0), self.follow
        t = self.now[0] if self.now else 0
        return dict(on=not self.halt, seconds=round(s), pictures=self.n, fps=round(self.n / s, 1), draw_ms=round(self.ms, 1), look_ms=round(self.look_ms),
                    ball="seen" if t - f.seen < .8 else "searching", view="you steer" if f.manual and t < f.manual[1] else "follow cam",
                    stream=None if not self.out or not self.out.url else "reconnecting" if time.time() - self.out.bad < 5 else "sending", lone=getattr(getattr(self.src, "pairs", None), "lone", [0, 0]),
                    error=self.err, at=[round(float(x), 4) for x in getattr(self, "view", (0, 0, 0))])


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("files", help="run the live software on a recording, as fast as this computer can")
    f.add_argument("left"); f.add_argument("right"); f.add_argument("-o", "--out", default="live.mkv"); f.add_argument("--start", type=float, default=0); f.add_argument("--seconds", type=float)
    f.add_argument("--shift", type=float, default=0, help="right recording starts this many seconds later"); f.add_argument("--ball"); f.add_argument("--players"); f.add_argument("--looks", type=int, default=3)
    s = sub.add_parser("speed", help="time every step on this computer")
    s.add_argument("--size", default="3840x2160"); s.add_argument("--ball"); s.add_argument("--players")
    for q in (f, s):
        q.add_argument("--cal", required=True)
    a = ap.parse_args()
    cal = json.loads(Path(a.cal).read_text())
    if a.cmd == "files":
        src = FileSource(a.left, a.right, a.start, a.seconds, a.shift)
        x = Live(src, cal, a.out, finder=Finder(a.ball, a.players) if a.ball or a.players else None, looks=a.looks, paced=False)
        x.log = []
        x.run()
        print(x.status(), *x.out.err, sep="\n")
        return
    w, h = map(int, a.size.split("x"))
    rng = np.random.default_rng(0)
    L = cv2.resize(rng.integers(40, 200, (h * 3 // 32, w // 16), np.uint8), (w, h * 3 // 2))
    p, n = Painter(Rig(cal, w, h)), 60
    p.match(L, L)
    for name, yaw in (("one camera in view", -.6), ("both cameras in view", 0.0)):
        t = time.time()
        for i in range(n):
            p.draw(L, L, yaw + i * .001, .1, rad(45))
        print(f"{name}: {(time.time() - t) / n * 1000:.1f} ms per picture (must stay below 33)")
    if a.ball or a.players:
        d, fo = Finder(a.ball, a.players), Follow()
        fo.update(0, [(.1, .1, .9)], [])
        d.look(p, L, L, fo, 0)
        t = time.time()
        for _ in range(5):
            d.look(p, L, L, fo, 0)
        print(f"one look for ball and players: {(time.time() - t) / 5 * 1000:.0f} ms (3 looks a second needs 330 or less)")


if __name__ == "__main__":
    main()
