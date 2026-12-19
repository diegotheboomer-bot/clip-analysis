"""Data for the phone match page (pitchcam/web/watch/index.html): one small summary file plus one overlay file per
2-minute video piece (boxes, ball, follow-cam crop from build_chunks.py, and pitch positions from match.json).

    python3 pitchcam/web/watch/build_site.py match.json chunks_h1 chunks_h2 -o site --names White Red --title "Ibercup · 11 Dec 2026"

match.json = both halves merged (frames of the 2nd half offset by the 1st half's length, `halves` set).
Writes site/summary.json, site/c/h1_000.json ... and copies index.html. Video files are uploaded separately and
listed in site/media.json ({"h1": {"follow": [url, ...], "wide": [...]}, "h2": ...}).
"""
import argparse
import json
import shutil
from collections import Counter
from pathlib import Path

import numpy as np

OUTFIELD = lambda s, t: s.startswith(t) and s[1:].isdigit()
GRID = (21, 14)      # heatmap cells along x / y (about 5 m)


def half_of(f, halves):
    for i, (a, b) in enumerate(halves):
        if a <= f < b:
            return i, f - a
    return None, None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("match"); ap.add_argument("chunks", nargs="+"); ap.add_argument("-o", required=True)
    ap.add_argument("--names", nargs=2, default=["Team A", "Team B"]); ap.add_argument("--title", default="")
    a = ap.parse_args()
    d = json.loads(Path(a.match).read_text())
    out = Path(a.o); (out / "c").mkdir(parents=True, exist_ok=True)
    halves, fps, L, W = d["halves"], d["fps"], d["length"], d["width"]
    infos = [json.loads((Path(c) / "info.json").read_text()) for c in a.chunks]
    slots = infos[0]["slots"]
    pos = {int(k): v for k, v in d["positions"].items()}
    ball = {int(k): v for k, v in d["ball"].items()}
    poss = {int(k): v for k, v in d["possession"].items()}

    # which end each team defends per half (from the average x of its outfield players)
    own = []
    for h, (s, e) in enumerate(halves):
        xa = [p[1] for f, ps in pos.items() if s <= f < e for p in ps if OUTFIELD(p[0], "A")]
        own.append({"A": -L / 2 if np.mean(xa) < 0 else L / 2})
        own[h]["B"] = -own[h]["A"]

    # overlay files: video-piece data + pitch positions for the live map
    for h, (cdir, info) in enumerate(zip(a.chunks, infos)):
        off = halves[h][0]
        for k in range(info["chunks"]):
            c = json.loads((Path(cdir) / f"chunk_{k:03d}.json").read_text())
            f0, f1 = c["f0"], c["f0"] + c["n"]
            pf = [f for f in sorted(pos) if f0 <= f - off < f1]
            c["pf"] = [f - off - f0 for f in pf]
            c["p"] = [sum(([slots.index(p[0]), round(p[1] * 10), round(p[2] * 10), int(p[3])] for p in pos[f]), []) for f in pf]
            c["bm"] = sum(([f - off - f0, round(v[0] * 10), round(v[1] * 10), int(v[2])] for f, v in sorted(ball.items()) if f0 <= f - off < f1), [])
            (out / "c" / f"h{h + 1}_{k:03d}.json").write_text(json.dumps(c, separators=(",", ":")))

    # possession strip: one character per second (A, B, '-' loose ball, '.' no ball seen)
    strips = []
    for h, (s, e) in enumerate(halves):
        n = int(np.ceil((e - s) / fps)); st = []
        for sec in range(n):
            vs = Counter(poss.get(f) for f in range(s + int(sec * fps), min(e, s + int((sec + 1) * fps))))
            ab = vs["A"] + vs["B"]
            st.append("A" if ab and vs["A"] >= vs["B"] else "B" if ab else "-" if vs["loose"] + vs["contested"] else ".")
        strips.append("".join(st))

    events = []
    for ev in d["events"]:
        f = ev.get("frame", ev.get("start"))
        h, fh = half_of(f, halves)
        if h is None:
            continue
        e = {"h": h, "f": fh, "t": ev["type"], "team": ev.get("team")}
        for k in ("from_player", "to_player", "player", "metres", "dist", "speed", "on_target", "kind"):
            if k in ev:
                e[k] = ev[k]
        if "end" in ev:
            e["n"] = ev["end"] - ev["start"]
        events.append(e)

    def team_counts(h=None):
        evs = [e for e in events if h is None or e["h"] == h]
        c = {}
        for t in "AB":
            o = "B" if t == "A" else "A"
            c[t] = {"passes": sum(e["t"] == "pass" and e["team"] == t for e in evs),
                    "won": sum(e["t"] == "intercepted" and e["team"] == o for e in evs),
                    "shots": sum(e["t"] == "shot" and e["team"] == t for e in evs),
                    "on_target": sum(e["t"] == "shot" and e["team"] == t and e.get("on_target") for e in evs)}
        return c

    per_half = []
    for h, (s, e) in enumerate(halves):
        ps = Counter(v for f, v in poss.items() if s <= f < e)
        # ball by thirds, as seen from Team A (its own third / middle / attacking third)
        xs = np.array([v[0] for f, v in ball.items() if s <= f < e and not v[2]])
        towards = -np.sign(own[h]["A"])          # +1 when A attacks towards +x
        rel = xs * towards
        thirds = [float(np.mean(rel < -L / 6)), float(np.mean(np.abs(rel) <= L / 6)), float(np.mean(rel > L / 6))]
        shape, heat = {}, {}
        for t in "AB":
            deep, mid, wid = [], [], []
            g = np.zeros(GRID[::-1])
            for f, pl in pos.items():
                if not s <= f < e:
                    continue
                q = [(p[1], p[2]) for p in pl if OUTFIELD(p[0], t) and not p[3]]
                if len(q) < 6:
                    continue
                dist = [abs(x - own[h][t]) for x, _ in q]
                deep.append(min(dist)); mid.append(float(np.mean(dist)))
                ys = sorted(y for _, y in q); wid.append(ys[-2] - ys[1])   # ignore the widest player on each side
                for x, y in q:
                    xa, ya = x * towards, y * towards  # heatmaps drawn with Team A attacking right (2nd half turned round)
                    i = int(np.clip((xa + L / 2) / L * GRID[0], 0, GRID[0] - 1)); j = int(np.clip((ya + W / 2) / W * GRID[1], 0, GRID[1] - 1))
                    g[j, i] += 1
            shape[t] = {"deepest": round(float(np.median(deep)), 1), "centre": round(float(np.median(mid)), 1), "width": round(float(np.median(wid)), 1)}
            heat[t] = [round(float(v), 3) for v in (g / g.max()).ravel()]
        per_half.append({"possession": {t: ps[t] for t in "AB"}, "thirds": [round(v, 3) for v in thirds],
                         "shape": shape, "heat": heat, "counts": team_counts(h), "a_attacks": int(towards)})

    km = {t: round(sum(v["km"] for k, v in d["stats"].items() if OUTFIELD(k, t)), 1) for t in "AB"}
    summary = {"title": a.title, "names": {"A": a.names[0], "B": a.names[1]}, "colours": infos[0]["colours"],
               "fps": fps, "length": L, "width": W, "slots": slots, "grid": GRID,
               "halves": [{"frames": e - s, "chunks": info["chunks"], "chunk_frames": info["chunk_frames"],
                           "pano": info["pano"], "follow": info["follow"], "wide": info["wide"]} for (s, e), info in zip(halves, infos)],
               "possession": {t: d["share"][t] for t in "AB"}, "counts": team_counts(), "km": km,
               "per_half": per_half, "strips": strips, "events": events,
               "stats": d["stats"], "note": d["note"]}
    (out / "summary.json").write_text(json.dumps(summary, separators=(",", ":")))
    page = Path(__file__).with_name("index.html")
    if page.exists():
        shutil.copy(page, out / "index.html")
    print(f"{out}: summary {len(json.dumps(summary)) // 1024} KB, {sum(i['chunks'] for i in infos)} overlay files")


if __name__ == "__main__":
    main()
