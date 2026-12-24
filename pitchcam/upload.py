"""Sends finished matches to the club's website by itself. liveserver.py starts it.

A match is first packed: the follow cam pieces become one match.mp4 that every phone can play (copied, not re-encoded, so nothing is
lost). Then it is sent in 16 MB pieces. What has arrived is written down after every piece, so a power cut, a lost Wi-Fi or switching the
camera off costs one piece at most: it goes on next time there is internet. It waits while a match is being recorded, because the live
stream needs the internet more. Nothing is ever deleted from the camera here. Only the follow cam is sent, never the two wide recordings.

The address and the camera's own code are in ~/.hauk/cloud.json (set on the phone page). The other end is cloud/worker.js.
"""
import http.client
import json
import os
import re
import subprocess
import threading
import time
from pathlib import Path
from urllib.parse import urlsplit

CLOUD = Path.home() / ".hauk" / "cloud.json"         # only on the camera, never in a reply or a log
PIECE = 16 << 20                                     # the store wants equal pieces of 5 MB or more; the free plan takes 100 MB at most
WAIT = (5, 15, 60, 300)                              # seconds before trying again


def write(path, data, mode=0o644):
    """All or nothing: after a power cut the file is the old one or the new one, never half."""
    tmp = path.with_name("." + path.name + ".new")
    with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, mode), "w") as f:
        f.write(json.dumps(data))
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def read(path):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return {}


def seconds(f):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)], capture_output=True, text=True)
    try:
        return float(r.stdout)
    except ValueError:
        return 0.0


def length(f):
    """Seconds of picture in a recording. A power cut leaves a file whose header does not know, or is wrong, so look at the last pictures."""
    for where in (["-read_intervals", "999999%"], []):
        r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "packet=pts_time", "-of", "csv=p=0", *where, str(f)], capture_output=True, text=True)
        t = [float(x) for x in re.findall(r"^[\d.]+", r.stdout, re.M)]
        if t:
            return max(t)
    return 0.0


def pack(box):
    """follow.mkv, part2/follow.mkv ... -> match.mp4. The pieces go only after the new file is checked."""
    done, tmp, names = box / "match.mp4", box / ".match.new.mp4", box / ".pieces.txt"
    if done.exists():
        return True
    parts = {f: length(f) for f in [box / "follow.mkv"] + sorted(box.glob("part*/follow.mkv"), key=lambda f: int(f.parent.name[4:])) if f.exists()}
    parts = {f: t for f, t in parts.items() if t > 0}
    if not parts:
        return False
    names.write_text("".join(f"file '{f.relative_to(box)}'\nduration {t + 1 / 30:.3f}\n" for f, t in parts.items()))
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(names), "-map", "0:v", "-map", "0:a?", "-c", "copy",
                        "-movflags", "+faststart", str(tmp)], capture_output=True, text=True)
    want, got = sum(parts.values()), seconds(tmp)
    if r.returncode or got < want - 1 - len(parts):
        tmp.unlink(missing_ok=True)
        raise RuntimeError(f"packing failed: {got:.0f} of {want:.0f} s. {r.stderr.strip()[-200:]}")
    with open(tmp, "rb") as f:
        os.fsync(f.fileno())
    os.replace(tmp, done)
    for f in parts:
        f.unlink()
    names.unlink()
    return True


class Gone(Exception):
    """The website no longer knows this upload."""


class Uploader(threading.Thread):
    """busy() -> True while recording. status() is for the phone page."""

    def __init__(self, out, busy, cloud=CLOUD, wait=WAIT):
        super().__init__(daemon=True)
        self.out, self.busy, self.cloud, self.wait = out, busy, cloud, wait
        self.kick, self.now, self.err, self.fails = threading.Event(), None, "", 0
        self.lock = threading.Lock()                 # held while a folder is being packed or read, so it cannot be deleted under us

    def set_cloud(self, link):
        """One line to paste, made by the website: https://address/#code"""
        if not link:
            self.cloud.unlink(missing_ok=True)
            return True, "Removed"
        u = urlsplit(link.strip())
        local = u.hostname in ("127.0.0.1", "localhost")
        if (u.scheme != "https" and not (u.scheme == "http" and local)) or not u.hostname or not re.fullmatch(r"[\w-]{20,100}", u.fragment):
            return False, "That is not a camera link. Copy the whole line."
        self.cloud.parent.mkdir(mode=0o700, exist_ok=True)
        write(self.cloud, {"url": f"{u.scheme}://{u.netloc}", "code": u.fragment}, 0o600)
        self.fails, self.err = 0, ""
        self.kick.set()
        return True, "Saved on the camera"

    def ask(self, method, path, body=b"", timeout=60):
        c = read(self.cloud)
        u = urlsplit(c["url"])
        con = (http.client.HTTPSConnection if u.scheme == "https" else http.client.HTTPConnection)(u.netloc, timeout=timeout)
        try:
            con.request(method, path, body, {"Authorization": "Bearer " + c["code"], "Content-Length": str(len(body)), "User-Agent": "camera"})
            r = con.getresponse()
            text = r.read(1 << 20)
            if r.status in (404, 410):
                raise Gone
            if r.status in (401, 403):
                raise RuntimeError("The website does not know this camera. Paste the camera link again.")
            if r.status != 200:
                raise RuntimeError(f"The website answered {r.status}")
            return json.loads(text)
        finally:
            con.close()

    def matches(self):
        busy = self.busy()
        return [d for d in sorted(self.out.glob("20*")) if d.is_dir() and d != busy]

    def send(self, box):
        """True when the whole match is on the website. Returns False when a match starts: it goes on afterwards."""
        note, film = box / "upload.json", box / "match.mp4"
        s = read(note)
        size = film.stat().st_size
        if s.get("done"):
            return True
        if s.get("size") != size or not s.get("upload"):
            s = {"size": size, "seconds": round(seconds(film)), "parts": {}}
            s.update(self.ask("POST", "/cam/new", json.dumps({"name": box.name, "size": size, "seconds": s["seconds"]}).encode()))
            write(note, s)
        base, n = f"/cam/{s['id']}/{s['upload']}", -(-size // PIECE)
        try:
            with open(film, "rb") as f:
                for i in range(1, n + 1):
                    if str(i) in s["parts"]:
                        continue
                    if self.busy():
                        return False
                    self.now = (box.name, round(100 * (i - 1) / n))
                    f.seek((i - 1) * PIECE)
                    s["parts"][str(i)] = self.ask("PUT", f"{base}/{i}", f.read(PIECE), 180)["etag"]
                    write(note, s)
                    self.fails, self.err = 0, ""
            r = self.ask("POST", f"{base}/done", json.dumps({"parts": [{"partNumber": i, "etag": s["parts"][str(i)]} for i in range(1, n + 1)]}).encode())
            if r.get("size") != size:
                raise Gone
        except Gone:                                 # too old or not complete on the other side: start this match again
            note.unlink(missing_ok=True)
            raise RuntimeError("The website lost this match. Sending it again.")
        write(note, {"done": True, "id": s["id"], "size": size})
        return True

    def round(self):
        """One go over all matches, oldest first. True when nothing is left to do."""
        left = False
        for box in self.matches():
            if self.busy():
                return False
            try:
                with self.lock:
                    if not box.exists() or not pack(box):
                        continue
            except (RuntimeError, OSError) as e:     # one broken match must not hold up the others
                self.err, left = str(e), True
                continue
            if self.cloud.exists() and not read(box / "upload.json").get("done"):
                self.send(box)
        return not left

    def run(self):
        while True:
            try:
                ok = self.busy() or self.round()
                self.fails = 0 if ok else self.fails + 1
            except (OSError, http.client.HTTPException, ValueError, KeyError, RuntimeError) as e:
                self.fails += 1
                self.err = str(e) if isinstance(e, RuntimeError) else "No internet. It goes on by itself."
            self.now = None
            self.kick.wait(self.wait[min(self.fails, len(self.wait)) - 1] if self.fails else self.wait[-1])
            self.kick.clear()

    def status(self):
        return dict(website=self.cloud.exists(), sending=self.now and self.now[0], percent=self.now and self.now[1], problem=self.err)
