# Clip Analysis app

Next.js 14 (app router), React 18, TypeScript (strict, `noUnusedLocals/Parameters`), Tailwind 3, `@supabase/supabase-js`.
No database, no login, no Gemini SDK (plain `fetch` to the REST API). Built for Vercel (import the repo, preset: Next.js); limits below assume it.

### Flow (one run of `ClipAnalyzer.run()`)

1. **Pick clip** in the browser: MP4/MOV/WebM, ≤ 50 MB, ≤ 120 s (checked client-side via the `<video>` duration and
   again on the server). User gives their team's kit colour (required), opponent colour, format (11v11/9v9/7v7/5v5)
   and optional notes.
2. **Upload** (`stage = "uploading"`): `POST /api/upload-url` returns a one-off signed upload path + token; the browser
   uploads the file straight to the private Supabase Storage bucket `clips` with `uploadToSignedUrl`. This exists
   because Vercel caps request bodies at ~4.5 MB, so video can't go through our API routes.
3. **Analyse** (`stage = "watching"`): `POST /api/analyse` downloads the clip from Storage, uploads it to the Gemini
   Files API (resumable upload), polls until the file is `ACTIVE`, then calls `generateContent` with a JSON schema.
   Video is sampled at 5 fps for clips ≤ 60 s, 2 fps otherwise (football is too fast for the 1 fps default). The clip
   is deleted from Gemini **and** Supabase in a `finally` block, success or failure. 429s become "busy, try again".
4. **Timeline**: `buildMoments()` flattens the analysis into moments (key moment, goal causes = errors, done-well =
   good), sorted by time, timestamps clamped to the clip length. `drawOrder()` picks up to 8 to draw: key, major
   errors, minor errors, good.
5. **Draw** (`stage = "drawing"`): for each chosen moment the browser grabs a still (`captureFrames`, hidden `<video>`,
   up to 1920 px wide so the small ball survives), then with 3 parallel workers:
   - `POST /api/detect` → ball + every person (boxes, team, optional pitch metres);
   - `markFrame()` draws a white number above each detected person (Set-of-Mark);
   - `POST /api/annotate` with the numbered frame + detection + the claim → the model first **checks** the claim
     (`supported` / `not_visible` / `contradicted`), then draws shapes that refer to players **by number**. The server
     turns numbers into coordinates from the detector (`resolveShapes`), so the model never guesses positions.
6. **Review**: claims the frame check `contradicted` are removed from the review and listed separately with the
   reason. The user steps through moments (← / →), toggles labels/lines, full screen (`F`, Esc).

### Files

| Path | What |
|---|---|
| `src/app/page.tsx`, `layout.tsx`, `globals.css` | Single page; renders `<ClipAnalyzer />`. Theme colour `#0e1014`. |
| `src/components/ClipAnalyzer.tsx` | All client UI and the run flow above: form + kit picker, upload/progress steps, video player with overlay, timeline, moment cards, removed-claims list, full screen, keyboard shortcuts. Ignores results from a stale run (`runId`). |
| `src/components/Telestration.tsx` | SVG overlay in pixels (measures itself): player boxes + glowing rings, tapered arrows, lines, gap markers, hatched zones; tones error `#ff4d5e` / good `#22e39a` / info `#ffd23f`. Labels are placed by trying positions around the target and picking the one covering the fewest players/ball/other labels (`avoid` boxes), with a leader line back. `compact` = thumbnail mode. |
| `src/app/api/upload-url/route.ts` | Validates type/size, returns `{path, token}` for `clips/<timestamp>-<uuid>.<ext>`. |
| `src/app/api/analyse/route.ts` | Node runtime, `maxDuration 300`. Validates path (`^[\w-]+\.(mp4|mov|webm)$`) and inputs (length-capped strings), runs the analysis, always deletes the clip. |
| `src/app/api/detect/route.ts` | `maxDuration 60`. One frame (data URL) → `Detection`. |
| `src/app/api/annotate/route.ts` | `maxDuration 120`. Numbered frame + echoed detection (re-validated by `parseDetection`) + moment → `Annotation`. |
| `src/lib/gemini.ts` | Server only. `analyseClip` (system prompt + `ANALYSIS_SCHEMA`), `detectFrame` (`DETECT_SCHEMA`), `annotateFrame` (`ANNOTATION_SCHEMA`, numbered-frame rules), `resolveShapes`, `zoneAround` (lens between 2 players / shrunk convex hull of 3+), `measuredFacts`, Files API helpers. `MAX_CLIP_SECONDS = 120`. |
| `src/lib/detect.ts` | Server only. `detectAll`: Gemini detection, plus Roboflow players and pitch keypoints when enabled; Roboflow boxes take team from the best-IoU Gemini box (> 0.25); projects feet to pitch metres when calibrated. |
| `src/lib/roboflow.ts` | Server only. Hosted Roboflow models (`football-players-detection-3zvbc/10`, `football-field-detection-f07vi/14`, overridable by env). **Opt-in** (see env vars) because on amateur 3G/Veo footage they did worse than Gemini: missed central players, double-counted others, misplaced pitch lines. |
| `src/lib/pitch.ts` | 32 pitch landmarks (Roboflow/`roboflow/sports` order) with Laws-of-the-Game box sizes on an assumed 105 × 68 m pitch; least-squares homography; refuses a calibration with < 4 points, landmarks on one line, or mean error > 2.5 m; `onPitch` rejects projections > 8 m off the pitch. |
| `src/lib/frames.ts` | Client. `captureFrames` (JPEG 0.85) and `markFrame` (Set-of-Mark numbers, JPEG 0.9). |
| `src/lib/frameRequest.ts` | Server only. `parseFrame` (data URL, jpeg/png/webp, ≤ 4,000,000 base64 chars ≈ 3 MB to stay under Vercel's body cap), `parseDetection` (clamps boxes to 0-1000, max 40 people, pitch coords \|v\| < 200). |
| `src/lib/moments.ts` | `toSeconds` ("01:23.4", "1:23", "0:01:23"), `formatTime`, `buildMoments`, `drawOrder`. |
| `src/lib/types.ts` | Shared types: `ClipContext`, `ClipAnalysis` (outcome, verdict, summary, key_moment, goal_causes, done_well, prevention, coaching_points, unclear), `Shape`, `Annotation`, `Detection`, `Moment`. Boxes are Gemini-style `[ymin, xmin, ymax, xmax]` on a 0-1000 grid. |
| `src/lib/supabaseClient.ts` / `supabaseAdmin.ts` | Browser client (anon key, uploads only) / server service-role client (`server-only`), `CLIPS_BUCKET = "clips"`, `MAX_CLIP_BYTES = 50 MB`. |
| `supabase/clips-storage.sql` | Creates the private `clips` bucket: 50 MB limit (Supabase free-tier per-file cap), mp4/quicktime/webm only. Run once in the SQL editor. |

### Accuracy rules built into the prompts (keep them)

The owner's priority is that the app never states wrong things. Don't weaken these without being asked:
- Only state what is visible; a wrong claim is worse than a missing one. Check a blamed player was close enough to
  matter at that moment (2D elevated view: depth is misleading; judge it from pitch markings).
- No invented shirt numbers or names (kit colour + position instead); never state distances in metres from vision.
- Every point has a `MM:SS.s` timestamp and an honest `confidence`; `low`-confidence causes/good points are moved
  to `unclear` by `analyseClip`, not shown as findings.
- Frame check before drawing; `contradicted` claims are hidden from the review. Shapes only if `supported`.
- Distances shown on drawings come only from calibration (`gap` labels are computed, any "Xm" in model labels is
  stripped). Without calibration the brief tells the model there are no measured distances.
- 2–4 shapes per frame, labels ≤ 3 words. The earlier 2D tactics board was removed on purpose ("accuracy first").

### Environment variables (`.env.example`; real values in `.env.local`, never committed)

| Var | Needed | Notes |
|---|---|---|
| `GEMINI_API_KEY` | yes | Server only, sent as `x-goog-api-key`. |
| `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY` | yes | Browser upload client. |
| `SUPABASE_SERVICE_ROLE_KEY` | yes | Server only (signed URLs, download, delete). |
| `GEMINI_ANALYSIS_MODEL` | no | Clip analysis + frame annotation model. Default is a paid-only model (see `gemini.ts`); the README names a free-tier alternative. |
| `GEMINI_DETECT_MODEL` | no | Spatial detection model for `/api/detect` (default in `gemini.ts`). |
| `ROBOFLOW_API_KEY` + `ROBOFLOW_PLAYERS=on` / `ROBOFLOW_CALIBRATION=on` | no | Experimental, off by default. Calibration feeds "measured" distances to the model, so a wrong calibration is worse than none. |
| `ROBOFLOW_PLAYERS_MODEL`, `ROBOFLOW_PITCH_MODEL` | no | Override the Roboflow model IDs. |

Model IDs change over time: check the current Gemini model list before changing defaults, and don't guess IDs.

### Commands and checks

```bash
npm install
npm run dev            # http://localhost:3000 (needs .env.local)
npx tsc --noEmit       # type check (passes as of this file)
npm run build          # production build
```

There are no automated tests and no linter config. Before committing app changes: run the type check, and test a
real clip end to end (upload → analysis → drawings) if the change touches the flow, prompts or schemas.

### Known limits / things to watch

- **No auth**: anyone who can reach a deployed URL spends the owner's Gemini credits. Add protection before sharing
  publicly (the old app password was removed in an earlier commit).
- Vercel limits: ~4.5 MB request bodies (hence signed uploads and the frame size cap), and function `maxDuration`
  values above depend on the Vercel plan.
- Supabase free tier: 50 MB per file. Clips are deleted after analysis; nothing else is stored.
- Prompts assume Veo-style footage (wide, elevated, auto-panning). Kit colours are user input, not hard-coded.
- Pitch calibration assumes 105 × 68 m; amateur pitches differ, so measured distances are approximate even when on.

