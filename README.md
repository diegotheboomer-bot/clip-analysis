# Clip Analysis

Upload a short football clip (e.g. a goal conceded, exported from Veo) and get an
AI coaching breakdown: what was done well, why the goal went in, what should have
happened — each point with a clickable timestamp.

Next.js 14 · Gemini API (video understanding) · Supabase Storage.

## Hauk Cam

Record both pitch cameras on the Pi and run `hauk process MATCH_FOLDER` on a processing machine. The command stitches the recordings, runs local ONNX inference, groups kits, renders the videos and produces heatmap data. The processing guide covers model mounts, manual calibration, resume and GPU setup. [Processing guide](docs/PROCESS.md) · [Recorder API](docs/API.md) · [Custom models](docs/PLUGINS.md) · [Identity review](pitchcam/web/review/) · [White v5 enclosure and print files](hardware/PRINT_SPEC_v5.md) · [Overnight test report](OVERNIGHT_REPORT.md)

## How it works

1. browser → Supabase Storage (signed upload, since Vercel caps request bodies at ~4.5 MB)
   → `/api/analyse` → Gemini watches the clip → timestamped breakdown. The clip is
   deleted from Supabase and Gemini straight after.
2. The browser grabs a still frame at each moment and sends it to `/api/annotate`;
   Gemini returns telestration shapes (player rings, arrows, lines, open zones) on its
   0-1000 coordinate grid, which are drawn over the paused video and the moment cards.

There is no login: anyone who can reach the app can use your Gemini credits, so
add protection before hosting it publicly.

## Setup

1. Supabase: run `supabase/clips-storage.sql` in the SQL Editor (creates the private `clips` bucket).
2. Env vars (see `.env.example`):
   - `GEMINI_API_KEY`
   - `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY` (Project Settings → API)
   - optional `GEMINI_ANALYSIS_MODEL` (default `gemini-4-argon` — paid-only; set `gemini-3.8-flash` for the free tier)
   - optional `GEMINI_DETECT_MODEL` (default `gemini-robotics-er-2-preview`, finds the ball + players on each frame)
   - optional `ROBOFLOW_API_KEY` plus `ROBOFLOW_PLAYERS=on` and/or `ROBOFLOW_CALIBRATION=on` — experimental Roboflow player detection and pitch-line calibration (measured distances). Both off by default: on amateur 3G/Veo footage in testing, the stock broadcast-trained models did worse than Gemini's detector and misplaced pitch lines.
3. `npm install && npm run dev`, or import the repo into Vercel (preset: Next.js).

## Second overnight updates

The recorder now supports pairing, match details and resumable uploads. Field setup includes a health watchdog, GPIO17 status light and a first-boot checklist. Local ball review is available in pitchcam/web/label/. The clip app has optional passcode and shared usage controls. [Report](OVERNIGHT_REPORT_2.md) · [Upload setup](docs/UPLOAD.md) · [App controls](docs/APP_LIMITS.md)

## Reports, evaluation and training

Run `hauk report MATCH` for offline statistics and `hauk eval MATCH` for saved evaluation runs. [Report methods](docs/REPORT.md), [evaluation keys](docs/EVAL.md), [training loop](docs/TRAINING.md), [experimental calibration](docs/AUTOCALIB.md), [performance](docs/PERFORMANCE.md), [field guide](docs/FIELD_GUIDE.md) and [third report](OVERNIGHT_REPORT_3.md) describe their inputs and validation limits. Print the [one-page checklist](docs/PRE_MATCH_CHECKLIST.pdf) before recording.
