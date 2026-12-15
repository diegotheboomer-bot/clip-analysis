"""Hauk Cam control server. Open http://10.42.0.1:8080 on your phone (HaukCam Wi-Fi).

Run:  python3 server.py              (on the Pi)
      python3 server.py --simulate   (anywhere, fake cameras)
"""

import argparse
import json
import re
import time
import shutil
import signal
import subprocess
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from recorder import Recorder, Settings

HERE = Path(__file__).parent
SAFE = re.compile(r"^[\w.-]+$")  # session and file names only, no paths


def make_handler(rec: Recorder):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def send(self, code, body, ctype="application/json"):
            if isinstance(body, (dict, list)):
                body = json.dumps(body).encode()
            elif isinstance(body, str):
                body = body.encode()
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            p = self.path.split("?")[0]
            if p == "/":
                return self.send(200, (HERE / "static" / "index.html").read_bytes(), "text/html; charset=utf-8")
            if p == "/api/status":
                return self.send(200, rec.status())
            if p == "/api/recordings":
                return self.send(200, rec.recordings())
            if p == "/api/preview/pano.jpg":
                if not rec.pano_ready():
                    return self.send(404, {"error": "stitched view not available"})
                try:
                    return self.send(200, rec.pano_jpeg(), "image/jpeg")
                except Exception as e:
                    return self.send(500, {"error": str(e)})
            m = re.fullmatch(r"/api/preview/(\d)\.jpg", p)
            if m:
                i = int(m.group(1))
                if i >= rec.cam.count:
                    return self.send(404, {"error": "no such camera"})
                try:
                    return self.send(200, rec.cam.preview(i), "image/jpeg")
                except Exception as e:
                    return self.send(500, {"error": str(e)})
            if p == "/api/live/pano.mjpg":
                return self.live("pano")
            m = re.fullmatch(r"/api/live/(\d)\.mjpg", p)
            if m:
                return self.live(int(m.group(1)))
            m = re.fullmatch(r"/files/([^/]+)/([^/]+)", p)
            if m and SAFE.match(m.group(1)) and SAFE.match(m.group(2)):
                return self.send_file(rec.s.out / m.group(1) / m.group(2), "dl=1" in self.path)
            self.send(404, {"error": "not found"})

        def live(self, i):
            """Live view as an MJPEG stream (the browser shows it as a moving picture).
            While recording it drops to LIVE_FPS_REC so the two video encoders keep the CPU (the page turns it off at record start; the user can turn it back on)."""
            if i == "pano" and not rec.pano_ready():
                return self.send(404, {"error": "stitched view not available"})
            if i != "pano" and i >= rec.cam.count:
                return self.send(404, {"error": "no such camera"})
            grab = rec.pano_jpeg if i == "pano" else (lambda: rec.cam.preview(i))
            self.send_response(200)
            self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=frame")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            t_end = time.time() + 300   # the page reconnects; this stops a forgotten tab streaming forever
            try:
                while time.time() < t_end:
                    t0 = time.time()
                    jpg = grab()
                    self.wfile.write(b"--frame\r\nContent-Type: image/jpeg\r\nContent-Length: " + str(len(jpg)).encode() + b"\r\n\r\n" + jpg + b"\r\n")
                    time.sleep(max(0.0, 1 / (LIVE_FPS_REC if rec.session else LIVE_FPS) - (time.time() - t0)))
            except (BrokenPipeError, ConnectionResetError):
                pass
            except Exception as e:
                print("live view error:", repr(e), flush=True)

        def send_file(self, f: Path, download: bool):
            """Serves a recording. Supports Range requests so the phone can play and seek the video in the page."""
            if not f.is_file():
                return self.send(404, {"error": "not found"})
            size = f.stat().st_size
            start, end, code = 0, size - 1, 200
            m = re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range", "").strip())
            if m and (m.group(1) or m.group(2)):
                if m.group(1):
                    start = int(m.group(1))
                    end = min(int(m.group(2)), size - 1) if m.group(2) else size - 1
                else:
                    start = max(0, size - int(m.group(2)))
                if start > end:
                    self.send_response(416)
                    self.send_header("Content-Range", f"bytes */{size}")
                    self.end_headers()
                    return
                code = 206
            self.send_response(code)
            self.send_header("Content-Type", "video/mp4" if f.suffix == ".mp4" else "application/octet-stream")
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Content-Length", str(end - start + 1))
            if code == 206:
                self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
            if download:
                self.send_header("Content-Disposition", f'attachment; filename="{f.parent.name}_{f.name}"')
            self.end_headers()
            try:
                with open(f, "rb") as fh:
                    fh.seek(start)
                    left = end - start + 1
                    while left > 0:
                        chunk = fh.read(min(1 << 20, left))
                        if not chunk:
                            break
                        self.wfile.write(chunk)
                        left -= len(chunk)
            except (BrokenPipeError, ConnectionResetError):
                pass   # the browser stops reading when the user seeks or closes the player

        def do_POST(self):
            p = self.path
            if p == "/api/start":
                ok, msg = rec.start()
                return self.send(200 if ok else 409, {"ok": ok, "message": msg})
            if p == "/api/stop":
                ok, msg = rec.stop()
                return self.send(200 if ok else 409, {"ok": ok, "message": msg})
            m = re.fullmatch(r"/api/quality/(high|standard)", p)
            if m:
                ok, msg = rec.set_quality(m.group(1))
                return self.send(200 if ok else 409, {"ok": ok, "message": msg})
            m = re.fullmatch(r"/api/delete/([^/]+)", p)
            if m:
                ok, msg = rec.delete(m.group(1)) if SAFE.match(m.group(1)) else (False, "Bad name")
                return self.send(200 if ok else 409, {"ok": ok, "message": msg})
            if p == "/api/shutdown":
                if rec.session:
                    rec.stop("Stopped for shutdown")
                self.send(200, {"ok": True})
                # Wait for mp4 wrapping to finish, then power off (Pi OS user has passwordless sudo).
                subprocess.Popen(["sh", "-c", "sleep 2; while pgrep -x ffmpeg >/dev/null; do sleep 1; done; sync; sudo -n systemctl poweroff"])
                return
            self.send(404, {"error": "not found"})

    return H


LIVE_FPS_REC = 2    # live view while recording, if switched on: keeps CPU for the video (check Dropped stays 0)
LIVE_FPS = 10       # live view while not recording (30 made the Pi hot on a weak supply; software JPEG per frame)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--simulate", action="store_true", help="fake cameras, for testing without a Pi")
    ap.add_argument("--port", type=int, default=8080)
    ap.add_argument("--out", default=str(Path.home() / "recordings"))
    ap.add_argument("--quality", choices=["high", "standard"], help="high = 2304x1296 at 12 Mbps (default), standard = 1080p at 8 Mbps; "
                    "without this, the last choice made on the phone page is used")
    ap.add_argument("--width", type=int, help="override the quality preset")
    ap.add_argument("--height", type=int)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--bitrate", type=int, help="bits per second, per camera (overrides the preset)")
    ap.add_argument("--max-temp", type=float, default=82.0)
    ap.add_argument("--min-free-gb", type=float, default=1.0)
    a = ap.parse_args()

    s = Settings(quality=a.quality, width=a.width, height=a.height, fps=a.fps, bitrate=a.bitrate, out=Path(a.out),
                 max_temp=a.max_temp, min_free_gb=a.min_free_gb)
    s.from_page = not (a.quality or a.width or a.bitrate)   # explicit options win over the page's saved choice
    rec = Recorder(s, simulate=a.simulate)
    srv = ThreadingHTTPServer(("0.0.0.0", a.port), make_handler(rec))
    print(f"Hauk Cam ready on port {a.port} ({rec.cam.count} camera(s){', SIMULATED' if a.simulate else ''})")
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))  # systemd stop -> clean stop
    try:
        srv.serve_forever()
    finally:
        if rec.session:
            rec.stop("Server stopped")
        rec.cam.close()


if __name__ == "__main__":
    main()
