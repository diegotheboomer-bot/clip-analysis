"""Data for the match dashboard (pitchcam/web/match/index.html): positions, ball, possession, events and per-player
stats in one JSON file.

    python3 pitchcam/web/match/build_data.py pano5.mp4 pitchcam/testdata/pano5_points.json dets.json -o match.json
"""
import argparse, csv, json, math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import events as E
import pitchmap

STEP = 3   # video frames between samples (the ball is tracked every 3rd frame), 10 per second at 30 fps


def label(pid):
    """team_a_4 -> A4, keeper_a_1 -> GK A, referee_1 -> REF"""
    p = pid.split("_")
    if p[0] == "team": return p[1].upper() + p[2]
    if p[0] == "keeper": return "GK " + p[1].upper()
    return "REF"


FOOT_OFFSET = 0.6   # m: a controlled ball is drawn this far from the player's dot, on the side the detector saw it
MAX_SPEED = 32.0    # m/s: faster than a hard shot = a wrong detection or a ball in the air; dropped
SMOOTH = 2          # samples each side for the light smoothing of free-ball stretches


def clean_ball(ball, state, players, frames):
    """Ball path for the 2D map that obeys the physics: with a player it stays at their feet; between a release and
    the next touch it travels in a straight line (it only turns when kicked, touched or bouncing); anything else is
    smoothed with impossible jumps removed. Returns {frame: (x, y)} on every player sample frame."""
    import numpy as np
    pos = {f: {pid: (x, y) for pid, _, _, x, y in ps} for f, ps in players.items()}
    keys = sorted(ball)
    # 1) drop impossible jumps (wrong detection or ball in the air projecting far away)
    good, last = {}, None
    for f in keys:
        x, y = ball[f][:2]
        if last is not None and math.dist((x, y), good[last]) / ((f - last) / E.FPS) > MAX_SPEED:
            continue
        good[f] = (x, y); last = f
    # 2) anchor points: controlled frames sit at the holder's feet
    anchor = {}
    for f, (s, pid, _) in state.items():
        if s in ("A", "B") and pid and f in good:
            p = pos.get(f, {}).get(pid) or pos.get(f - 1, {}).get(pid)
            if p:
                dx, dy = good[f][0] - p[0], good[f][1] - p[1]; d = math.hypot(dx, dy) or 1
                k = min(FOOT_OFFSET, d) / d
                anchor[f] = (p[0] + dx * k, p[1] + dy * k)
    # 3) free stretches: between two anchors less than 5 s apart, a straight line (a pass, a clearance, a shot)
    #    longer gaps keep the (smoothed) detections
    out = dict(good)
    out.update(anchor)
    ak = sorted(anchor)
    for a, b in zip(ak, ak[1:]):
        if 3 < b - a <= 5 * E.FPS and all(state.get(g, ("",))[0] != "contested" for g in keys if a < g < b):
            for g in [g for g in out if a < g < b]:
                u = (g - a) / (b - a); out[g] = (anchor[a][0] + (anchor[b][0] - anchor[a][0]) * u, anchor[a][1] + (anchor[b][1] - anchor[a][1]) * u)
    fk = sorted(out)
    xs = np.array([out[f][0] for f in fk]); ys = np.array([out[f][1] for f in fk])
    free = np.array([f not in anchor for f in fk])
    for arr in (xs, ys):   # light moving average on free (non-anchored, non-straight) samples only
        sm = arr.copy()
        for i in np.where(free)[0]:
            lo, hi = max(0, i - SMOOTH), min(len(arr), i + SMOOTH + 1); sm[i] = arr[lo:hi].mean()
        arr[:] = sm
    # 4) every player sample frame, linear in between
    res = {}
    for f in frames:
        if f < fk[0] or f > fk[-1]:
            continue
        x = float(np.interp(f, fk, xs)); y = float(np.interp(f, fk, ys)); res[f] = (round(x, 2), round(y, 2))
    return res


PHOTO_H = 220      # px height of the saved player photo


def crop_rect(b):
    """portrait crop around a player box, with margin"""
    x1, y1, x2, y2 = b; h = y2 - y1; m = 0.2 * h; cx = (x1 + x2) / 2; half = max((x2 - x1) / 2 + m, 0.4 * (h + 2 * m))
    return (cx - half, y1 - m, cx + half, y2 + m)


def player_photos(video, points, rows_csv, out_dir):
    """One cropped photo per tracking slot: the frame where that player's box is tallest (closest to the camera)
    and doesn't overlap anyone else, so the photo shows just that player. Slots are matched to detector boxes by
    pitch position (within 1 m). Returns {label: file name}."""
    import cv2
    base, _, L, W, dets = pitchmap.load_setup(video, points)
    by_f = {}
    for d in dets:
        by_f.setdefault(d["frame"], []).append(d)
    best = {}
    for r in rows_csv:
        if int(r["estimated"]):
            continue
        f = int(r["frame"]); x, y = float(r["x_m"]), float(r["y_m"])
        cands = by_f.get(f, [])
        if not cands:
            continue
        d = min(cands, key=lambda d: math.hypot(d["x"] - x, d["y"] - y))
        if math.hypot(d["x"] - x, d["y"] - y) > 1.0:
            continue
        b = d["box"]; h = b[3] - b[1]
        crop = crop_rect(b)
        others = sum(pitchmap.iou(crop, o["box"]) > 0 for o in cands if o is not d)   # anyone else inside the photo?
        score = h - 1000 * others                      # prefer nobody else in the picture, then the biggest view
        if score > best.get(r["track_id"], (-1e9,))[0]:
            best[r["track_id"]] = (score, f, b)
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    cap = cv2.VideoCapture(video); out = {}
    for pid, (_, f, b) in sorted(best.items(), key=lambda t: t[1][1]):
        x1, y1, x2, y2 = b; h = y2 - y1
        cap.set(cv2.CAP_PROP_POS_FRAMES, f); ok, im = cap.read()
        if not ok:
            continue
        X1, Y1, X2, Y2 = [int(v) for v in crop_rect(b)]
        X1, Y1 = max(0, X1), max(0, Y1); X2, Y2 = min(im.shape[1], X2), min(im.shape[0], Y2)
        crop = im[Y1:Y2, X1:X2]
        crop = cv2.resize(crop, (int(crop.shape[1] * PHOTO_H / crop.shape[0]), PHOTO_H), interpolation=cv2.INTER_CUBIC)
        name = f"{label(pid).replace(' ', '')}.jpg"
        cv2.imwrite(str(Path(out_dir) / name), crop, [cv2.IMWRITE_JPEG_QUALITY, 88])
        out[label(pid)] = dict(file=f"photos/{name}", frame=f, px_height=round(h))
    return out


def add_shots(ev, L, W, base):
    """Shots get where they crossed the goal line (goals.place_shot) and the traced goal frames go into the data, when
    goals.py has been run (base.goals.json)."""
    import goals as GL
    gfile = Path(f"{base}.goals.json")
    if not gfile.exists():
        return None
    gd = json.loads(gfile.read_text())
    px = getattr(E.ball_on_pitch, "px", {})
    for e in ev:
        if e["type"] != "shot":
            continue
        gx = (L / 2) if e["goal"] == "right" else (-L / 2)
        f0 = e["frame"]
        cams = {}
        for f in sorted(px):
            if f0 <= f <= f0 + 2.5 * E.FPS and not px[f][1]:
                for c, p in px[f][0]:
                    cams.setdefault(c, []).append(((f - f0) / E.FPS, p))
        if not cams:
            continue
        c, samples = max(cams.items(), key=lambda kv: len(kv[1]))
        place = GL.place_shot(gd["cameras"][c], e["kick_xy"], samples, gx)
        if place:
            e["placement"] = dict(across=place["across"], height=place["height"], on_target=place["on_target"],
                                  method=place["method"], top=place["top"], speed=place["speed"])
    return dict(size=gd["goal"], frames={s: dict(corners=[g["corners"]["near"]["base"], g["corners"]["far"]["base"],
                g["corners"]["far"]["top"], g["corners"]["near"]["top"]], check_px=g.get("crossbar_check_px"))
                for s, g in gd["goals"].items() if g["found"]})


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("video"); ap.add_argument("points"); ap.add_argument("dets"); ap.add_argument("-o", required=True)
    ap.add_argument("--no-photos", action="store_true", help="skip player photos (long videos: slots are not fixed people)")
    a = ap.parse_args(); base = Path(a.video).with_suffix("")
    ball, L, W = E.ball_on_pitch(a.video, a.points, a.dets)
    players = E.load_players(f"{base}.positions.csv")
    pose_file = Path(a.video).with_suffix(".pose.jsonl")   # seen-foot touches from pose.py, when it has been run
    feet = E.foot_touches(str(pose_file), players, E.ball_on_pitch.to_m) if pose_file.exists() else None
    ev, share = E.events(ball, players, L, W, feet)
    state = E.possession(ball, players, feet)
    rows = list(csv.DictReader(open(f"{base}.positions.csv")))
    frames = sorted({int(r["frame"]) for r in rows})
    pos = {}
    for r in rows:
        f = int(r["frame"])
        if f % STEP == 1 or f == frames[-1]:
            pos.setdefault(f, []).append([label(r["track_id"]), round(float(r["x_m"]), 2), round(float(r["y_m"]), 2), int(r["estimated"])])
    # per-player stats
    st, touch_list = {}, {}
    def s(pid): return st.setdefault(label(pid), dict(passes=0, completed=0, received=0, lost=0, won=0, touches=0, poss_s=0.0, km=0.0))
    for run in E.clean_runs(state, ball, feet):
        if run[2] in ("A", "B"):
            s(run[3])["touches"] += 1
            s(run[3])["poss_s"] += (run[1] - run[0] + STEP) / E.FPS
            touch_list.setdefault(label(run[3]), []).append([run[0], run[1]])   # for the player's highlight list
    for e in ev:
        if e["type"] == "pass":
            s(e["from_player"])["passes"] += 1; s(e["from_player"])["completed"] += 1; s(e["to_player"])["received"] += 1
        elif e["type"] == "intercepted":
            s(e["from_player"])["passes"] += 1; s(e["from_player"])["lost"] += 1; s(e["to_player"])["won"] += 1
    last = {}
    for r in rows:   # distance covered from the smoothed positions
        k = r["track_id"]; xy = (float(r["x_m"]), float(r["y_m"]))
        if k in last: s(k)["km"] += math.dist(xy, last[k]) / 1000
        last[k] = xy
    for v in st.values(): v["poss_s"] = round(v["poss_s"], 1); v["km"] = round(v["km"], 3)
    smooth = clean_ball(ball, state, players, sorted(pos))
    for e in ev:   # player labels in events
        for k in ("player", "from_player", "to_player"):
            if k in e: e[k] = label(e[k])
        if "frame" in e and e["type"] in ("pass", "intercepted"):
            near = lambda f: smooth[min(smooth, key=lambda g: abs(g - f))]
            e["from_xy"] = [round(v, 1) for v in near(e["frame"])]; e["to_xy"] = [round(v, 1) for v in near(e["arrive"])]
    for e in ev:   # where each shot was taken from
        if e["type"] == "shot":
            e["kick_xy"] = [round(v, 1) for v in smooth[min(smooth, key=lambda g: abs(g - e["frame"]))]]
    goals = add_shots(ev, L, W, base)
    photos = {} if a.no_photos else player_photos(a.video, a.points, rows, Path(a.o).parent / "photos")
    out = dict(fps=E.FPS, photos=photos, step=STEP, length=round(L, 1), width=round(W, 1), frames=frames[-1] + 1,
               note="Test clip, 29 s. Positions from the Hauk Cam player pipeline; events from events.py (test version, not checked against an answer key).",
               positions={str(f): v for f, v in pos.items()},
               ball={str(f): [x, y, 0] for f, (x, y) in smooth.items()},
               ballRaw={str(f): [round(x, 2), round(y, 2), int(e)] for f, (x, y, e) in ball.items()},   # what the camera saw; the 2D map draws this
               possession={str(f): v for f, v in E.team_possession(ball, E.clean_runs(state, ball, feet)).items()}, share=share, events=ev, stats=st, touches=touch_list, goals=goals)
    Path(a.o).write_text(json.dumps(out, separators=(",", ":")))
    print(f"{a.o}: {len(pos)} samples, {len(ev)} events, {Path(a.o).stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
