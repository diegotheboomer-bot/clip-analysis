"""Hauk Cam control server. Open http://10.42.0.1:8080 on your phone (HaukCam Wi-Fi).

Run:  python3 server.py              (on the Pi)
      python3 server.py --simulate   (anywhere, fake cameras)
"""

import argparse
import secrets
import os
import hmac
import json
import re
import shutil
import signal
import subprocess
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from recorder import Recorder, Settings

HERE = Path(__file__).parent
SAFE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]*$")  # session and file names only, no paths


def make_handler(rec: Recorder):
    token_file = rec.s.out / ".pairing-token"
    try:
        fd = os.open(token_file, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        pass
    else:
        with os.fdopen(fd,"w") as out:
            out.write(secrets.token_urlsafe(24))
        print("First boot pairing token:", token_file.read_text().strip(), flush=True)
    token = token_file.read_text().strip()
    if not token:
        raise RuntimeError("Pairing token is empty")
    rec.pairing_token = token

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
            if p == "/setup":
                return self.send(200,(HERE/"static/checklist.html").read_bytes(),"text/html")
            if p == "/api/status":
                return self.send(200, rec.status())
            if p == "/api/recordings":
                return self.send(200, rec.recordings())
            m = re.fullmatch(r"/api/preview/(\d)\.jpg", p)
            if m:
                i = int(m.group(1))
                if i >= rec.cam.count:
                    return self.send(404, {"error": "no such camera"})
                try:
                    return self.send(200, rec.cam.preview(i), "image/jpeg")
                except Exception as e:
                    return self.send(500, {"error": str(e)})
            m = re.fullmatch(r"/files/([^/]+)/([^/]+)", p)
            if m and SAFE.match(m.group(1)) and SAFE.match(m.group(2)):
                return self.send_file(rec.s.out / m.group(1) / m.group(2))
            self.send(404, {"error": "not found"})

        def send_file(self, f: Path):
            if not f.is_file():
                return self.send(404, {"error": "not found"})
            self.send_response(200)
            self.send_header("Content-Type", "video/mp4" if f.suffix == ".mp4" else "application/octet-stream")
            self.send_header("Content-Length", str(f.stat().st_size))
            self.send_header("Content-Disposition", f'attachment; filename="{f.parent.name}_{f.name}"')
            self.end_headers()
            with open(f, "rb") as fh:
                shutil.copyfileobj(fh, self.wfile, 1 << 20)

        def do_POST(self):
            if not hmac.compare_digest(self.headers.get("X-Hauk-Token",""),token):
                self.close_connection = True
                return self.send(401,{"ok":False,"message":"Pair with the camera using its setup token"})
            p = self.path
            if p == "/api/start":
                try:
                    size = int(self.headers.get("Content-Length",0))
                    if not 0 <= size <= 4096:
                        raise ValueError("Match details too large")
                    details = json.loads(self.rfile.read(size)) if size else {}
                    from match_details import validate
                    details = validate(details)
                except (ValueError,TypeError,AttributeError) as exc:
                    return self.send(400, {"ok":False,"message":str(exc)})
                ok, msg = rec.start(details)
                return self.send(200 if ok else 409, {"ok": ok, "message": msg})
            if p == "/api/stop":
                ok, msg = rec.stop()
                return self.send(200 if ok else 409, {"ok": ok, "message": msg})
            m = re.fullmatch(r"/api/quality/(high|standard)", p)
            if m:
                ok, msg = rec.set_quality(m.group(1))
                return self.send(200 if ok else 409, {"ok": ok, "message": msg})
            if p == "/api/shutdown":
                rec.prepare_shutdown()
                self.send(200, {"ok": True})
                if not rec.simulate:
                    subprocess.Popen(["sudo", "-n", "systemctl", "poweroff"])
                return
            self.send(404, {"error": "not found"})

    return H


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--simulate", action="store_true", help="fake cameras, for testing without a Pi")
    ap.add_argument("--port", type=int, default=8080)
    ap.add_argument("--out", default=str(Path.home() / "recordings"))
    ap.add_argument("--quality", choices=["high", "standard"], help="high = 2304x1296 at 12 Mbps (default), standard = 1080p at 8 Mbps; "
                    "without this, the last choice made on the phone page is used")
    ap.add_argument("--width", type=int, help="override the quality preset")
    ap.add_argument("--height", type=int)
    ap.add_argument("--fps", type=int, default=25)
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
        rec.prepare_shutdown()
        rec.cam.close()


if __name__ == "__main__":
    main()
