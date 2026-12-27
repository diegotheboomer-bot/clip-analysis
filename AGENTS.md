# AGENTS.md

Two projects that share no code:

1. **Hauk Cam** (`pitchcam/`, `hardware/`): a low-cost alternative to Veo for amateur football. Two cameras film the whole pitch; software joins the videos, finds players and ball, and makes a follow cam, 2D map and stats. Most work is here. `pitchcam` is the old name.
2. **Clip Analysis** (`src/`, `supabase/`): Next.js app that reviews a short uploaded clip with Gemini. Read `docs/CLIP_ANALYSIS.md` before touching it, above all its accuracy rules.

More detail when you need it: `docs/SCORING.md` (answer keys, how to measure, best results so far), `docs/HISTORY.md` (old session notes, artifact links, how things were built; search it, parts are out of date).

## Working with the owner

- Short, plain answers. Say so when something is unverified. Do not over-engineer.
- Top priority: player and ball tracking quality. UI and 2D views come second.
- Measure before and after every tracking change, and look at the actual frames.
- Recommend what is best for the final commercial product and give the full cost up front, with every part needed to make it work. If a cheaper prototype choice differs from the final product, say what switching costs later.
- Prototype budget is tight: the owner named about EUR 500, later about EUR 700. Say so when a plan needs more.

## Tracking rules

- Players never vanish or teleport (11 v 11 plus referee, fixed slots). A hidden player is behind whoever is in front of them.
- The ball only changes direction when kicked, touched or bouncing.
- Kit colours differ per match: never hard-code them.
- A player's id becomes the shirt number once it is read, so both halves can be joined. Until then the player shows as a question mark that people can name from the footage.
- Clubs only ever see the follow cam (16:9 like YouTube), never a wide or whole-pitch video, so that nobody can train their own software on it. The 2D map and the drawn 3D view are fine.
- Judge only on footage the models were not trained on. For the test clip that is frames >= 450 (players) and >= 451 (ball).

## Hard rules

- Never commit secrets (`.env.local`, API keys, tokens). The Hugging Face token lives only in Kaggle/Colab secrets.
- Do not download or load third-party model weights (`.pt` etc.) from unvetted sources. Use our own trained ONNX
  exports (`player_v2.onnx`, the ball model when ready) or official Ultralytics base weights (`yolo11s.pt`).
- Licensing: Ultralytics YOLO is AGPL-3.0 (a closed commercial product needs an Enterprise licence or a switch to an
  Apache-2.0 detector such as RF-DETR / D-FINE / RT-DETRv2 / YOLOX). SoccerTrack v2 is CC BY 4.0, TeamTrack is MIT,
  SoccerTrack v1 is LGPL. Check licences before adding any dataset or model.
- Keep `pitchmap.py` compatible with Python 3.11 (Pi OS Bookworm): no nested same-type quotes in f-strings.
  Check with `python3.11 -m py_compile pitchcam/pitchmap.py`.
- Don't put AI model names/IDs in commit messages or code comments. Open pull requests only when asked.

## Where things stand (24 Dec 2026)

- **Goal:** retail about EUR 999, good under floodlights, live streaming, automatic upload.
- **Current rig:** Raspberry Pi 5 with two Camera Module 3 Wide. The views overlap only about 8 degrees, frames drift between the cameras, and the 5 V 1 A power bank is too weak.
- **Next prototype:** NanoPC-T6 (RK3588) with two CAM415 in the ASA case `hardware/production/arc_slim/`, on branch `claude/arc-airflow`. `README.md` and `PARTS.md` hold the design (24 Dec, with USB-C), `SHOPPING.md` every part with link and price (about EUR 670 with postage, first order about EUR 640, white ASA and paint already owned; the F1.0 night lens is a second order of about EUR 60, the first build uses the lens on the CAM415), `print/` the printer-ready files and guide, `extras/` what else to print, `guide/` how to solder, wire and build it in 3D. 8 solder joints. Charging is USB-C at the back (owner's wish, normal 20 to 30 W phone charger) through the port of one small IP2368 4S board, flush in the back wall with a rubber plug (owner: nothing may stick out); the price and size of that board are not confirmed, so measure it before the body is printed. The button (SparkFun 16 mm latching, white ring: no blue next to the orange) switches the battery itself, the waterproof fan (NMB 06015VE-24P) runs straight on the battery after the button, the ring on the 5 V of the board. Save and switch off on the phone first, then press the button out. No SSD: it records to the board's 64 GB (about 3 hours at 16 Mbit/s per camera, and it makes room by itself). No custom metal parts. Every hard case piece is printed (owner's rule); only glass, screws, brass threads and the soft seals are bought. Simulated only: nothing printed or measured. Cameras mount upside down (cable pin order). Live needs a phone hotspot or club Wi-Fi. The Codex case folders stay untouched.
- **Players:** `player_v2.onnx` with slot tracking. Weakest where players overlap. Slots are not fixed people over a half: `whoiswho.py` repairs that afterwards.
- **Ball:** model v2b with `balltrack.py`. Weakest with the ball between feet: needs more labelled footage.
- **Lens (Pi rig):** plain rectilinear, f about 818 px at 1080p. Use `pitchcam/stitch_rot/`, not the old fisheye model.
- **Live software for the new rig:** `pitchcam/livecam.py` (stitch, follow, record, stream) and `liveserver.py` (phone page). `box.py` runs safe shutdown and the heat and battery guards (and a button with switch board, if one is ever fitted); `upload.py` sends a finished match to the club's own storage (`cloud/`), which the site shows under Matches (`cloud.js`). `remote.py` and `cloud/golive.js`: a real club connects its YouTube account on the site and starts and ends the live match there (`cloud/README.md` has the Google setup; tested with a stand-in for Google, never with the real YouTube; the demo club keeps its pretend version). `python3 pitchcam/test_camera.py` runs the 37 tests, `node pitchcam/cloud/test_golive.mjs` the 9 of the server. All of it tested on recordings on a PC, never on the NanoPC-T6. First steps when the board arrives: `pitchcam/README.md`, "Live on the new camera".
- **Club site** (`pitchcam/web/app/`, published to `app/` on `gh-pages`): demo data. Look: flat black, Archivo, orange `#e25a1f` (from the owner's photo; never brownish, so no see-through orange on black; **only for our own brand and buttons, never for a loss, anything bad or a team**: the opponent gets its measured shirt colour, `pitchcam/web/match/kit_colour.py`), rounded buttons and pictures (`--r` 14 px, `--radius` 18 px), black pitch with rounded corners. **Everything lines up: neighbouring blocks start and end on the same lines, lists have fixed columns** (the owner asks for this every time). No spreadsheet-style tables on the analysis page, no glass cards or icon tiles ("AI-ish"). `match.js` is the analysis page: it plays the real 11 December match from the public `watch/` videos, with `shop/match11.json` made by `pitchcam/web/match/build_app_match.py` (shirt numbers are read from the video, a question mark where unsure; names are samples). A chosen player opens the full profile under the video. Our own look, on purpose unlike Veo (owner, 26 Dec): possession is a row of spells like a sound wave (`flow()`, `poss()`, also the play bar), heat maps are dots. On a phone the match page is three short pages under the video (`#mTabs`: Watch, Team, Players), the video stays in sight on Watch, circles are 44 px. `replay3d.js` plays the same moment in 3D (players at the tracked places, limbs and ball height drawn; also on the shop page with `shop/play3d.json`), `draw.js` draws on a paused moment and sends it as a picture, `cam3d.js` is the camera to turn and open on the shop page; `three.min.js` is three.js (MIT). Pitch data: x runs left to right as the camera sees it, y is **negative** near the camera. `pages.css` styles the matches, home, team, club and live pages: picture and number cards, never rows of small print. Going live rolls from start to end: no score, half-time or mark buttons; a planned match opens it at `#live/<team>/<match>`. `club.js` the club front page, `org.js` the team page (squad by shirt number, access) and the club page (`#org`: all teams, people, overlaps on the one camera), `#club/<team>` the visitor view, `buy.html` the shop preview (nothing is on sale).
- **Phone app** (`pitchcam/web/app/phone.html`, `phone.css`, `phone.js`, pictures in `phone/` made by `pitchcam/web/match/build_phone.py`): opens in the browser and goes on the home screen of an iPhone. Own video player: two video elements take turns over the two-minute files, it moves closer to the play by itself, slide, double tap, hold and pinch, own full screen turned on its side. Glass only on floating controls. Real: the 11 December match, naming question marks (kept on the phone). Pretend: camera page, going live, squad names. Tested in Chromium at phone size, not on a real iPhone.
- **iPhone app** (`ios/`, SwiftUI, iOS 26, TestFlight name "Hauk Cam", app ID `com.sidelinecam.club`): the same match and the same pretend parts as the phone page, plus the club: `Club.swift` (teams, squads, people, planned matches, account; a sample kept on the phone until there are logins), pages in `TeamPage.swift` and `ClubPage.swift`, shared pieces in `Parts.swift`. Only two corner sizes, `Brand.r` for blocks and `Brand.r2` inside them; round is for people, numbers and icon buttons (owner, 27 Dec). No Mac here: every push that touches `ios/` is built on GitHub's Mac (`.github/workflows/ios.yml`), which keeps pictures of every page on branch `claude/ios-pictures`, presses the buttons (`ios/Tests`) and sends it to TestFlight with the four `ASC_*`/`APPLE_*` secrets in GitHub. Content without a new version: change `pitchcam/web/app/phone/content.json`, `shop/match11.json` or the pictures, run `python3 ios/online.py`, publish `app/`; opened apps fetch it (`Online.swift`). Program code cannot go that way. Heat maps in the app are in colour (owner, 27 Dec). No boxes around lists, everything starts on the line of the title, teams are plain words (owner, 27 Dec: "too many boxes"). Connect YouTube is real (`Google.swift`, `YouTube.swift`): Google's own sign-in page, the permission stays in the keychain. It needs the public iOS client ID as `"google"` in `content.json` (no secret, works without a new version; how: `pitchcam/cloud/README.md`). Tested with a stand-in (`ios/Tests/google.py`), not yet with the real Google. **Going live is real with the camera of the iPhone** (owner, 27 Dec: "not like demo", with goals and everything live needs, which replaces the older "no score" rule for the app; the website still rolls from start to end): `Air.swift` films, draws the score into the picture, records on the phone and sends to YouTube by RTMPS (HaishinKit, BSD-3), a broken line comes back by itself; `LivePage.swift` is the page; the YouTube steps are in `Google.swift`. Default is "with the link", and only shirt numbers go to YouTube, never names. `Tests/Fingers.swift` `testLive` runs a whole match against `Tests/google.py`, which receives the picture with ffmpeg. The Hauk Cam as the source is not connected yet: its `liveserver.py` already has start, stop and a stream key.
- **Costs and plans:** `docs/COSTS.md`: about EUR 4 to analyse a full match, about EUR 0.50 a year to keep the follow cam (measured, prices of 24 Dec 2026). The sold product must run without any AI assistant: every step a program, a person only confirms. Still by hand: `autokits.py` finds both teams by itself but not yet keepers and referee; pitch points; starting the steps one after the other. The camera sends the follow cam to the club, and both full views to our own private store when the club agreed (`upload.py`, `cloud/README.md`); stitching those on our side is not built.
- **Order of release (owner, 24 Dec 2026):** first the camera with live on YouTube and the recording on the club website (`cloud.js`: 1080p at 3 Mbit/s, half of what the camera records), **without analysis**. Matches stay as long as the club pays, or on the club's YouTube: then the site shows the picture and a button (`cloud/README.md`). A real club never sees the sample match or its analysis, only the demo club does. The full views from those clubs train our models. The analysis comes later.
- **Match site:** branch `gh-pages`, public, limit 1 GB. Videos in `watch/` were pushed by hand; `pitchcam/web/publish_pages.sh` does not build that folder.

## Next, in order

1. Ball: more labelled footage with the ball between feet, air and ground handling, a full ball answer key.
2. Identity: `pitchcam/whoiswho.py` says which number every slot is at every moment (`docs/SCORING.md`: about 95% right when it shows a number, known about 45% of the time). Next: more time with a number (better reader for 17, 37 and 65, fewer slot jumps in tracking itself), then test on a second match.
3. Data: 1,000 to 1,500 corrected frames from 10 or more of our own matches.
4. New rig: run the live software on the board (speed, camera driver, AI chip, button and safe shutdown), 150 minute heat and power test.

## Things the code does not tell you

- Not in git: match videos, `pano5.*` and the ONNX models. They are on the owner's Drive; `docs/HISTORY.md` says how to rebuild the test panorama.
- Pair camera frames by capture time (`stitch.py --pts`). The recorder drops frames, so equal frame numbers are not the same moment.
- `remove_static` in `balltrack.py` is tuned for about 30 s: use windows of about 1 minute on a full match.
- Several far-side clicks in the player answer key are on waists, not feet. Do not tune to them.
- `balldetect.scan` must cover the full width; an old default skipped the left third.
- Test video pages on a server with HTTP range support; `python3 -m http.server` has none.
- The 36 minute ActionStitch video is for private testing only: never publish it.
- Recorder without a Pi: `python3 pitchcam/server.py --simulate --out /tmp/rec`, then http://localhost:8080. Check the phone page at phone size.
- Player score: `python3 pitchcam/pitchmap.py score VIDEO POINTS KEY`. The other scoring commands are in `docs/SCORING.md`.
- Web app check: `npx tsc --noEmit`. There are no automated tests for it.
