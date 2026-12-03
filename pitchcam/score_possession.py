"""Score events.py against the owner's possession marks (who received / passed the ball, and when).

    python3 pitchcam/score_possession.py pano5.mp4 pitchcam/testdata/pano5_points.json dets.json \
        pitchcam/testdata/pano5_possession_marks.json [--sweep]

Marks are a few frames off (owner), so matching allows TOL frames. Scores, inside the marked stretch only:
- passes: a marked Passed -> next marked player is found when events.py has a pass/interception with the same
  passer and receiver within TOL of the kick. "Extra" = automatic passes/interceptions that match no marked one.
- holders: a marked touch (Received ... own Passed, or a lone Passed) is found when events.py has a control run by
  that player overlapping it (+-TOL).
- team: share of possession samples where the team agrees with the marks (only samples where a player has it).
--sweep tries a small grid of the events.py thresholds. With one 29 s clip this is a check, not training: keep a
change only if it helps clearly and makes physical sense.
"""
import itertools
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent)); sys.path.insert(0, str(Path(__file__).parent / "web" / "match"))
import events as E
from build_data import label

TOL = 15   # frames (0.5 s)


def marked(marks):
    M = sorted(marks, key=lambda m: m["frame"])
    passes, holds = [], []
    for i, m in enumerate(M):
        if m["kind"] == "passed":
            n = next((x for x in M[i + 1:] if x["player"] != m["player"]), None)
            if n: passes.append((m["frame"], m["player"], n["player"]))
            if not any(x["player"] == m["player"] and x["kind"] == "received" and 0 <= m["frame"] - x["frame"] < 120 for x in M[:i]):
                holds.append((m["frame"], m["frame"], m["player"]))
        else:
            end = next((x["frame"] for x in M[i + 1:] if x["player"] == m["player"] and x["kind"] == "passed"), m["frame"])
            holds.append((m["frame"], end, m["player"]))
    return M, passes, holds


def score(ev, runs, team_state, M, passes, holds):
    f0, f1 = M[0]["frame"] - TOL, M[-1]["frame"] + TOL
    auto = [e for e in ev if e["type"] in ("pass", "intercepted") and f0 <= e["frame"] <= f1]
    used, found = set(), 0
    for f, a, b in passes:
        hit = next((i for i, e in enumerate(auto) if i not in used and label(e["from_player"]) == a and label(e["to_player"]) == b and abs(e["frame"] - f) <= TOL), None)
        if hit is not None: used.add(hit); found += 1
    got = sum(any(label(r[3]) == p and r[0] <= e + TOL and r[1] >= s - TOL for r in runs if r[2] in ("A", "B")) for s, e, p in holds)
    agree = tot = 0
    for f, v in team_state.items():
        if not (M[0]["frame"] <= f <= M[-1]["frame"]): continue
        last = [m for m in M if m["frame"] <= f][-1]
        if last["kind"] == "passed" and f - last["frame"] > TOL: continue   # ball travelling: no holder in the marks
        tot += 1; agree += v == last["player"][0]
    return dict(passes=found, of=len(passes), extra=len(auto) - len(used), holds=got, of_h=len(holds), team=round(100 * agree / max(1, tot), 1))


def run(ball, players, L, W, feet, M, passes, holds):
    ev, _ = E.events(ball, players, L, W, feet)
    runs = E.clean_runs(E.possession(ball, players, feet), ball, feet)
    return score(ev, runs, E.team_possession(ball, runs), M, passes, holds), ev


def main():
    video, points, dets, marks_file = sys.argv[1:5]
    base = Path(video).with_suffix("")
    ball, L, W = E.ball_on_pitch(video, points, dets)
    players = E.load_players(f"{base}.positions.csv")
    pose = Path(f"{base}.pose.jsonl")
    feet = E.foot_touches(str(pose), players, E.ball_on_pitch.to_m) if pose.exists() else None
    M, passes, holds = marked(json.load(open(marks_file))["marks"])
    s, ev = run(ball, players, L, W, feet, M, passes, holds)
    print("current:", s)
    for e in ev:
        if e["type"] in ("pass", "intercepted"): print(f"  {e['frame']:4d} {e['type']:11s} {label(e['from_player'])} -> {label(e['to_player'])}")
    print("marked: ", [(f, a, b) for f, a, b in passes])
    if "--sweep" not in sys.argv: return
    grid = dict(POSS_R=[1.5, 1.8, 2.3, 2.8], HOLD_MARGIN=[0.3, 0.6, 1.0], MIN_CONTROL=[1, 2, 3], NO_TOUCH_S=[0.4, 0.7, 1.0], NO_TOUCH_DEV=[0.6, 1.0, 1.5, 2.0], CONTEST_GAP=[0.3, 0.5], CONTROL=[False, True])
    keep = {k: getattr(E, k) for k in grid}; res = []
    for vals in itertools.product(*grid.values()):
        for k, v in zip(grid, vals): setattr(E, k, v)
        try: s, _ = run(ball, players, L, W, feet, M, passes, holds)
        except Exception as x: print("fail", vals, x); continue
        res.append((s["passes"] - s["extra"], s["holds"], s["team"], dict(zip(grid, vals)), s))
    for k, v in keep.items(): setattr(E, k, v)
    res.sort(key=lambda r: r[:3], reverse=True)
    for r in res[:12]: print(r[3], r[4])


if __name__ == "__main__":
    main()
