# Scoring

- `score` matches our positions to the answer key within 2 m on the pitch: found %, extra dots, right role %, median error.
- The first 15 s of the test clip were used in training. Judge generalisation on frames ≥ 450 only
  (filter `pano5_answer_key.json` to `frame >= 450`; that subset is 15 frames / 345 people).
- Current results on the rebuilt panorama (player_v2 + referee filler + slots + occlusion + kit split + swap fixing,
  kits from `pano5_kits_v2.json`), 3 Dec 2026: held-out found 95.7% (330/345), 15 extra, right role 99.1%,
  median 0.32 m. Whole clip: 92.7%, 56 extra, 99.4%, 0.36 m. (The older 97% was measured on the first panorama.)
  Most remaining misses are two players overlapping in one detector box, plus 3 true detector misses on the far side.
- Known issue with the key itself: several far-side clicks are on players' waists, not feet, which counts some
  correct dots as "extra". Don't tune tracking to those.
- **Events** (`pano5_event_marks.json`, owner's marks 3 Dec: 10 passes, 2 duels, no shots; owner: Team A had the ball almost the whole clip, duels are just disputed balls): `python3 pitchcam/score_events.py pano5.events.json pitchcam/testdata/pano5_event_marks.json`, match within 0.7 s and same team. Before 3 Dec fixes: 5/10 passes, 2 wrong. After (fly-by rule: a player the ball runs straight past did not touch it; pass length from passer to receiver): **7/10, 0 wrong**; possession = team of the last real touch: A 68%, B 27% (B only 10.9-16.3 s and 20.9-22.0 s), duel 5%; 2 "lost" not marked by the owner (15.2 s B->A is plausible since B had passes before). Misses: 9.2 s (ball goes back to the same player), 10.5 s / 13.7 s (around a B spell the owner marks as A).
- **Possession marks** (`pano5_possession_marks.json`, owner 3 Dec: 17 Received/Passed marks by player, from the marking page `pitchcam/web/annotate/`, artifact https://claude.ai/artifact/U5dXPdqysNCbe8boHj64MX, db doc `answers/possession`): `python3 pitchcam/score_possession.py pano5.mp4 pitchcam/testdata/pano5_points.json dets.json pitchcam/testdata/pano5_possession_marks.json [--sweep]`. Before: 5/9 passes (same passer and receiver), 4 extra; after the fly-past speed rule (`FLY_V`, ball never below 8 m/s = it flew past): **6/9, 2 extra**, team agreement 89.7%. Threshold sweeps (POSS_R, HOLD_MARGIN, ...) gave no clear win. Remaining misses: 4.0 s passer A8 vs marked A10; 7.5 s A6->A1 then A1 one-touch to A3 (ball projects ~1 m nearer B2 than A1; long pass likely in the air). The dashboard uses these marks by default (`web/match/marks.json`). On the older event key this costs the 14.8 s B pass, which the newer marks say was B3 clearing to A6.
- **Ball** (`pano5_ball_key.json`: 36 frames with the ball, 5 not visible; run `python3 pitchcam/balltrack.py dets.json pitchcam/testdata/pano5_ball_key.json`, dets from the ONNX model on 640 px tiles upscaled to 1280):
  v1 model, whole key: tracker 26/36 found, 1 wrong, 1 false ball on a not-visible frame (best per-frame rule 19/36).
  Held-out frames >= 451 (18 with the ball, 2 not visible): v1 tracker 9/18 (1 wrong); v2b tracker 14/18 (1 wrong);
  **v2b + "turns only at a player's feet" rule (balltrack.py, needs pano.tracks.jsonl): 16/18, 0 wrong.** The one
  "false ball" (frame 703) is the ball hidden behind a player's legs: the key says not visible, the estimate is right.
  The 2 misses (787, 808) are the ball between players' feet, barely detected: needs training examples of that.
  The detector is sensitive to where the tile grid falls (19-27/36 depending on the offset): another sign it needs more training on this camera.
- Ball labels for retraining: `pitchcam/testdata/pano5_ball_labels_first14s.json` (frames 1-430; read its `note`: some labels are only ~10 px accurate and must not be used as positions).


## Live follow cam (`pitchcam/livecam.py`, 23 Dec 2026)

Replay of stored detections of 23 minutes of the 11 Dec match, only looking where the live version would look, 2 squares of 640 px at a time.
"In picture" is measured against the sightings of the offline tracker, which is itself wrong in some of the misses.

| Looks per second | Squares | Ball in picture | Out for more than 2 s |
|---|---|---|---|
| 5 | 2 | 83.1% | 23 times |
| 3 | 2 | 83.5% | 23 times |
| 2 | 2 | 83.0% | 25 times |
| 5 | 1 | 77.4% | 38 times |

First version (one ball at a time, no memory of fixed spots): 68.5%, 54 times. The offline follow cam, which sees the whole match first: 99.0%.
Drawing one 1080p picture from two 4K pictures: 10 to 13 ms on a 4-core PC. Not measured on the NanoPC-T6.

## Shirt numbers (`pitchcam/shirtnumbers.py`, 24 Dec 2026)

Tested on the second half of the 11 Dec match: 404 runs (one player, not hidden, not crossed) read by eye before the model saw them, 227 with a
number and 177 without. Trained on drawn numbers and on the first half of the same match, so it is the same camera, light and kits. The limits
were chosen on this same test, so expect a little worse on a new match.

| Vote above, share above | Right | Wrong | Number read where there is none |
|---|---|---|---|
| best guess, always | 189 of 227 | 38 | not used like this |
| 0.8, 0.55 | 127 | 3 | 0 of 177 |
| 1.2, 0.6 | 112 | 2 | 0 of 177 |
| **1.5, 0.7 (used)** | **86** | **0** | **0 of 177** |

The three mistakes at the looser limits were 17 read as 7 (twice) and 65 read as 6: one digit was hidden. Players whose shirt was never in the
training: 39 of 134 runs right at 1.2, 0.6. Only players taller than 85 px in the wide video are tried. The model file
`number_reader.onnx` (4 MB) is not in git.

Whole match (24 Dec 2026): 184 runs read (118 and 66). Only 2 contradict each other (one number in two places at once), and in the pictures the
reader is right both times: the tracking label had jumped to another player. **What it shows about the tracking: in 59 of 150 cases (39%) the next
number read in the same slot is a different one, so a slot is not one person.** Read runs cover only 5% (first half) and 2.5% (second half) of the
playing time of the outfield slots. So the numbers must first repair the slots: that is `whoiswho.py`, below.

## Who is who (`pitchcam/whoiswho.py`, 26 Dec 2026)

Three clues together: numbers read (also the unsure ones), looks (learned from the match itself) and usual place. Test: the 393 runs with a number
read by eye. 20 second blocks were hidden (one in five, in turns), with everything read in them; the program had to say who it was from the rest.
The other eye readings were given as confirmed. The settings were chosen on this same test and match: expect a little worse on a new one.

| Best guess, always, number hidden | First half | Second half |
|---|---|---|
| numbers only | 59% | 48% |
| with place | 70% | 56% |
| with place and looks | 88% | 74% |
| with place and looks, other eye readings given | 89% | 78% |

| Shown on the site above, kept above | Right, first half | Right, second half | Time with a number |
|---|---|---|---|
| 0.7, 0.5 | 138 of 142 | 156 of 174 | about 52% |
| **0.85, 0.6 (used)** | **113 of 114** | **146 of 158** | **about 43%** |
| 0.95, 0.7 | 103 of 104 | 118 of 123 | about 35% |

With nothing hidden (the site) outfield players have a number about 45% of the time; the rest is a question mark. The wrong ones are mostly
where tracking itself jumps to another player. Distance, heat map and the rest of a player are counted only while the number is known.
