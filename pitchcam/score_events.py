"""Score detected events (pano.events.json from events.py) against hand marks from the marking page (web/mark/).

    python3 pitchcam/score_events.py pano5.events.json event_marks.json

A detected event matches a mark of the same kind and team within MATCH_S seconds (each mark used once).
Kinds: pass (reached a teammate), lost (an opponent got it: our "intercepted"), shot. Duels are scored loosely:
a detected contested spell counts if a duel mark falls inside it (or within MATCH_S of it).
"""
import json
import sys

MATCH_S = 0.7     # s: a mark and a detection this close in time are the same event (marking and detection both ~0.3 s off)
FPS = 30.0
KIND = {"pass": "pass", "intercepted": "lost", "shot": "shot"}


def main():
    det = json.load(open(sys.argv[1]))["events"]
    marks = json.load(open(sys.argv[2]))
    marks = marks.get("marks", marks)
    for kind in ("pass", "lost", "shot"):
        want = [m for m in marks if m["kind"] == kind]
        got = [e for e in det if KIND.get(e["type"]) == kind]
        used, hit = set(), 0
        for e in got:
            t = e["frame"] / FPS
            best = min((abs(m["t"] - t), i) for i, m in enumerate(want) if i not in used and m["team"] == e["team"]) if want else None
            if best and best[0] <= MATCH_S:
                used.add(best[1]); hit += 1
        print(f"{kind:5s}  marked {len(want):3d}  detected {len(got):3d}  matched {hit:3d}  "
              f"missed {len(want) - hit:3d}  wrong {len(got) - hit:3d}")
        for i, m in enumerate(want):
            if i not in used:
                print(f"         missed {kind} at {m['t']:.1f} s, team {m['team']} {m.get('from', '')}")
    # challenges: shielding / tackle / loose-ball duel ("duel"). Marks made before the three kinds existed
    # ("duel" with old=True in the key) match any kind.
    spells = [(e["start"] / FPS, e["end"] / FPS, {"shielding": "shield", "tackle": "tackle", "loose": "duel"}.get(e.get("kind"), "duel"))
              for e in det if e["type"] == "contested"]
    for kind in ("shield", "tackle", "duel"):
        ms = [m for m in marks if m["kind"] == kind]
        hit = sum(1 for m in ms if any(a - MATCH_S <= m["t"] <= b + MATCH_S and (k == kind or m.get("old")) for a, b, k in spells))
        anyk = sum(1 for m in ms if any(a - MATCH_S <= m["t"] <= b + MATCH_S for a, b, k in spells))
        print(f"{kind:6s} marked {len(ms):3d}  found as this kind {hit:3d}  found as any challenge {anyk:3d}  detected {sum(k == kind for *_, k in spells)}")


if __name__ == "__main__":
    main()
