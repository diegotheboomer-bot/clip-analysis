# Hauk Match Replay

This branch publishes the match dashboard at https://diegotheboomer-bot.github.io/clip-analysis/.

## Dashboard controls

- Use **Explore this match** to select a time range in seconds, team, keeper/outfield group or player. Reset returns to the whole recording. Copy view link preserves these selections in the URL.
- The time range applies to charts, summaries and player profiles. Team and player selections narrow player statistics, pass connections, sequence cards and event lists. Team possession and ball-zone charts retain both-team context, as explained beside the controls.
- **Sequences** groups consecutive possession into passages of play. Watch a sequence or save it. A recovery/turnover label comes from an existing interception event. Unknown possession breaks a sequence. These are navigation aids, not independently verified coaching findings.
- Team A uses circles and Team B triangles on the replay, pass networks and shape diagram. Attacking direction comes from keeper positions per half. Ball zones use defensive/middle/attacking thirds when one team is selected and its direction is available.
- **Player comparison** has two selectable players and tracked time. Keeper/outfield is taken from existing IDs; field positions are not guessed.
- **Team shape** shows mean width, depth and the height of the deepest four outfield players from the defended goal. Select a team and with/without-ball phase. At least eight tracked outfield players are required per sample. The diagram is a labelled single sample, not the average formation. Missing keeper direction leaves line height unavailable.
- **Coach’s review** saves clips and notes on this device. Reorder clips, play a playlist, export/import review JSON, or export a self-contained printable HTML report. JSON import checks match identity and clip bounds. It merges by clip ID and preserves existing clips on failure. Videos are not embedded in either export.
- Phone layout uses a real mobile viewport and a collapsible menu. Touch chart details appear in a dismissible panel. Existing replay, player naming/photos, marking and correction controls are preserved.

## Calculations and limits

Filtered distance is recomputed from consecutive tracking samples within the selected range. Gaps over one second and half boundaries do not add distance. Player comparison and team-movement totals use that same interval rule. Touch time is clipped to the selected range. Touch counts count intervals starting in the range; pass counts count events starting there, even if the reception falls just outside the range. Tracked time is sample count weighted by the source sampling step, not independently verified playing time. Possession percentages retain the existing controlled-time denominator.

Source match.json, marks.json, boxes, tracking, ball smoothing and manual mark interpretation are unchanged. The owner excluded source/review-status badges from this update. No model or tracking accuracy improvements are claimed. Calibration, identity continuity, ball possession and event detection still require comparison with real match answer keys. The included 29-second clip cannot establish full-match fitness or tactical performance. No per-90 extrapolation is added.

## Development and verification

Use Node 20 or newer. Install dependencies with `npm ci`, then run `npm test`.

Browser checks require Chromium and ffmpeg on PATH, plus `npm ci`. Run `npm run test:browser`. Set `CHROMIUM_PATH` if Chromium is not `/usr/bin/chromium`. `PLAYWRIGHT_MODULE` optionally points to an existing playwright-core install. The test starts its own local server and generates a temporary black H.264 video with proper HTTP range responses. It uses the existing match-data fixture and tests UI behavior; it does not validate football accuracy. It creates temporary screenshots and prints their directory.

The pure transform tests cover known motion and shape, half changes, gaps, possession gaps, empty selections, review validation and HTML escaping. Browser checks cover 320/390/768/1440 px, range/team/player filters, pass connections, review persistence, imports, downloads and playback stop boundaries. The older labeler unit tests remain included.

The dashboard is index.html with dashboard.css, dashboard.js and dashboard-core.mjs. Legacy replay/marking logic remains in index.html. New pure calculations are in dashboard-core.mjs. The improvement layer hooks the existing recalculation functions so marking edits repaint the active filter. Keep changes on a feature branch, avoid main and hardware/, and publish gh-pages only after checks pass.

---

## Older label-tool notes

# PitchCam ball labelling

A static browser app for reviewing the active match ball in prepared video frames.
The included batch has 72 frames from Assist.mp4, Attempt.mp4 and GOAL.mp4, each
with a neighbouring frame before and after. The original video dimensions are
preserved, including the 640 × 360 GOAL.mp4 export.

## Send to friends

Share the GitHub Pages address. Each person can optionally enter their name under
Results. They pinch with two fingers to zoom, move both fingers to pan, then drag one
finger from one corner of the ball to the opposite corner to draw its box.
Dragging again replaces the box. They choose visibility and save. Use Remove box to clear a selection. A tap alone leaves the frame unmarked.

Before and After display context only. All coordinates belong to This frame.
A partial ball's box encloses the visible pixels, including blur. Hidden balls
have no estimated location. The labeller follows the active match ball.

Progress and drafts are stored in localStorage in the current browser. Opening
the same link in another browser starts a separate review. Clearing site data
removes local work. Results → Share results uses the phone's share sheet when
file sharing is supported. Download results is available in every browser.
Reviewers send that JSON file back to the organiser.

The app has no shared database or automatic collection. Names and results stay
on the reviewer's device until they share the file. The included frame images
are public when hosted on the public repository and GitHub Pages.

## Collect labels

Open Results → Collect reviews & export training labels. Import the files sent
by reviewers. Importing the same file twice is safe. A newer export from the
same reviewer replaces their older submission. Conflicting answers require a
choice with a frame preview. Reviewers' answers are preserved in local storage.

Download COCO labels after resolving conflicts. The file uses native image
pixels and COCO boxes in [x, y, width, height] order. File names refer to the
media directory in this repository.

- Visible and partially covered balls export boxes with occlusion and edge
  clipping attributes. Boxes cover the visible extent.
- Confirmed outside-frame answers export negative images with no ball box.
- Hidden, uncertain, skipped and unresolved frames are excluded from training.
  The export retains resolved review decisions for later inspection.
- All current clips share match-unconfirmed-01 as their match group because
  their match identities have not been established. Keep the whole group in one
  split. Establish match identities before using future clips for evaluation.

Annotations are human reviews, including unchecked reviews. Before training,
the organiser should inspect samples and all disputed frames. Keep whole
matches apart when splitting training and evaluation.

## Run locally

From the repository root, start a static server.

```sh
python -m http.server 3000 --directory label
```

Open http://localhost:3000. The annotation tool does not call Gemini or require
the Next.js app, Supabase or API credentials.

## Prepare another batch

The batch builder needs Python and OpenCV. Install opencv-python-headless in a
virtual environment and supply an output directory that does not already exist.
Each source takes a label, video path and a start time in seconds. By default it
samples 24 frames at 4 Hz per source, with context four video frames either side.

```sh
python label/prepare_batch.py /tmp/new-batch \
  --source match-a clip-a.mp4 10 \
  --source match-b clip-b.mp4 20 \
  --group new-match
```

Inspect the generated images, then replace label/batch.json and label/media/
with the generated batch. A batch ID includes image hashes so replacement frames
start a separate local review. The --group value must identify a match or an
unverified group that will stay together in training/evaluation splits. Build
separate batches for separate known matches.

## Publish updates

GitHub Pages serves the gh-pages branch. From a checkout containing reviewed
changes, publish the label directory.

```sh
python label/publish.py
```

For a first deployment, choose gh-pages and / (root) under repository Settings →
Pages → Deploy from a branch. Enabling Pages requires repository settings access.

## Verify changes

```sh
node --test label/core.test.mjs label/gestures.test.mjs
```

The browser workflow was also checked with Chromium at desktop and mobile
viewports, covering taps, pinch zoom, two-finger pan, drag boxes, gesture
cancellation, one-pixel box changes, context frame protection,
draft restoration, JSON downloads, reviewer conflicts and COCO coordinates.


## Marking a period without a ball

Use **Outside & next** or **Can't tell & next** for a single frame. For a run, choose **Mark several frames**, tap the last thumbnail (or **Select all shown**), choose the absence reason, and save the group. A run contains at most 20 consecutive frames from one clip. Existing saved answers are preserved. If you lose sight of the ball, use Can't tell unless you know it left the image.

The legacy page stores these answers in the same local review JSON. New clip imports, personal reviewer codes and shared saves are available at https://pitchcam-team-review.skillfulkumquat.chatgpt.site/ through organiser access.
