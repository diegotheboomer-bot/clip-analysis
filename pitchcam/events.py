"""Possession, passes and shots from the ball track and the player positions (test version).

    python3 pitchcam/events.py pano5.mp4 pitchcam/testdata/pano5_points.json dets.json

Needs the outputs of `pitchmap.py track` (pano.positions.csv, pano.tracks.jsonl) and the ball detector's
candidates (dets.json). Writes pano.events.json and prints the events.

How it decides:
- Possession: the ball is with a player when it is within POSS_R of them. Players of both teams that close, or
  control flipping between the teams within CONTEST_S, is "contested" (a duel, a scramble, the ball bouncing about).
- Pass: the ball leaves one player and reaches another. Same team = pass, other team = intercepted. Very short
  touches (under PASS_MIN_M) are dribbling, not passes.
- Shot: after a kick, the ball heads for a goal: its straight-line path crosses the goal line within SHOT_POST_MARGIN
  of the goal, fast enough, from close enough. Outcome: goal (crosses between the posts), keeper (the keeper gets it),
  blocked (an outfield player gets it), off target / unknown.

Known limits: the ball position on the pitch is only right when the ball is on the ground (a ball in the air
projects too far away); the ball track has gaps; the keeper's role comes from the player pipeline.
"""
import csv
import json
import math
import sys
from pathlib import Path

import numpy as np

import balltrack
import pitchmap

FPS = 30.0
POSS_R = 2.3            # m: ball this close to a player's dot = that player has it (ball + feet + ~1 m tracking error on the run)
CONTEST_R = 1.5         # m: both teams this close to the ball, and about equally close, = a duel
CONTEST_GAP = 0.5       # m: "about equally close"
HOLD_MARGIN = 0.6       # m: someone else must be this much closer to take the ball off the current holder
MIN_CONTROL = 2         # ball frames (sampled every 3 video frames, so ~0.2 s) to count as a touch
CONTEST_S = 1.5         # s: control flipping between teams faster than this = contested, not two possessions
NO_TOUCH_S = 0.7        # s: a spell this short by one player between two others is checked for a real touch
NO_TOUCH_DEV = 1.0      # m: ...and dropped if the ball kept going straight past them (within this of the straight line)
PASS_MIN_M = 3.0        # m: the ball must travel this far between two different players (a dribble never changes player)
SHIELD_R = 2.0          # m: an opponent this close to the ball while the holder keeps it is challenging (owner's marks: ~1.6 m)
HOLD_MIN_S = 0.5        # s: someone "had" the ball only after controlling it this long (a quick touch on a loose ball isn't possession)
SHIELD_S = 0.5          # s: an opponent this long at the ball while the holder keeps it = shielding
HOLD_GAP_S = 0.7       # s: someone had the ball if their control ended this recently before a challenge
MERGE_S = 0.5           # s: contested spells closer than this are one scramble
PASS_MAX_S = 5.0        # s: longer gaps with nobody on the ball are not one pass
GOAL_W = 7.32           # m: goal width (Laws of the Game)
SHOT_POST_MARGIN = 3.0  # m: a shot that misses the post by up to this much still counts as a shot (off target)
SHOT_MIN_SPEED = 9.0    # m/s: slower balls towards goal are passes or dribbles
SHOT_MAX_DIST = 35.0    # m: from further away it is a clearance or long ball, not a shot
CONTROL = False         # True = possession only from control (seen foot, dribbling, touch); off for now: scored worse on passes (docs/HISTORY.md)
DRIBBLE_R = 1.5         # m: while dribbling the ball stays this close to the player's dot (ball + feet + tracking error)
DRIBBLE_DV = 2.0        # m/s: ...and moves with them: ball and player velocities differ by less than this
TOUCH_DV = 4.0          # m/s: the ball's velocity changes this much next to a player = they touched it (it only changes direction when touched)
VEL_SPAN = 2            # ball samples each side for velocities (~0.4 s): the ball position jitters ~0.4 m per sample
DRIBBLE_WIN = 3         # ball samples each side (~0.3 s) the ball must stay with the player to count as dribbling
AIR_SPEED = 40.0
FOOT_TOUCH = 0.15       # ball within this share of the player's box height of a seen foot point = touching it (~0.25 m)
FLY_V = 8.0             # m/s: the ball never slowed below this while "with" a player = it flew past them (controlling it slows it;
                        # test clip: fly-bys 9.7-18.6 m/s at their slowest, real touches 0.4-6.0; checked against the owner's marks)
FOOT_MATCH_M = 1.5      # m: a posed box belongs to the tracked player whose dot is this close        # m/s: faster "movement" on the pitch means the ball is in the air (projection is wrong)


def load_players(csv_file):
    """{frame: [(id, role, x, y)]} from pano.positions.csv; referee left out (touches by the referee are not possession)."""
    out = {}
    for r in csv.DictReader(open(csv_file)):
        if r["role"] == "Referee":
            continue
        team = "A" if r["role"].endswith("A") else "B"
        out.setdefault(int(r["frame"]), []).append((r["track_id"], r["role"], team, float(r["x_m"]), float(r["y_m"])))
    return out


def ball_on_pitch(video, points_file, dets_file):
    """Ball track ({frame: (x_m, y_m, estimated)}) on the pitch, plus pitch length and width."""
    base = Path(video).with_suffix("")
    geo = pitchmap.Geometry(f"{base}.geometry.npz")
    pts = {k: v for k, v in json.loads(Path(points_file).read_text())["points"].items() if v}
    import cv2
    Hs, L, W = pitchmap.calibrate(pts, geo, cv2.imread(f"{base}.background.jpg"))
    dets = json.loads(Path(dets_file).read_text())
    tr = balltrack.track_long(dets, players=balltrack.load_players(f"{base}.tracks.jsonl"))
    out, pix = {}, {}
    for f, (x, y, conf, est) in sorted(tr.items()):
        seen = geo.to_camera([(x, y)])[0]
        if not seen:
            continue
        q = [Hs[c] @ np.r_[px, 1] for c, px in seen]
        xy = np.mean([v[:2] / v[2] for v in q], axis=0)
        out[f] = (float(xy[0]), float(xy[1]), bool(est))
        pix[f] = (seen, bool(est))   # camera pixels, for fitting a shot's flight (goals.py)
    ball_on_pitch.px = pix
    ball_on_pitch.geo, ball_on_pitch.Hs = geo, Hs
    def to_m(x, y):
        seen = geo.to_camera([(x, y)])[0]
        if not seen:
            return None
        q = [Hs[c] @ np.r_[px, 1] for c, px in seen]
        return tuple(np.mean([v[:2] / v[2] for v in q], axis=0))
    ball_on_pitch.to_m = to_m
    return out, L, W


def foot_touches(pose_file, players, to_m):
    """{frame: player id} where the ball is at one of the player's SEEN feet (pose.py; estimated feet don't count).
    Direct evidence of a touch, so it beats "nearest player" in possession()."""
    import pose as PO
    out = {}
    for line in open(pose_file):
        d = json.loads(line)
        f, (bx, by) = d["frame"], d["ball"]
        best = None
        for p in d["people"]:
            h = p["box"][3] - p["box"][1]
            k = p["kps"]
            dist = min((math.hypot(k[i][0] - bx, k[i][1] - by) for i in PO.FEET if k[i][2] >= PO.POINT_OK and not k[i][3]), default=1e9)
            if dist <= FOOT_TOUCH * h + 4 and (best is None or dist < best[0]):
                best = (dist, p["box"])
        if not best:
            continue
        b = best[1]
        m = to_m((b[0] + b[2]) / 2, b[3])
        ps = players.get(f) or players.get(f - 1) or players.get(f + 1) or []
        if m and ps:
            d2, pid = min((math.hypot(x - m[0], y - m[1]), pid) for pid, role, t, x, y in ps)
            if d2 <= FOOT_MATCH_M:
                out[f] = pid
    # a ball rolling past a foot is near it for one sample; a real touch keeps it there a little longer
    return {f: p for f, p in out.items() if any(out.get(g) == p for g in range(f - 6, f + 7) if g != f)}


def possession(ball, players, feet=None):
    """Per ball frame: ('A' | 'B' | 'contested' | 'loose', player id or None, distance).
    Nearest player within POSS_R has the ball. An opponent close by is normal marking, not a duel: contested only
    when the nearest of each team are about equally close (within CONTEST_GAP) and both within CONTEST_R. The current
    holder keeps the ball until someone is clearly closer (HOLD_MARGIN), so tracking noise doesn't flip it."""
    if CONTROL:
        return control(ball, players, feet)
    state, holder = {}, None
    feet = feet or {}
    team_of = {pid: t for ps in players.values() for pid, role, t, x, y in ps}
    for f, (bx, by, _) in sorted(ball.items()):
        ps = players.get(f) or players.get(f - 1) or players.get(f + 1) or []
        near = sorted((math.hypot(x - bx, y - by), pid, team) for pid, role, team, x, y in ps)
        if f in feet:   # seen foot on the ball: that player has it, whoever is nearest by dots
            t = next((team for pid, role, team, x, y in ps if pid == feet[f]), None)
            if t:
                # both teams' feet on the ball within CONTEST_S: a duel, not a change of possession
                other = any(g in feet and feet[g] != feet[f] and team_of.get(feet[g]) not in (None, t) for g in range(f - int(CONTEST_S * FPS), f))
                state[f] = ("contested" if other else t, feet[f], 0.0); holder = None if other else (feet[f], t)
                continue
        if not near or near[0][0] > POSS_R:
            state[f] = ("loose", None, near[0][0] if near else None); holder = None
            continue
        d1, p1, t1 = near[0]
        opp = next(((d, p, t) for d, p, t in near if t != t1), None)
        if opp and opp[0] <= CONTEST_R and opp[0] - d1 < CONTEST_GAP:
            state[f] = ("contested", p1, d1); holder = None
            continue
        if holder:
            hd = next((d for d, p, t in near if p == holder[0]), None)
            if hd is not None and hd <= POSS_R and hd - d1 < HOLD_MARGIN:
                d1, p1, t1 = hd, holder[0], holder[1]
        holder = (p1, t1)
        state[f] = (t1, p1, d1)
    return state


def control(ball, players, feet=None):
    """Per ball frame, like possession(), but a player only has the ball when they control it (owner, 3 Dec):
    a seen foot on the ball (pose), or dribbling = the ball stays within DRIBBLE_R of them over ~0.6 s and moves with
    them (same velocity within DRIBBLE_DV). Being the nearest player, or an opponent standing next to the ball, is not
    possession. Both teams controlling at once (each meets the rule) is contested. Otherwise the ball is loose / in
    flight; team_possession() then keeps the team of the last controller.
    Not handled yet (owner: later): a player retrieving a ball nobody else can reach before touching it."""
    feet = feet or {}
    keys = sorted(ball)
    team_of = {pid: t for ps in players.values() for pid, role, t, x, y in ps}
    def pos(f, pid):
        for g in (f, f - 1, f + 1):
            for q, role, t, x, y in players.get(g, ()):
                if q == pid:
                    return x, y
        return None
    def vel(n, pid=None):   # m/s over neighbouring ball samples
        a, b = keys[max(0, n - VEL_SPAN)], keys[min(len(keys) - 1, n + VEL_SPAN)]   # long enough to average out ball jitter
        if b == a:
            return 0.0, 0.0
        pa, pb = (ball[a][:2], ball[b][:2]) if pid is None else (pos(a, pid), pos(b, pid))
        if pa is None or pb is None:
            return None
        return (pb[0] - pa[0]) * FPS / (b - a), (pb[1] - pa[1]) * FPS / (b - a)
    def dribbling(n, pid):
        ok = 0
        for m in range(max(0, n - DRIBBLE_WIN), min(len(keys), n + DRIBBLE_WIN + 1)):
            p = pos(keys[m], pid)
            if p is None or math.hypot(ball[keys[m]][0] - p[0], ball[keys[m]][1] - p[1]) > DRIBBLE_R:
                continue
            vb, vp = vel(m), vel(m, pid)
            if vp is not None and math.hypot(vb[0] - vp[0], vb[1] - vp[1]) < DRIBBLE_DV:
                ok += 1
        span = min(len(keys), n + DRIBBLE_WIN + 1) - max(0, n - DRIBBLE_WIN)
        return ok >= max(2, span - 2)   # with the player on nearly every sample (allows a noisy sample or two)
    state, touch_next = {}, {}
    for n, f in enumerate(keys):
        bx, by = ball[f][:2]
        ps = players.get(f) or players.get(f - 1) or players.get(f + 1) or []
        if f in feet and team_of.get(feet[f]):
            t = team_of[feet[f]]
            other = any(g in feet and feet[g] != feet[f] and team_of.get(feet[g]) not in (None, t) for g in range(f - int(CONTEST_S * FPS), f))
            state[f] = ("contested" if other else t, feet[f], 0.0)
            continue
        near = sorted((math.hypot(x - bx, y - by), pid, t) for pid, role, t, x, y in ps if math.hypot(x - bx, y - by) <= DRIBBLE_R)
        ctrl = [(d, pid, t) for d, pid, t in near if dribbling(n, pid)]
        if not ctrl and near and 0 < n < len(keys) - 1:   # a touch: the ball's velocity jumps next to the nearest player
            a0, a1, a2 = keys[n - 1], f, keys[n + 1]
            v0 = ((ball[a1][0] - ball[a0][0]) * FPS / (a1 - a0), (ball[a1][1] - ball[a0][1]) * FPS / (a1 - a0))
            v1 = ((ball[a2][0] - ball[a1][0]) * FPS / (a2 - a1), (ball[a2][1] - ball[a1][1]) * FPS / (a2 - a1))
            if math.hypot(v1[0] - v0[0], v1[1] - v0[1]) > TOUCH_DV and (len(near) == 1 or near[1][2] == near[0][2] or near[1][0] - near[0][0] > CONTEST_GAP):
                ctrl = [near[0]]
                touch_next[keys[n + 1]] = near[0]
        if not ctrl and f in touch_next:
            ctrl = [touch_next[f]]
        if not ctrl:
            state[f] = ("loose", None, near[0][0] if near else None)
        elif len({t for d, pid, t in ctrl}) > 1 and next(d for d, pid, t in ctrl if t != ctrl[0][2]) - ctrl[0][0] < CONTEST_GAP:
            state[f] = ("contested", ctrl[0][1], ctrl[0][0])   # both teams on it and about equally close; a marker a step behind is not
        else:
            state[f] = (ctrl[0][2], ctrl[0][1], ctrl[0][0])
    return state


def touches(state):
    """Runs of control: [(first frame, last frame, team or 'contested', player)]."""
    runs, cur = [], None
    for f in sorted(state):
        s, pid, _ = state[f]
        if s == "loose":
            cur = None
            continue
        key = (s, pid)
        if cur and cur[3] == key and f - cur[1] <= 6:
            cur[1] = f
        else:
            cur = [f, f, s, key]
            runs.append(cur)
    out = []
    for a, b, s, (_, pid) in runs:
        n = sum(1 for f in state if a <= f <= b)
        if n >= MIN_CONTROL or s == "contested":
            out.append((a, b, s, pid))
    return out


def drop_fly_by(runs, ball, feet=None):
    """A defender (or anyone) the ball runs past without changing direction did not touch it: the ball only turns
    when kicked. Drop short spells whose ball positions stay on the straight line from the previous spell to the next."""
    out = []
    for r in runs:   # one player's contested frames next to their own control are one spell
        if out and out[-1][3] == r[3] and r[0] - out[-1][1] <= 6:
            p = out[-1]; out[-1] = (p[0], r[1], p[2] if p[2] != "contested" else r[2], p[3])
        else:
            out.append(tuple(r))
    i = 1
    while i < len(out) - 1:
        a, b, s, pid = out[i]
        pa, pb = out[i - 1], out[i + 1]
        seen_foot = any((feet or {}).get(g) == pid for g in range(a, b + 1))
        if not seen_foot and s in ("A", "B") and min_speed(ball, a, b) > FLY_V:
            del out[i]
            continue
        if (b - a) / FPS <= NO_TOUCH_S and pa[3] != pid and pb[3] != pid and not seen_foot:
            p0, p1 = np.array(ball[pa[1]][:2]), np.array(ball[pb[0]][:2])
            d = p1 - p0; n = np.linalg.norm(d)
            if n > 1.0:
                mid = [np.array(ball[f][:2]) for f in ball if a <= f <= b]
                dev = max(abs(d[0] * (q[1] - p0[1]) - d[1] * (q[0] - p0[0])) / n for q in mid)
                if dev < NO_TOUCH_DEV:
                    del out[i]
                    continue
        i += 1
    return out


def min_speed(ball, a, b, span=2):
    """Slowest ball speed (m/s) during frames a..b, each over +-span samples (the position jitters ~0.4 m per sample)."""
    ks = sorted(ball); out = 1e9
    for i, f in enumerate(ks):
        if a <= f <= b:
            p, q = ks[max(0, i - span)], ks[min(len(ks) - 1, i + span)]
            if q > p: out = min(out, math.hypot(ball[q][0] - ball[p][0], ball[q][1] - ball[p][1]) * FPS / (q - p))
    return out


def clean_runs(state, ball, feet=None):
    """Spells of real control: touches() without players the ball only ran past."""
    return drop_fly_by(touches(state), ball, feet)


def team_possession(ball, runs):
    """Per ball frame: the team of the last real touch ('A' / 'B'), 'contested' during a duel, 'loose' before the
    first touch or when nobody touches the ball for more than PASS_MAX_S. A ball in flight between teammates, or a
    defender standing close without touching it, does not change possession."""
    out, k, cur, last_end = {}, 0, "loose", None
    for f in sorted(ball):
        while k < len(runs) and runs[k][0] <= f:
            cur, last_end = runs[k][2], runs[k][1]; k += 1
        if cur == "contested" and last_end is not None and f > last_end:
            prev = [r[2] for r in runs[:k] if r[2] != "contested"]
            cur = prev[-1] if prev else "loose"
        if last_end is not None and (f - last_end) / FPS > PASS_MAX_S and not (k < len(runs) and runs[k - 1][0] <= f <= runs[k - 1][1]):
            out[f] = "loose"
        else:
            out[f] = cur
    return out


def challenge_kind(start, end, runs, feet, team_of):
    """What sort of challenge a contested spell is (the owner's three kinds):
    - shielding: a team had the ball just before, kept it after, and no opponent foot was seen on the ball;
    - tackle: someone had the ball and an opponent got a foot to it, or the ball changed team (won=True);
    - loose: nobody had the ball just before (in flight / bouncing) and both teams went for it."""
    before = [r for r in runs if r[2] in ("A", "B") and r[1] <= start and (start - r[1]) / FPS <= HOLD_GAP_S
              and (r[1] - r[0]) / FPS >= HOLD_MIN_S]
    after = [r for r in runs if r[2] in ("A", "B") and r[0] >= end]
    if not before:
        return dict(kind="loose", team=None)
    team, holder = before[-1][2], before[-1][3]
    nxt = after[0][2] if after else None
    opp_foot = any(team_of.get(p) not in (None, team) for f, p in feet.items() if start - 3 <= f <= end + 3)
    if nxt == team and not opp_foot:
        return dict(kind="shielding", team=team, player=holder)
    return dict(kind="tackle", team=team, player=holder, won=bool(nxt and nxt != team))


def shielding(state, runs, ball, players, ev):
    """The holder keeps the ball while an opponent stays within CONTEST_R of it for SHIELD_S or more."""
    out, cur = [], None
    taken = [(e["start"], e["end"]) for e in ev if e["type"] == "contested"]
    for f in sorted(state):
        s, pid, _ = state[f]
        opp = None
        if s in ("A", "B") and pid:
            ps = players.get(f) or players.get(f - 1) or players.get(f + 1) or []
            bx, by = ball[f][:2]
            opp = min((math.hypot(x - bx, y - by) for q, r, t, x, y in ps if t != s), default=99)
        if opp is not None and opp <= SHIELD_R:
            if cur and cur["player"] == pid and f - cur["end"] <= 6:
                cur["end"] = f
            else:
                cur = dict(type="contested", kind="shielding", start=f, end=f, team=s, player=pid)
                out.append(cur)
        else:
            cur = None
    return [e for e in out if (e["end"] - e["start"]) / FPS >= SHIELD_S
            and not any(min(e["end"], b) - max(e["start"], a) > (e["end"] - e["start"]) / 2 for a, b in taken)]   # mostly inside a duel/tackle


def velocity(ball, f0, f1):
    a, b = ball[f0], ball[f1]
    dt = (f1 - f0) / FPS
    return ((b[0] - a[0]) / dt, (b[1] - a[1]) / dt) if dt > 0 else (0.0, 0.0)


def shot_check(ball, f_kick, L, W):
    """Is the ball heading for a goal after the kick at f_kick? Uses the first ~0.5 s of flight."""
    later = [f for f in sorted(ball) if f_kick < f <= f_kick + 15 and not ball[f][2]]
    if len(later) < 2:
        return None
    vx, vy = velocity(ball, f_kick, later[-1])
    speed = math.hypot(vx, vy)
    if speed < SHOT_MIN_SPEED or speed > AIR_SPEED:
        return None
    x, y = ball[f_kick][:2]
    gx = L / 2 if vx > 0 else -L / 2
    if abs(vx) < 1e-6 or abs(gx - x) > SHOT_MAX_DIST:
        return None
    t = (gx - x) / vx
    y_at = y + vy * t
    if abs(y_at) > GOAL_W / 2 + SHOT_POST_MARGIN:
        return None
    return dict(goal="right" if gx > 0 else "left", speed=round(float(speed), 1), dist=round(float(abs(gx - x)), 1),
                on_target=bool(abs(y_at) <= GOAL_W / 2), aim_y=round(float(y_at), 1))


def events(ball, players, L, W, feet=None):
    state = possession(ball, players, feet)
    runs = clean_runs(state, ball, feet)
    ev = []
    # contested spells: consecutive runs flipping team within CONTEST_S, or a run of contested frames
    for a, b, s, pid in runs:
        if s == "contested":
            ev.append(dict(type="contested", start=a, end=b))
    team = {pid: t for ps in players.values() for pid, role, t, x, y in ps}
    for (a0, b0, s0, p0), (a1, b1, s1, p1) in zip(runs, runs[1:]):
        # a ball played out of a duel (or into one) is still a pass when it travels far enough: use the nearest
        # player's team. Short changes inside a scramble stay contested (PASS_MIN_M below).
        c0, c1 = s0 == "contested", s1 == "contested"
        s0, s1 = team.get(p0, s0) if c0 else s0, team.get(p1, s1) if c1 else s1
        if p0 == p1 or (c0 and c1):
            continue
        gap = (a1 - b0) / FPS
        if gap > PASS_MAX_S:
            continue
        d = math.hypot(ball[a1][0] - ball[b0][0], ball[a1][1] - ball[b0][1])
        # the ball is "with" a player from POSS_R away, so ball travel undercounts short passes: also use how far
        # apart the passer (when it left) and the receiver (when it arrived) were
        where = lambda f, p: next(((x, y) for q, r, t, x, y in players.get(f, []) if q == p), None)
        w0, w1 = where(b0, p0), where(a1, p1)
        if w0 and w1:
            d = max(d, math.dist(w0, w1))
        shot = shot_check(ball, b0, L, W)
        if shot:
            keeper = s1 != s0 and any(r[0] == p1 and r[1].startswith("Keeper") for r in players.get(a1, []))
            shot["outcome"] = "keeper" if keeper else ("blocked" if s1 != s0 else "teammate")
            ev.append(dict(type="shot", frame=b0, team=s0, player=p0, **shot))
            continue
        if d < PASS_MIN_M:
            if s0 != s1 and gap < CONTEST_S and not (c0 or c1):
                ev.append(dict(type="contested", start=b0, end=a1))
            continue
        ev.append(dict(type="pass" if s0 == s1 else "intercepted", frame=b0, team=s0, from_player=p0, to_player=p1,
                       arrive=a1, metres=round(d, 1)))
    # a shot that nobody touches afterwards (goal, wide, or the track lost it)
    for a, b, s, pid in runs[-1:]:
        shot = shot_check(ball, b, L, W)
        if shot:
            ev.append(dict(type="shot", frame=b, team=s, player=pid, outcome="unknown", **shot))
    ev.sort(key=lambda e: e.get("frame", e.get("start")))
    # one scramble = one contested spell: join spells less than CONTEST_S apart
    merged = []
    for e in ev:
        if e["type"] == "contested" and merged and merged[-1]["type"] == "contested" and (e["start"] - merged[-1]["end"]) / FPS < MERGE_S:
            merged[-1]["end"] = max(merged[-1]["end"], e["end"])
        else:
            merged.append(e)
    ev = merged
    team_of = {pid: t for ps in players.values() for pid, role, t, x, y in ps}
    for e in ev:
        if e["type"] == "contested":
            e.update(challenge_kind(e["start"], e["end"], runs, feet or {}, team_of))
    ev += shielding(state, runs, ball, players, ev)
    ev.sort(key=lambda e: e.get("frame", e.get("start")))
    share = {}
    for s in team_possession(ball, runs).values():
        share[s] = share.get(s, 0) + 1
    return ev, share


def main():
    video, points_file, dets_file = sys.argv[1:4]
    base = Path(video).with_suffix("")
    ball, L, W = ball_on_pitch(video, points_file, dets_file)
    players = load_players(f"{base}.positions.csv")
    feet = foot_touches(f"{base}.pose.jsonl", players, ball_on_pitch.to_m) if Path(f"{base}.pose.jsonl").exists() else None
    if feet is not None:
        print(f"Seen-foot touches: {len(feet)} ball frames")
    ev, share = events(ball, players, L, W, feet)
    tot = sum(share.values())
    print("Ball frames: " + ", ".join(f"{k} {100 * v / tot:.0f}%" for k, v in sorted(share.items())))
    for e in ev:
        t = e.get("frame", e.get("start")) / FPS
        print(f"{int(t // 60):02d}:{t % 60:04.1f}  " + "  ".join(f"{k}={v}" for k, v in e.items() if k not in ("frame",)))
    Path(f"{base}.events.json").write_text(json.dumps(dict(possession=share, events=ev,
        state=team_possession(ball, clean_runs(possession(ball, players, feet), ball, feet))), indent=1))


if __name__ == "__main__":
    main()
