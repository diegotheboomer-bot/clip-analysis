"""Sends finished matches to the club's website by itself. liveserver.py starts it.

A match is first packed: the follow cam pieces become one match.mp4 that every phone can play (copied, not re-encoded, so nothing is
lost). That one stays on the camera. The website gets a copy of half the size (WEB_MBIT), sent in 16 MB pieces. What has arrived is written down after every piece, so a power cut, a lost Wi-Fi or switching the
camera off costs one piece at most: it goes on next time there is internet. It waits while a match is being recorded, because the live
stream needs the internet more. The club's website only ever gets the follow cam.

A club can choose to keep its matches on YouTube instead. Then a match that was live from start to end is not sent at all, only its time. One
with a gap in it still goes to the website, so nothing is lost.

When there is no room left for the next match, the oldest matches that have arrived are removed from the camera, the full view first.
A match that has not arrived anywhere is never removed.

The full view (both cameras) can go to a second store that is only ours, to train the software on. That is off until somebody switches it on
on the phone page, which they may only do when the club agreed. It is sent after all the follow cams, never over a phone's hotspot, and made
smaller first by the board's video chip: about 6 GB for a full match instead of 36. No website or club code can open that store.

The address and the camera's own code are in ~/.hauk/cloud.json (set on the phone page). The other end is cloud/worker.js.
"""
import http.client
import json
import os
import re
import secrets
import shutil
import subprocess
import threading
import time
from pathlib import Path
from urllib.parse import urlsplit

CLOUD = Path.home() / ".hauk" / "cloud.json"         # only on the camera, never in a reply or a log
PIECE = 16 << 20                                     # the store wants equal pieces of 5 MB or more; the free plan takes 100 MB at most
WEB_MBIT = 3                                         # follow cam on the website, 1080p, H.264 because every browser plays it. Measured: docs/COSTS.md
FULL_MBIT = 4                                        # per camera, H.265. The shirt numbers were read from 6 Mbit/s for both together. Check on the first real match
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
    write(box / "live.json", {"whole": was_live(box)})
    os.replace(tmp, done)
    for f in parts:
        f.unlink()
    names.unlink()
    return True


def smaller(src, out, stop, mbit, codec, extra):
    """The same film with fewer bits, by the board's video chip when there is one. False when stop() says so."""
    have = subprocess.run(["ffmpeg", "-hide_banner", "-encoders"], capture_output=True, text=True).stdout
    chip = f"{codec}_rkmpp" in have and os.path.exists("/dev/mpp_service")
    enc = ["-c:v", f"{codec}_rkmpp"] if chip else ["-c:v", "libx264", "-preset", "veryfast"]
    p = subprocess.Popen(["nice", "-n", "15", "ffmpeg", "-v", "error", "-y", *extra[0], "-i", str(src), "-map", "0:v", *enc,
                          "-b:v", f"{mbit}M", "-maxrate", f"{2 * mbit}M", "-bufsize", f"{4 * mbit}M", "-g", "60", *extra[1], str(out)],
                         stdin=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    while True:
        try:
            err = p.communicate(timeout=1)[1]
            break
        except subprocess.TimeoutExpired:
            if stop():
                p.kill()
                p.communicate()
                return False
    if p.returncode or length(out) < length(src) - 2:
        raise RuntimeError(f"making the film smaller failed. {err.strip()[-200:]}")
    return True


WEB = "h264", ([], ["-map", "0:a?", "-c:a", "copy", "-movflags", "+faststart", "-f", "mp4"])
FULL = "hevc", (["-copyts"], ["-fps_mode", "passthrough", "-f", "matroska"])     # same picture times: the two cameras are paired by them


def was_live(box):
    """True when YouTube got the whole match. A power cut leaves a piece without live.json: then we do not know, so no."""
    d = [read(f.with_name("live.json")) for f in [box / "follow.mkv", *box.glob("part*/follow.mkv")] if f.exists()]
    return bool(d) and all("pictures" in x for x in d) and sum(x["not_live"] for x in d) <= .01 * sum(x["pictures"] for x in d) > 0


def hotspot():
    """True when the internet comes from a phone: 6 GB would eat somebody's mobile data."""
    try:
        r = subprocess.run(["nmcli", "-g", "GENERAL.METERED", "device", "show"], capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        return False
    return any(l.startswith("yes") for l in r.stdout.splitlines())


class Gone(Exception):
    """The website no longer knows this upload."""


class Unwanted(Exception):
    """The club deleted this match: do not send its full view."""


class Uploader(threading.Thread):
    """busy() -> True while recording. status() is for the phone page."""

    def __init__(self, out, busy, cloud=CLOUD, wait=WAIT, room=lambda: True):
        super().__init__(daemon=True)
        self.out, self.busy, self.cloud, self.wait, self.room = out, busy, cloud, wait, room      # room() -> True when the next match fits
        self.kick, self.now, self.full, self.err, self.fails = threading.Event(), None, None, "", 0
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
        old = read(self.cloud)                       # another website: somebody has to agree to the full view again
        same = old.get("url") == f"{u.scheme}://{u.netloc}"
        write(self.cloud, {"url": f"{u.scheme}://{u.netloc}", "code": u.fragment, "camera": old.get("camera") or secrets.token_hex(4), "full": same and bool(old.get("full"))}, 0o600)
        self.fails, self.err = 0, ""
        self.kick.set()
        return True, "Saved on the camera"

    def set_full(self, on):
        c = read(self.cloud)
        if not c:
            return False, "Connect the club website first"
        c["full"], c["camera"] = bool(on), c.get("camera") or secrets.token_hex(4)
        write(self.cloud, c, 0o600)
        self.kick.set()
        return True, "The full view is sent to Hauk after each match" if on else "The full view stays on the camera"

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
            if r.status == 409:
                raise Unwanted
            if r.status != 200:
                raise RuntimeError(f"The website answered {r.status}")
            return json.loads(text)
        finally:
            con.close()

    def matches(self):
        busy = self.busy()
        return [d for d in sorted(self.out.glob("20*")) if d.is_dir() and d != busy]

    def send(self, film, note, root, about):
        """True when the whole file is there. Returns False when a match starts: it goes on afterwards."""
        s = read(note)
        size = film.stat().st_size
        if s.get("done"):
            return True
        if s.get("size") != size or not s.get("upload"):
            s = {"size": size, "seconds": round(seconds(film)), "parts": {}}
            s.update(self.ask("POST", f"/{root}/new", json.dumps({**about, "camera": read(self.cloud).get("camera", ""), "size": size, "seconds": s["seconds"]}).encode()))
            write(note, s)
        base, n = f"/{root}/{s['id']}/{s['upload']}", -(-size // PIECE)
        try:
            with open(film, "rb") as f:
                for i in range(1, n + 1):
                    if str(i) in s["parts"]:
                        continue
                    if self.busy():
                        return False
                    if root == "cam":
                        self.now = (about["name"], round(100 * (i - 1) / n))
                    f.seek((i - 1) * PIECE)
                    s["parts"][str(i)] = self.ask("PUT", f"{base}/{i}", f.read(PIECE), 180)["etag"]
                    write(note, s)
                    self.fails, self.err = 0, ""
            r = self.ask("POST", f"{base}/done", json.dumps({"parts": [{"partNumber": i, "etag": s["parts"][str(i)]} for i in range(1, n + 1)]}).encode())
            if r.get("size") != size:
                raise Gone
            if root == "cam":
                pic = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(s["seconds"] // 4), "-i", str(film), "-frames:v", "1", "-vf", "scale=960:-2", "-q:v", "6", "-f", "mjpeg", "-"],
                                     capture_output=True).stdout
                if pic:
                    self.ask("PUT", f"/cam/{s['id']}/still/1", pic)
        except Gone:                                 # too old or not complete on the other side: start this match again
            note.unlink(missing_ok=True)
            raise RuntimeError("The website lost this match. Sending it again.")
        write(note, {"done": True, "id": s["id"], "size": size})
        return True

    def send_web(self, box):
        """The follow cam for the website: made once, sent, then the copy goes. match.mp4 stays."""
        web, half = box / "web.mp4", box / ".web.new"
        if read(box / "live.json").get("whole") and not (box / "upload.json").exists():
            about = {"name": box.name, "seconds": round(seconds(box / "match.mp4")), "camera": read(self.cloud).get("camera", ""), "start": time.mktime(time.strptime(box.name, "%Y-%m-%d_%H-%M-%S"))}
            if self.ask("POST", "/cam/live", json.dumps(about).encode()).get("skip"):
                write(box / "upload.json", {"done": True, "youtube": True})
                return True
        if not web.exists():
            if not smaller(box / "match.mp4", half, self.busy, WEB_MBIT, *WEB):
                return False
            os.replace(half, web)
        if self.send(web, box / "upload.json", "cam", {"name": box.name}):
            web.unlink()
            return True
        return False

    def send_full(self, box):
        """Both cameras of one match, recording by recording, with the file that says how the two pictures fit together."""
        note, work = box / "full.json", box / ".full"
        s = read(note) or {"sent": []}
        if s.get("done"):
            return True
        files = sorted(f for f in box.rglob("*") if re.fullmatch(r"(left|right)_\d+\.mkv|rig\.json", f.name) and work not in f.parents)
        try:
            for k, f in enumerate(files):
                name = str(f.relative_to(box)).replace("/", "-")
                if name in s["sent"]:
                    continue
                if self.busy() or hotspot() or not read(self.cloud).get("full"):
                    return False
                self.full = (box.name, round(100 * k / len(files)))
                small = f
                if f.suffix == ".mkv":
                    if length(f) <= 0:               # cut off by a power cut before anything was in it
                        continue
                    work.mkdir(exist_ok=True)
                    small = work / name
                    if not small.exists():           # finished files only: a half made one has another name
                        half = work / "half"
                        if not smaller(f, half, self.busy, FULL_MBIT, *FULL):
                            return False
                        os.replace(half, small)
                if not self.send(small, work / (name + ".json") if f.suffix == ".mkv" else box / ".rig.sent.json", "full", {"name": box.name, "file": name}):
                    return False
                s["sent"].append(name)
                write(note, s)
                (box / ".rig.sent.json").unlink(missing_ok=True)
                if f.suffix == ".mkv":
                    small.unlink()
                    (work / (name + ".json")).unlink()
        except Unwanted:
            s["deleted"] = True
        s["done"] = True
        write(note, s)
        if work.exists():
            shutil.rmtree(work)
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
                try:
                    if not self.send_web(box):
                        return False                 # a match has started
                except FileNotFoundError:            # deleted on the phone while we were at it
                    if box.exists():
                        raise
                except RuntimeError as e:            # a broken film must not hold up the others; a website that says no stops us
                    if "making the film smaller" not in str(e):
                        raise
                    if box.exists():
                        self.err, left = str(e), True
        self.now = None
        for box in self.matches():                   # every follow cam is on the website: now the full views
            if self.busy() or not read(self.cloud).get("full"):
                break
            if read(box / "upload.json").get("done") and not read(box / "full.json").get("done"):
                with self.lock:
                    there = box.exists()
                try:
                    if there:
                        self.send_full(box)
                except FileNotFoundError:            # deleted on the phone while we were at it
                    if box.exists():
                        raise
                except RuntimeError as e:
                    if box.exists():
                        self.err, left = str(e), True
        self.tidy()
        return not left

    def tidy(self):
        """Makes room for the next match. Only takes what has arrived somewhere else."""
        def arrived(box):
            return self.cloud.exists() and read(box / "upload.json").get("done") and (read(box / "full.json").get("done") or not read(self.cloud).get("full"))

        for whole in (False, True):                  # first the big full views, then, if that is not enough, the follow cams too
            for box in self.matches():
                if self.busy() or self.room():
                    return
                with self.lock:
                    if arrived(box):
                        if whole:
                            shutil.rmtree(box)
                        else:
                            for f in [f for f in box.rglob("*.mkv") if re.fullmatch(r"(left|right)_\d+\.mkv", f.name)]:
                                f.unlink()

    def run(self):
        while True:
            try:
                ok = self.busy() or self.round()
                self.fails = 0 if ok else self.fails + 1
            except (OSError, http.client.HTTPException, ValueError, KeyError, RuntimeError) as e:
                self.fails += 1
                self.err = str(e) if isinstance(e, RuntimeError) else "No internet. It goes on by itself."
            self.now = self.full = None
            self.kick.wait(self.wait[min(self.fails, len(self.wait)) - 1] if self.fails else self.wait[-1])
            self.kick.clear()

    def status(self):
        return dict(website=self.cloud.exists(), sending=self.now and self.now[0], percent=self.now and self.now[1], problem=self.err,
                    full=bool(read(self.cloud).get("full")), full_percent=self.full and self.full[1])
