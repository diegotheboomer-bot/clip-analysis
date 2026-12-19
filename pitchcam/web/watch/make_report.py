"""Make the match report (web/match/index.html: Analysis chapters, players, events) for a full match next to the
video page. The report was built around a 30 s clip with its own video; on a full match the video lives on the
watch page, so every "play this" in the report opens the watch page at that moment (watch page link: #f<frame>,
frames counted over both halves like match.json).

Usage: python3 pitchcam/web/watch/make_report.py site/summary.json -o site/report --names White Red --title "..."
then copy match.json (both halves, from build_data.py) into site/report/.
"""
import argparse
import colorsys
import json
import re
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / "match" / "index.html"


def page_colours(colours):
    """The kit colours exactly as the watch page draws them (same lift: lighter kit near white, hue kept)."""
    def hsl(hexc):
        r, g, b = (int(hexc[i:i + 2], 16) / 255 for i in (1, 3, 5))
        h, l, s = colorsys.rgb_to_hls(r, g, b)
        return h, s, l
    k = .88 / max(.05, *(hsl(colours[t])[2] for t in ("A", "B") if t in colours))
    out = {}
    for t in ("A", "B"):
        h, s, l = hsl(colours[t])
        # the page rounds to whole degrees and percents before drawing
        h, s, l = round(h * 360) / 360, round(min(1, s * 1.3) * 100) / 100, round(min(.92, max(.45, l * k)) * 100) / 100
        r, g, b = colorsys.hls_to_rgb(h, l, s)
        out[t] = "#" + "".join(f"{round(v * 255):02x}" for v in (r, g, b))
    return out


PATCH = """
<script>
/* full match: the video is on the watch page, so clips open it there */
{
  const watch = f => { location.href = "../#f" + Math.max(0, Math.round(f)); };
  playClip = (list, i) => watch(list[i].a - 2 * D.fps);
  dlgClip = (list, i) => watch(list[i].a - 2 * D.fps);
  document.addEventListener("click", e => {
    const b = e.target.closest("#heroWatch, #evPlay, #evFilm");
    if (!b) return;
    e.preventDefault(); e.stopImmediatePropagation();
    if (b.id === "heroWatch") { location.href = "../"; return; }
    const ev = (typeof evSel === "number" && D.events[evSel]) || D.events[0];
    if (ev) watch(evFrame(ev) - 2 * D.fps);
  }, true);
}
</script>
<style>
/* no clip video here: Overview keeps stats and moments, Events keeps the map */
#watchSec, #replay, .panel.transport, #evFilm, #evDl, #evMap { display: none !important; }
.mcard .mth { aspect-ratio: auto !important; height: 46px; }
.mcard .mth img { display: none; }
</style>
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("summary", help="summary.json from build_site.py (kit colours)")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--names", nargs=2, default=["Team A", "Team B"])
    ap.add_argument("--title", default="")
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    s = SRC.read_text()
    nA, nB = a.names
    s = s.replace('const TN = { A: "Northvale", B: "Brookfield" }, TF = { A: "Northvale FC", B: "Brookfield Athletic" };',
                  f'const TN = {{ A: {json.dumps(nA)}, B: {json.dumps(nB)} }}, TF = {{ A: {json.dumps(nA)}, B: {json.dumps(nB)} }};')
    s = s.replace('<em>2 – 1 <small>Demo score</small></em>', '<em>v</em>')   # no score is known
    s = s.replace('>Northvale</button>', f'>{nA}</button>').replace('>Brookfield</button>', f'>{nB}</button>')
    s = s.replace('Sunday League · Matchday 7', a.title)
    s = re.sub(r'Brookfield Athletic', nB, s).replace('Northvale FC', nA)
    for left in ("Northvale", "Brookfield", "Demo score", "Matchday"):
        assert left not in s, f"demo text left in the report: {left}"
    col = page_colours(json.loads(Path(a.summary).read_text())["colours"])
    kit = f'let KIT = {{ A: {{ fill: "{col["A"]}", edge: "#050506", ink: "#111" }}, B: {{ fill: "{col["B"]}", edge: "#050506", ink: "#111" }} }};'
    s, n = re.subn(r'let KIT = \{ A: \{ fill: "#f28c28".*?\};', kit, s, count=1)
    assert n == 1, "KIT line not found"
    # the colours are already lifted the watch page's way: don't lift them a second time
    s = s.replace("<b>Best in this clip</b>", "<b>Best in this match</b>")
    s = s.replace("if (Y >= .32) return hex; const k", "return hex; const k")
    s = s.replace('$("evPlay").textContent = at < 0 ? "Play first event" : "Replay";', '$("evPlay").textContent = at < 0 ? "Watch first event" : "Watch this event";')
    s = s.replace("</body>", PATCH + "</body>") if "</body>" in s else s + PATCH
    (out / "index.html").write_text(s)
    shutil.copy(SRC.parent / "hauk-wordmark.svg", out / "hauk-wordmark.svg")
    print(f"report -> {out}/index.html (A {col['A']}, B {col['B']}); add match.json next to it")


if __name__ == "__main__":
    main()
