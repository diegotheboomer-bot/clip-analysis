"""The phone page and buttons for the new camera (live stitch and follow cam). The Raspberry Pi rig keeps using server.py.

    python3 liveserver.py --cal rig_new.json --left /dev/video11 --right /dev/video20 --ball ball.rknn --players player.rknn
    python3 liveserver.py --cal rig.json --files LEFT.mp4 RIGHT.mp4        test it anywhere with a recording

Start always records. It also goes live when a YouTube key is saved and "Live" is on. The club website can start and stop a live match too
(remote.py). Apart from that only Stop, the button on the camera, too much heat
or an empty battery end a recording. If the power fails or this program dies in the middle of a match, the same match goes on by itself.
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
from box import HOT, LOW, Box
from remote import NOTE, Remote
from server import make_handler
from upload import Uploader, read

HERE = Path(__file__).parent
KEY = Path.home() / ".hauk" / "stream.key"           # only on the camera, never in a reply or a log
YOUTUBE = "rtmps://a.rtmps.youtube.com:443/live2/"
MATCH_MIN = 150                                      # recording time a match day needs
RESUME_H = 3                                         # a match that was cut off longer ago than this is over
MB_PER_S, MB_FOLLOW = (2 * lc.FULL_MBIT + 6) / 8, 6 / 8        # both cameras and the follow cam; the follow cam alone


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
        self.net, self.saving, self.box, self.beat = (0, False), False, None, (0.0, time.time())
        self.mark = a.out / ".recording"                 # names the match that is being recorded, so it can go on after a power cut
        a.out.mkdir(parents=True, exist_ok=True)
        self.up = Uploader(a.out, lambda: self.dir if self.on or self.saving else None, room=lambda: self.free_min() > MATCH_MIN)
        if not self._resume():
            self._run()
        self.up.start()

    def _resume(self):
        try:
            d = self.a.out / self.mark.read_text().strip()
            t0 = time.mktime(time.strptime(d.name, "%Y-%m-%d_%H-%M-%S"))
        except (OSError, ValueError):
            return False
        last = max((f.stat().st_mtime for f in d.rglob("*.mkv")), default=0)
        if not d.is_dir() or not 0 <= time.time() - max(t0, last) < RESUME_H * 3600 or self.free_min() < 5:
            self.mark.unlink(missing_ok=True)
            return False
        self.dir, self.on, self.t0 = d, True, t0
        try:
            self._run(self._part(), self._url())
        except Exception as e:                           # cameras not awake yet: _keep tries again every second
            self._run()
            self.live.halt, self.live.err = True, str(e)
        threading.Thread(target=self._keep, daemon=True).start()
        print(f"going on with {d.name}", flush=True)
        return True

    def _part(self):
        n = 2
        while (self.dir / f"part{n}").exists():
            n += 1
        p = self.dir / f"part{n}"
        p.mkdir()
        return p

    def _run(self, folder=None, url=None):
        cal = json.loads(self.cal_file.read_text())
        a = self.a
        if folder and not a.files:
            (folder / "rig.json").write_text(json.dumps(cal))   # how the two pictures of this match fit together
        src = Paced(a.files, a.start, a.shift) if a.files else lc.GstSource(a.left, a.right, record=folder)
        self.live = lc.Live(src, cal, folder and folder / "follow.mkv", url, self.finder, mic=a.mic, looks=a.looks)
        self.live.start()

    def _keep(self):
        """If the picture stops while a match is on, start again in a new part of the same match by itself."""
        wait = 1
        while self.on:
            time.sleep(wait)
            with self.lock:
                if self.on and self.live.halt:
                    self.live.join(5)
                    if self.free_min() < 1:
                        continue
                    part = self._part()
                    try:
                        self._run(part, self._url())
                    except Exception as e:
                        self.live.err = str(e)
                        if not any(part.iterdir()):
                            part.rmdir()
                    wait = min(20, wait * 2)             # a camera that is really dead must not make a thousand pieces
                else:
                    wait = 1

    def _url(self):
        site = read(NOTE).get("key")                     # started from the club website: that match has its own key
        if site:
            return self.a.test_url or YOUTUBE + site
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
            self.mark.write_text(self.dir.name)
            os.sync()                                    # so that it survives a power cut one second from now
        threading.Thread(target=self._keep, daemon=True).start()
        return True, "Recording"

    def stop(self):
        with self.lock:
            if not self.on:
                return True, "Already stopped"
            self.on, self.saving = False, True
            self.mark.unlink(missing_ok=True)
        threading.Thread(target=self._save, daemon=True).start()
        return True, "Saving the match"

    def _save(self):
        with self.lock:
            self.live.finish()
            os.sync()
            self.saving = False
            self.up.kick.set()
            if not (self.box and self.box.leaving):
                self._run()

    def trouble(self):
        """Something a person must look at now, or "". Shown on the phone page and by the light."""
        if self.live.halt and not self.saving:
            return "No picture from the cameras."
        if self.on and self.free_min() < 5:
            return "The memory is almost full."
        b = self.box
        if b and b.heat is not None and b.heat >= HOT:
            return "The camera is very hot. Put it in the shade."
        if b and b.battery is not None and b.battery <= LOW:
            return "The battery is almost empty."
        return ""

    def alive(self):
        """For the system's watchdog: False when pictures stopped without an error, so this program hangs and must be started again."""
        t = self.live.now[0] if self.live.now else -1.0
        if t != self.beat[0] or self.live.halt or self.saving:
            self.beat = (t, time.time())
        return time.time() - self.beat[1] < 30

    def free_min(self):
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
        if self.saving or now is None and not self.live.halt:      # the cameras start again after every match
            out.append(["Cameras", self.saving, "Back in a moment" if self.saving else "Starting. This takes a moment."])
        elif self.live.halt:
            out.append(["Cameras", False, "No picture. Switch the camera off and on again." + (f" ({self.live.err})" if self.live.err else "")])
        else:
            for name, im in (("Left lens", now[1]), ("Right lens", now[2])):
                y = im[:self.live.rig.h:4, ::4]
                sharp, light = float(cv2.Laplacian(y, cv2.CV_32F).var()), float(y.mean())
                out.append([name, light > 22 and sharp > 12, "" if light > 22 and sharp > 12 else "Very dark: is the cap still on?" if light <= 22 else "Looks blurred: wipe the lens."])
        m = self.free_min()
        out.append(["Space", m > MATCH_MIN, f"{m / 60:.0f} hours left" if m > MATCH_MIN else f"Only {m:.0f} min left. Delete old matches below."])
        b = self.box
        if b and b.heat is not None:
            out.append(["Heat", b.heat < HOT, "" if b.heat < HOT else f"{b.heat:.0f} °C: put the camera in the shade."])
        if b and b.battery is not None:
            out.append(["Battery", b.battery > LOW, f"{b.battery} %" if b.battery > LOW else f"Only {b.battery} % left. Charge it first."])
        if b and b.stuck:
            out.append(["Button", False, "The button on the camera has a loose wire. Use this page instead."])
        if self.want_live:
            net = self._internet()
            out.append(["Internet", net, "" if net else "Not connected. The match is recorded anyway."])
            if not KEY.exists() and not self.a.test_url:
                site = self.up.cloud.exists()
                out.append(["YouTube", site, "Press Go live on your website" if site else "Add your stream key below."])
        return out

    def state(self):
        s = self.live.status()
        r = self.live.rig
        return dict(space=round(self.free_min()), saving=self.saving, trouble=self.trouble(), note=self.box.note if self.box else "", leaving=bool(self.box and self.box.leaving), upload=self.up.status(), recording=self.on, seconds=round(time.time() - self.t0) if self.on else 0, live=self.want_live, key=KEY.exists(), pitch=r.pitch.tolist() if r.pitch is not None else None,
                    checks=self.checks(), **{k: v for k, v in s.items() if k not in ("seconds", "on")})

    def set_pitch(self, pts):
        """Corners tapped in the follow picture, as directions (yaw, tilt) in radians. Detections outside them are ignored."""
        p = [[float(np.clip(y, -1.7, 1.7)), float(np.clip(t, -.8, 1.3))] for y, t in pts] if pts else None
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
            if p == "/archivo.woff2":
                return self.send(200, (HERE / "web" / "app" / "archivo.woff2").read_bytes(), "font/woff2")
            if p == "/api/live":
                return self.send(200, match.state())
            if p == "/view.jpg":
                j = match.live.jpeg()
                return self.send(200, j, "image/jpeg") if j else self.send(503, {"error": "starting"})
            if p == "/view.mjpg":
                return self.stream()
            if p == "/api/matches":
                return self.send(200, [dict(name=d.name, sent=bool(read(d / "upload.json").get("done")), youtube=bool(read(d / "upload.json").get("youtube")), files=[dict(name=f.name, mb=round(f.stat().st_size / 1e6)) for f in (d / "match.mp4", d / "follow.mkv") if f.exists()])
                                       for d in sorted(match.a.out.glob("20*"), reverse=True) if d.is_dir() and not ((match.on or match.saving) and d == match.dir)])
            m = re.fullmatch(r"/files/([\w.-]+)/([\w.-]+)", p)
            if m and m[2] in ("match.mp4", "follow.mkv"):    # the follow cam only: nobody gets the two full camera pictures from here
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
            elif p == "/api/steer":
                f.manual, ok, msg = (float(np.clip(d.get("yaw", 0), -1.5, 1.5)), match.live.now[0] + 8), True, ""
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
                ok, msg = bool(re.fullmatch(r"20[\d_-]{17,20}", name)) and box.is_dir() and not ((match.on or match.saving) and box == match.dir), "Not found"
                if ok:
                    ok = match.up.lock.acquire(timeout=1)
                    msg = "Deleted" if ok else "This match is being prepared. Try again in a minute."
                if ok:
                    try:
                        for _ in range(3):               # the full view may be written in it at this moment
                            shutil.rmtree(box, ignore_errors=True)
                        ok = not box.exists()
                        msg = msg if ok else "Could not delete everything. Try again."
                    finally:
                        match.up.lock.release()
            elif p == "/api/cloud":
                ok, msg = match.up.set_cloud(str(d.get("link", "")))
            elif p == "/api/full":
                ok, msg = match.up.set_full(d.get("on") is True)
            elif p == "/api/off":
                match.box.leave("Switched off from the phone")
                ok, msg = True, "Saving, then switching off. When the light is dark, press the button on the camera out."
            elif p == "/api/pitch":
                ok, msg = match.set_pitch(d.get("points"))
            else:
                return self.send(404, {"ok": False, "message": "Not found"})
            self.send(200 if ok else 409, {"ok": ok, "message": msg})
    return H


def heartbeat(match):
    """Tells systemd every few seconds that we are fine (WatchdogSec in setup_live.sh). Silence for a minute: it starts us again."""
    addr = os.environ.get("NOTIFY_SOCKET")
    while addr:
        if match.alive():
            with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as s:
                s.sendto(b"WATCHDOG=1", "\0" + addr[1:] if addr[0] == "@" else addr)
        time.sleep(5)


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
    m.box = Box.for_camera(m)
    m.box.start()
    Remote(m).start()
    threading.Thread(target=heartbeat, args=(m,), daemon=True).start()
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
