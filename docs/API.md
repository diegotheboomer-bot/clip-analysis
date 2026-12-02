# Recorder API

Use the camera hotspot base URL `http://10.42.0.1:8080`. Use `http://localhost:8080` for the simulator. The recorder accepts requests without authentication on its listening interface. POST endpoints take an empty body.

| Method and path | Response |
|---|---|
| GET /api/status | Recording flag, camera count, resolution, quality, temperature, free GB, estimated minutes and finalising flag. During recording also returns session name, elapsed seconds, frames and drop estimate per camera, and start offsets in milliseconds when available. Hardware readings can be null. |
| GET /api/preview/0.jpg | JPEG snapshot. Use camera index 1 for the second camera. Missing cameras return 404. |
| GET /api/recordings | Array of sessions with name, state, seconds, stop reason and downloadable video filenames and sizes. |
| POST /api/start | Starts a session. Returns its name in message. An active session or failed safety check returns 409. |
| POST /api/stop | Stops capture and schedules finalisation. An idle recorder returns 409. |
| POST /api/quality/high or /api/quality/standard | Saves the preset while idle. Returns 409 during capture. |
| POST /api/shutdown | Stops recording, waits for recorder finalisation, acknowledges, then requests Pi poweroff. In simulation the service stays up with recording disabled. |
| GET /files/{session}/{file} | Downloads one file, including session.json and timestamp sidecars. Missing files return 404. |

Example session in a shell

```sh
base=http://localhost:8080
curl -fsS "$base/api/status"
curl -fsS -X POST "$base/api/quality/standard"
curl -fsS -X POST "$base/api/start"
curl -fsS "$base/api/preview/0.jpg" -o preview.jpg
curl -fsS -X POST "$base/api/stop"
curl -fsS "$base/api/recordings"
```

Successful start, stop and quality calls return a JSON object such as `{"ok":true,"message":"standard"}`. Poll status until finalising is false before copying files. Preserve both cam MP4s, both PTS files and session.json together for processing.

Every POST requires the X-Hauk-Token header. A random pairing token is created once in RECORDINGS/.pairing-token with mode 0600. Read it locally during setup with `cat ~/recordings/.pairing-token`. The phone asks on its first action and remembers it in browser storage. A rejected token is cleared. Keep the token file private. GET status remains available to the status LED service.

```sh
curl -X POST -H "X-Hauk-Token: $HAUK_TOKEN" http://localhost:8080/api/start
```

POST /api/start accepts a JSON body with team_a, team_b, kit_a, kit_b, format, length, width and half. Dimensions are metres. The format presets are 11v11 at 100 × 64, 9v9 at 80 × 50, and 7v7 at 60 × 40. They can be adjusted. Invalid details return 400. Saved session.json includes match metadata. Processing reads its dimensions. Landmark calibration and group-to-role kit labels still require review.

GET /api/status now includes uploads with session, status, verified file count and total file count. GET /setup serves the first-boot checklist.
