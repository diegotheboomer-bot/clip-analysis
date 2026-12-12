# Hauk Cam recorder

Records both cameras at the same time and lets you control them from your phone over the Pi's own Wi-Fi.

## Install (once, on the Pi)

1. Flash **Raspberry Pi OS (64-bit)** with Raspberry Pi Imager. In the settings, set a username/password and your home Wi-Fi, and turn on SSH.
2. Plug in both cameras (Pi powered off), boot, and SSH in.
3. Run:
   ```
   git clone --branch codex/recorder-efficiency https://github.com/diegotheboomer-bot/clip-analysis.git
   cd clip-analysis/pitchcam
   chmod +x setup.sh
   sudo ./setup.sh "choose-a-wifi-password"
   ```
4. Quick camera check: `rpicam-hello --list-cameras` should list 2 cameras.

## At the pitch

1. Power on and wait about 1 minute.
2. On your phone, join Wi-Fi **HaukCam**.
3. Open **http://10.42.0.1:8080**.
4. Tap **Live view** to check framing. Preview runs for up to 30 seconds at 4 fps. Tap the image to close it. Tap the record button to start. Recording runs independently of the phone. Check that dropped frames stay at 0%. A quick preview during capture lasts up to 10 seconds at 1 fps.
5. Hold the record button for one second to stop. Wait for saving to finish. Then use **Shut down** before unplugging.

Recordings go to `~/recordings/<date_time>/`, one folder per match:

| File | What it is |
|---|---|
| `cam0.mp4`, `cam1.mp4` | The two videos |
| `cam0_pts.txt`, `cam1_pts.txt` | Exact time of every frame. The stitcher uses these. |
| `session.json` | Settings, why the recording stopped, and the time offset between the cameras |

You can download the files from the phone page, or copy them over home Wi-Fi with `scp`.

## Safety

- **Overheating:** recording stops automatically at 82°C. The tile turns amber at 75°C.
- **Storage:** the recorder reserves 1 GB plus five seconds at the selected bitrate. SD time left estimates available storage. For 150 minutes at target rates, allow at least 20 GB free at Standard or 29 GB at High, with extra space for bitrate variation.
- **Power:**
  - Supply shows the input voltage when available. Resolve any undervoltage warning before the match.
  - The power bank's battery % cannot be read, so charge it fully before each match.
- **Power cut:** both streams are saved directly as fragmented MP4 with roughly one-second keyframe intervals. On restart, interrupted sessions are marked incomplete. Check the videos before relying on them. Unflushed data or a damaged card may be lost. Older unfinished raw H.264 sessions still use conversion on startup.

## Test without a Pi

```
python3 server.py --simulate --out /tmp/rec
```
Then open http://localhost:8080. To test the overheat stop, set `PITCHCAM_FAKE_TEMP=85` before running.

## Options

**Quality** (switch on the phone page when not recording; the choice is remembered):

| | Size per camera | About per 90-min match (both cameras) |
|---|---|---|
| High | 2304×1296, 12 Mbps | 16 GB |
| Standard (default) | 1920×1080, 8 Mbps | 11 GB |

High gives the detector about 20% more detail on players and the ball. If the page says the Pi can't keep up
(dropped frames), stop, switch to Standard and start again.

`python3 server.py --help` lists the options, e.g. `--quality standard`, `--fps 30`, `--bitrate 10000000`.

## Still to verify on the real hardware

- **Encoding load:** the Pi 5 has no hardware video encoder, so both streams are encoded on the CPU. Raspberry Pi says one 1080p30 stream encodes in real time; two High-quality streams are about 2.4× that and untested. First check both sensors wake after idle. Compare Standard and High for ten minutes each in the same conditions. Run a 150-minute battery test at the chosen setting with both cameras in the closed case. Log USB watt-hours, peak temperature, dropped frames and power warnings. Check both downloads play and seek near the end, and inspect both timestamp files. A previously saved High selection persists until you choose Standard.
- **Camera sync:** the offset between the cameras is measured from sensor timestamps and saved, but the frames themselves are not locked together, so they can be up to about half a frame (20 ms) apart. libcamera has a camera-sync mode that could lock them; it's worth trying later.
- **Wi-Fi switching:** check that the Pi uses home Wi-Fi when it's in range and the HaukCam hotspot when it isn't.

## Stitching the two videos

On a laptop (needs Python, `pip install opencv-python-headless numpy scipy`, and ffmpeg):

```
python3 stitch.py ~/recordings/<match>/cam0.mp4 ~/recordings/<match>/cam1.mp4 -o pano.mp4
```

It lines the two videos up (camera timestamps in `session.json`, or the audio for clips from other cameras), measures and corrects lens curvature automatically, works out the overlap once from an empty-pitch background, and moves the join every frame so it goes around players. Options: `--offset` (sync by hand), `--lens none` or `--lens 984` (force the lens correction), `--width`, `--seconds`.

## Players on a 2D pitch

After stitching (which also saves `pano.geometry.npz` and an empty-pitch `pano.background.jpg`):

```
pip install ultralytics
python3 pitchmap.py detect pano.mp4 --model player_v2.onnx --extra-model yolo11s.pt   # finds and tracks people -> pano.tracks.jsonl
python3 pitchmap.py kits pano.mp4 points.json              # groups everyone on the pitch by shirt colour -> pano.kits/
python3 pitchmap.py render pano.mp4 points.json kits.json  # -> pano.map.mp4 (video + 2D pitch) and pano.positions.csv
```

- `points.json`: once per camera setup, tap known points (corners, penalty-box corners, penalty spots) on
  `pano.background.jpg` with the Pitch Marker page. Pitch length and width are worked out from the fixed
  penalty-box size, and the straight white lines are traced automatically to tighten the fit.
- `kits.json`: once per match, label the shirt-colour groups (Team A, Team B, keepers, referee, not a player)
  with the Kit Setup page. No kit colours are built in, so any match works.
- Football's head counts are applied per frame: at most 10 outfield players per team, 1 keeper each, 1 referee.
- Name swaps: wherever two teammates meet, what each looked like before and after (hair/skin, shirt, shorts, socks) is
  compared. Clear swaps are fixed automatically; unclear meetings are listed in `pano.review.json` for a person to check.

### Our football player model

`training/train_kaggle.ipynb` trains it (SoccerTrack v2 + our own tiles + colour augmentation; a free Kaggle GPU, about 3 h).
It finds players and keepers but ignores the referee (SoccerTrack doesn't label referees), so `--extra-model yolo11s.pt`
adds the general model's boxes wherever ours found nothing. Scored on our answer key's last 15 s (never trained on):
found 96% (general model alone: 92%), right team/role 99% (95%). `training/train_ball_kaggle.ipynb` trains the ball model on TeamTrack.
