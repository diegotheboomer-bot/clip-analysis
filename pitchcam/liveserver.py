"""The phone page and buttons for the new camera (live stitch and follow cam). The Raspberry Pi rig keeps using server.py.

    python3 liveserver.py --cal rig_new.json --left /dev/video11 --right /dev/video20 --ball ball.rknn --players player.rknn
    python3 liveserver.py --cal rig.json --files LEFT.mp4 RIGHT.mp4        test it anywhere with a recording

Start always records. It also goes live when a YouTube key is saved and "Live" is on. Nothing here can stop the recording except Stop.
"""
import argparse
import json
import os
import re
import shutil
import signal
import socket
import sys
import threading
import time
from http.server import ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace

import cv2
import numpy as np

import livecam as lc
from server import make_handler

HERE = Path(__file__).parent
KEY = Path.home() / ".hauk" / "stream.key"           # only on the camera, never in a reply or a log
YOUTUBE = "rtmps://a.rtmps.youtube.com:443/live2/"
MATCH_MIN = 150                                      # recording time a match day needs
MB_PER_S, MB_FOLLOW = (2 * 25 + 6) / 8, 6 / 8        # both cameras and the follow cam; the follow cam alone


class Paced(lc.FileSource):
    """A recording played at normal speed, over and over: stands in for the cameras."""

    def __init__(self, files, start, shift):
        self.a, self.off, self.t0 = (*files, start, None, shift), 0.0, None
        super().__init__(*self.a)

    def __iter__(self):
        self.t0 = time.time()
        while True:
            t = 0.0
            for t, L, R in super().__iter__():
                time.sleep(max(0.0, self.t0 + self.off + t - time.time()))
                yield self.off + t, L, R
            self.off += t + 1 / lc.FPS
            super().close()
            super().__init__(*self.a)


class Match:
    def __init__(self, a):
        self.a, self.cal_file, self.lock, self.live, self.on, self.t0, self.dir, self.want_live = a, Path(a.cal), threading.Lock(), None, False, 0, None, True
        self.finder = lc.Finder(a.ball, a.players, per_look=a.squares) if a.ball or a.players else None
        self.net, self.saving = (0, False), False
        self._run()

    def _run(self, folder=None, url=None):
        cal = json.loads(self.cal_file.read_text())
        a = self.a
        src = Paced(a.files, a.start, a.shift) if a.files else lc.GstSource(a.left, a.right, record=folder)
        self.live = lc.Live(src, cal, folder and folder / "follow.mkv", url, self.finder, mic=a.mic, looks=a.looks)
        self.live.start()

    def _keep(self):
        """If the picture stops while a match is on, start again in a new part of the same match by itself."""
        n = 1
        while self.on:
            time.sleep(1)
            with self.lock:
                if self.on and self.live.halt:
                    n += 1
                    part = self.dir / f"part{n}"
                    part.mkdir(exist_ok=True)
                    try:
                        self._run(part, self._url())
                    except Exception as e:
                        self.live.err = str(e)

    def _url(self):
        if not self.want_live:
            return None
        return self.a.test_url or (YOUTUBE + KEY.read_text().strip() if KEY.exists() else None)

    def start(self):
        with self.lock:
            if self.on:
                return True, "Already recording"
            if self.free_min() < 10:
                return False, "Not enough space to record. Delete a match first."
            self.live.finish()
            self.dir = self.a.out / time.strftime("%Y-%m-%d_%H-%M-%S")
            self.dir.mkdir(parents=True)
            self._run(self.dir, self._url())
            self.on, self.t0 = True, time.time()
        threading.Thread(target=self._keep, daemon=True).start()
        return True, "Recording"

    def stop(self):
        with self.lock:
            if not self.on:
                return True, "Already stopped"
            self.on = False
        self.saving = True
        threading.Thread(target=self._save, daemon=True).start()
        return True, "Saving the match"

    def _save(self):
        with self.lock:
            self.live.finish()
            self._run()
            self.saving = False

    def free_min(self):
        self.a.out.mkdir(parents=True, exist_ok=True)
        return shutil.disk_usage(self.a.out).free / 1e6 / (MB_FOLLOW if self.a.files else MB_PER_S) / 60

    def _internet(self):
        if time.time() - self.net[0] > 15:
            self.net = (time.time(), self.net[1])

            def look():
                try:
                    socket.create_connection(("a.rtmps.youtube.com", 443), 4).close()
                    self.net = (time.time(), True)
                except OSError:
                    self.net = (time.time(), False)
            threading.Thread(target=look, daemon=True).start()
        return self.net[1]

    def checks(self):
        """What a coach needs to know before kick-off, in plain words: [name, ok, what to do]."""
        out, now = [], self.live.now
        if now is None or self.live.halt:
            out.append(["Cameras", False, "No picture. Switch the camera off and on again." + (f" ({self.live.err})" if self.live.err else "")])
        else:
            for name, im in (("Left lens", now[1]), ("Right lens", now[2])):
                y = im[:self.live.rig.h:4, ::4]
                sharp, light = float(cv2.Laplacian(y, cv2.CV_32F).var()), float(y.mean())
                out.append([name, light > 22 and sharp > 12, "" if light > 22 and sharp > 12 else "Very dark: is the cap still on?" if light <= 22 else "Looks blurred: wipe the lens."])
        m = self.free_min()
        out.append(["Space", m > MATCH_MIN, f"{m / 60:.0f} hours left" if m > MATCH_MIN else f"Only {m:.0f} min left. Delete old matches below."])
        t = max((int(f.read_text()) / 1000 for f in Path("/sys/class/thermal").glob("thermal_zone*/temp") if f.read_text().strip().isdigit()), default=None)
        if t is not None:
            out.append(["Heat", t < 82, "" if t < 82 else f"{t:.0f} °C: put the camera in the shade."])
        if self.want_live:
            net = self._internet()
            out.append(["Internet", net, "" if net else "Not connected. The match is recorded anyway."])
            if not KEY.exists() and not self.a.test_url:
                out.append(["YouTube", False, "Add your stream key below."])
        return out

    def state(self):
        s = self.live.status()
        r = self.live.rig
        return dict(space=round(self.free_min()), saving=self.saving, recording=self.on, seconds=round(time.time() - self.t0) if self.on else 0, live=self.want_live, key=KEY.exists(), pitch=r.pitch.tolist() if r.pitch is not None else None,
                    checks=self.checks(), whole=[v / lc.PANO for v in lc.WHOLE], **{k: v for k, v in s.items() if k not in ("seconds", "on")})

    def set_pitch(self, pts):
        """Corners tapped on the whole-pitch picture (0..1). Detections outside them are ignored."""
        x0, y0, w, h = (v / lc.PANO for v in lc.WHOLE)
        p = [[x0 + float(x) * w, float(np.arctan(y0 + float(y) * h))] for x, y in pts] if pts else None
        if p is not None and len(p) != 4:
            return False, "Tap the four corners"
        cal = json.loads(self.cal_file.read_text())
        cal.pop("pitch", None)
        if p:
            cal["pitch"] = p
        self.cal_file.write_text(json.dumps(cal, indent=1) + "\n")
        self.live.rig.pitch = np.float32(p) if p else None
        return True, "Pitch marked" if p else "Marks removed"


def handler(match):
    class H(make_handler(SimpleNamespace(s=SimpleNamespace(out=match.a.out), session=None))):
        def do_GET(self):
            p, _, q = self.path.partition("?")
            if p == "/":
                return self.send(200, (HERE / "static" / "live.html").read_bytes(), "text/html; charset=utf-8")
            if p == "/api/live":
                return self.send(200, match.state())
            if p in ("/view.jpg", "/whole.jpg"):
                j = match.live.jpeg(p == "/whole.jpg")
                return self.send(200, j, "image/jpeg") if j else self.send(503, {"error": "starting"})
            if p == "/view.mjpg":
                return self.stream()
            if p == "/api/matches":
                return self.send(200, [dict(name=d.name, files=[dict(name=f.name, mb=round(f.stat().st_size / 1e6)) for f in sorted(d.glob("*.mkv"))])
                                       for d in sorted(match.a.out.glob("20*"), reverse=True) if d.is_dir() and not (match.on and d == match.dir)])
            m = re.fullmatch(r"/files/([\w.-]+)/([\w.-]+)", p)
            if m and ".." not in p:
                return self.send_file(match.a.out / m[1] / m[2], "dl=1" in q)
            self.send(404, {"error": "not found"})

        def stream(self):
            self.send_response(200)
            self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=frame")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            end = time.time() + 300
            try:
                while time.time() < end:
                    j = match.live.jpeg(width=800)
                    if j:
                        self.wfile.write(b"--frame\r\nContent-Type: image/jpeg\r\nContent-Length: %d\r\n\r\n" % len(j) + j + b"\r\n")
                    time.sleep(.1)
            except (BrokenPipeError, ConnectionResetError):
                pass

        def do_POST(self):
            if self.headers.get("X-Hauk") != "1":        # other web pages cannot send this header, so they cannot press our buttons
                return self.send(403, {"ok": False, "message": "Not allowed"})
            n = int(self.headers.get("Content-Length") or 0)
            try:
                d = json.loads(self.rfile.read(n)) if 0 < n < 5000 else {}
            except ValueError:
                return self.send(400, {"ok": False, "message": "Bad request"})
            p, f = self.path, match.live.follow
            if p == "/api/start":
                ok, msg = match.start()
            elif p == "/api/stop":
                ok, msg = match.stop()
            elif p == "/api/view":
                match.live.wide_on = d.get("view") == "whole"
                f.manual = None
                ok, msg = True, ""
            elif p == "/api/steer":
                f.manual, ok, msg = (float(np.clip(d.get("yaw", 0), -1.5, 1.5)), match.live.now[0] + 8), True, ""
                match.live.wide_on = False
            elif p == "/api/live":
                match.want_live, ok, msg = bool(d.get("on")), True, "Changes when the next match starts" if match.on else ""
            elif p == "/api/key":
                k = str(d.get("key", "")).strip()
                ok = bool(re.fullmatch(r"[A-Za-z0-9-]{12,60}", k)) or not k
                msg = "Saved on the camera" if ok and k else "Removed" if ok else "That does not look like a YouTube stream key"
                if ok and k:
                    KEY.parent.mkdir(mode=0o700, exist_ok=True)
                    with os.fdopen(os.open(KEY, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as h:
                        h.write(k)
                elif ok:
                    KEY.unlink(missing_ok=True)
            elif p == "/api/delete":
                name = str(d.get("name", ""))
                box = match.a.out / name
                ok = bool(re.fullmatch(r"20[\d_-]{17,20}", name)) and box.is_dir() and not (match.on and box == match.dir)
                if ok:
                    shutil.rmtree(box)
                msg = "Deleted" if ok else "Not found"
            elif p == "/api/pitch":
                ok, msg = match.set_pitch(d.get("points"))
            else:
                return self.send(404, {"ok": False, "message": "Not found"})
            self.send(200 if ok else 409, {"ok": ok, "message": msg})
    return H


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cal", required=True, help="rig file from rigstitch.py calibrate")
    ap.add_argument("--left"); ap.add_argument("--right")
    ap.add_argument("--files", nargs=2, metavar=("LEFT", "RIGHT")); ap.add_argument("--start", type=float, default=0); ap.add_argument("--shift", type=float, default=0)
    ap.add_argument("--ball"); ap.add_argument("--players"); ap.add_argument("--looks", type=int, default=3); ap.add_argument("--squares", type=int, default=2)
    ap.add_argument("--mic", help="ALSA name of the microphone, e.g. hw:1"); ap.add_argument("--out", type=Path, default=Path.home() / "matches"); ap.add_argument("--port", type=int, default=8080)
    ap.add_argument("--test-url", help="send live to this address instead of YouTube (tests)")
    a = ap.parse_args()
    if not a.files and not (a.left and a.right):
        ap.error("give --left and --right, or --files")
    m = Match(a)
    srv = ThreadingHTTPServer(("0.0.0.0", a.port), handler(m))
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    print(f"Hauk Cam ready on port {a.port}", flush=True)
    try:
        srv.serve_forever()
    finally:
        m.on = False
        m.live.finish()


if __name__ == "__main__":
    main()
