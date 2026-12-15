#!/usr/bin/env bash
# Publish the match dashboard to GitHub Pages (branch gh-pages, served at https://<owner>.github.io/<repo>/).
# Usage: pitchcam/web/publish_pages.sh DIR_WITH_VIDEOS
#   DIR_WITH_VIDEOS holds follow_clean.mp4, footage_clean.mp4 (boxes are drawn live by the page) (not in git on main: too big).
# The match page, match.json and photos come from pitchcam/web/match/.
# Everything on the site is public. The presentation (pitch.html) is kept out on purpose (owner, 7 Dec).
set -euo pipefail
VIDS=${1:?folder with the four videos}
ROOT=$(git rev-parse --show-toplevel); SRC=$ROOT/pitchcam/web/match
WT=$(mktemp -d)
if git ls-remote --exit-code --heads origin gh-pages >/dev/null; then
  git fetch -q origin gh-pages && git worktree add -q "$WT" origin/gh-pages && git -C "$WT" checkout -q -B gh-pages
else
  git worktree add -q --detach "$WT" && git -C "$WT" checkout -q --orphan gh-pages && git -C "$WT" rm -rqf .
fi
rm -rf "$WT"/photos "$WT"/pres "$WT"/pitch.html
cp "$SRC"/index.html "$SRC"/match.json "$SRC"/hauk-wordmark.svg "$SRC"/boxes.json "$SRC"/marks.json "$SRC"/follow.path.json "$WT"/ && cp -r "$SRC"/photos "$WT"/
for v in follow_clean footage_clean; do cp "$VIDS/$v.mp4" "$WT"/; done
# Recording app preview: the real phone page with the simulated recorder API injected.
# If the phone page changed and the preview line is gone, keep the preview already on the site.
REC=$(mktemp)
sed -e '0,/^<script>/s//<script src="mock.js"><\/script>\n<script>/' \
    -e "s|next.src = '/api/preview/' + i + '.jpg?t=' + Date.now();|next.src = mockFrame(i);|" \
    "$ROOT"/pitchcam/static/index.html > "$REC"
if grep -q 'mockFrame(i)' "$REC"; then mkdir -p "$WT"/record && cp "$ROOT"/pitchcam/web/record/mock.js "$WT"/record/ && cp "$REC" "$WT"/record/index.html
else echo "warning: record preview not rebuilt (phone page preview line changed); the published one is kept"; fi
rm -f "$REC"
# App workflow demo (simulated: team, invites, match, camera connect, record, parent live view)
rm -rf "$WT"/app && cp -r "$ROOT"/pitchcam/web/app "$WT"/app
# Hauk Vision upload page; the model file is not in git: pass its path in HAUK_MODEL (player_v2.onnx)
mkdir -p "$WT"/vision && cp "$ROOT"/pitchcam/web/vision/index.html "$ROOT"/pitchcam/web/vision/points.html "$WT"/vision/
# demo still for the tap page (not in git): HAUK_FRAME=<jpg>
if [ -n "${HAUK_FRAME:-}" ]; then cp "$HAUK_FRAME" "$WT"/vision/demo-frame.jpg; fi
if [ -n "${HAUK_MODEL:-}" ]; then cp "$HAUK_MODEL" "$WT"/vision/hauk-vision-f2-p.onnx; fi
[ -f "$WT"/vision/hauk-vision-f2-p.onnx ] || echo "warning: vision/hauk-vision-f2-p.onnx missing (set HAUK_MODEL)"
touch "$WT"/.nojekyll
git -C "$WT" add -A
git -C "$WT" commit -qm "Publish match dashboard" || echo "nothing changed"
git -C "$WT" push -q origin gh-pages
git worktree remove --force "$WT"
echo "Published. Live in about a minute."
