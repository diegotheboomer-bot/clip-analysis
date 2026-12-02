"""Dual-camera fragmented MP4 recorder with sensor timestamp sidecars."""

from match_details import validate

import io
import json
import os
import re
import shutil
import subprocess
import threading
import time
from datetime import datetime
from pathlib import Path


# Recording quality presets (per camera). High uses the sensor's full-width binned mode as is (about 20% more
# detail than 1080p, ~16 GB per 90-min match for both cameras) but the Pi 5 encodes in software and may not keep up
# with two streams: if dropped frames show on the phone page, switch to Standard (1080p, ~11 GB per match).
QUALITY = {"high": (2304, 1296, 12_000_000), "standard": (1920, 1080, 8_000_000)}


FRAGMENTS = ["-movflags", "+frag_keyframe+empty_moov+default_base_moof", "-flush_packets", "1", "-f", "mp4"]


class Settings:
    def __init__(self, **kw):
        self.quality = kw.get("quality") or "high"
        w, h, b = QUALITY.get(self.quality, QUALITY["high"])
        self.width = kw.get("width") or w
        self.height = kw.get("height") or h
        self.fps = kw.get("fps", 25)
        self.bitrate = kw.get("bitrate") or b  # per camera
        self.out = Path(kw.get("out", Path.home() / "recordings"))
        self.warn_temp = kw.get("warn_temp", 75.0)
        self.max_temp = kw.get("max_temp", 82.0)  # Pi slows its CPU from ~80°C, hard limit 85°C
        self.min_free_gb = kw.get("min_free_gb", 1.0)


# ---------- system readings ----------

def read_temp():
    fake = os.environ.get("PITCHCAM_FAKE_TEMP")  # testing only: a number, or a file holding one
    if fake:
        return float(Path(fake).read_text() if os.path.isfile(fake) else fake)
    try:
        with open("/sys/class/thermal/thermal_zone0/temp") as f:
            return int(f.read().strip()) / 1000
    except OSError:
        return None


def read_throttled():
    """Decode `vcgencmd get_throttled`. None when not on a Pi."""
    try:
        out = subprocess.run(["vcgencmd", "get_throttled"], capture_output=True, text=True, timeout=2).stdout
        v = int(out.strip().split("=")[1], 16)
    except Exception:
        return None
    return {
        "undervoltage_now": bool(v & 0x1),
        "throttled_now": bool(v & 0x4),
        "undervoltage_since_boot": bool(v & 0x10000),
    }


# ---------- camera backends ----------

class PiBackend:
    """Real cameras via Picamera2 (Raspberry Pi OS)."""

    def __init__(self, s: Settings):
        from picamera2 import Picamera2
        from picamera2.encoders import H264Encoder  # libx264 on Pi 5 (no hardware encoder)

        self._Encoder = H264Encoder
        self.s = s
        n = len(Picamera2.global_camera_info())
        if n == 0:
            raise RuntimeError("No cameras found. Check the ribbon cables.")
        self.cams = [Picamera2(i) for i in range(min(n, 2))]
        self.reconfigure()
        self.encoders = []

    def reconfigure(self):
        """(Re)apply size and frame rate from the settings. Only while not recording."""
        s = self.s
        frame_us = int(1_000_000 / s.fps)
        for cam in self.cams:
            if cam.started:
                cam.stop()
            kwargs = dict(
                main={"size": (s.width, s.height), "format": "YUV420"},
                lores={"size": (640, 360), "format": "YUV420"},
                controls={"FrameDurationLimits": (frame_us, frame_us)},
            )
            try:
                # Camera Module 3 full-width binned mode, so the wide lens keeps its whole field of view.
                cam.configure(cam.create_video_configuration(sensor={"output_size": (2304, 1296), "bit_depth": 10}, **kwargs))
            except Exception:
                cam.configure(cam.create_video_configuration(**kwargs))
            cam.start()
            try:
                # Focus fixed at infinity: the pitch is far away and autofocus would hunt on players.
                cam.set_controls({"AfMode": 0, "LensPosition": 0.0})
            except Exception:
                pass

    @property
    def count(self):
        return len(self.cams)

    def start(self, folder: Path):
        from picamera2.outputs import FileOutput

        self.encoders = []
        self.muxers = []
        try:
            for i, cam in enumerate(self.cams):
                enc = self._Encoder(bitrate=self.s.bitrate, framerate=self.s.fps, iperiod=self.s.fps)
                mux = subprocess.Popen(
                    ["ffmpeg", "-loglevel", "error", "-f", "h264", "-r", str(self.s.fps),
                     "-i", "pipe:0", "-c", "copy", *FRAGMENTS, str(folder / f"cam{i}.mp4")],
                    stdin=subprocess.PIPE)
                self.muxers.append(mux)
                out = FileOutput(mux.stdin, pts=str(folder / f"cam{i}_pts.txt"))
                cam.start_encoder(enc, out)
                self.encoders.append(enc)
        except Exception:
            self.stop()
            raise

    def first_timestamps_us(self):
        """Sensor timestamp (µs, system clock) of each camera's first recorded frame."""
        return [getattr(e, "firsttimestamp", None) for e in self.encoders]

    def stop(self):
        for cam, enc in zip(self.cams, self.encoders):
            try:
                cam.stop_encoder(enc)
            except Exception as e:
                print("stop_encoder failed:", e)
        for mux in self.muxers:
            mux.stdin.close()
        failed = any([mux.wait() != 0 for mux in self.muxers])
        self.muxers = []
        if failed:
            raise OSError("Fragment writer failed; inspect the saved fragments")
        self.encoders = []

    def preview(self, i):
        from PIL import Image

        arr = self.cams[i].capture_array("lores")  # YUV420 planar: Y rows then U, V
        h, w = arr.shape[0] * 2 // 3, arr.shape[1]
        y = Image.fromarray(arr[:h])
        uv = arr[h:].reshape(2, h // 2, w // 2)
        u = Image.fromarray(uv[0]).resize((w, h))
        v = Image.fromarray(uv[1]).resize((w, h))
        buf = io.BytesIO()
        Image.merge("YCbCr", (y, u, v)).convert("RGB").save(buf, "JPEG", quality=70)
        return buf.getvalue()

    def close(self):
        for cam in self.cams:
            cam.close()


class SimBackend:
    """Fake cameras (ffmpeg test pattern) so everything can be tested without a Pi."""

    def reconfigure(self):
        pass  # the test pattern doesn't care about size

    def __init__(self, s: Settings):
        self.s = s
        self.count = 2
        self.procs = []
        self.t0 = None

    def start(self, folder: Path):
        self.t0 = time.time()
        self.procs = []
        self.writers = []
        for i in range(self.count):
            filters = []
            if i == 1 and getattr(self, "drop", None):
                first, count = self.drop
                filters.append(f"select='not(between(n,{first},{first + count - 1}))'")
            filters.append("showinfo")
            proc = subprocess.Popen(
                ["ffmpeg", "-hide_banner", "-nostats", "-re", "-f", "lavfi", "-i",
                 f"testsrc2=size=640x360:rate={self.s.fps}", "-vf", ",".join(filters),
                 "-fps_mode", "passthrough", "-c:v", "libx264", "-threads", "1", "-preset", "ultrafast",
                 "-g", str(self.s.fps), *FRAGMENTS, str(folder / f"cam{i}.mp4")],
                stdin=subprocess.PIPE, stderr=subprocess.PIPE)
            self.procs.append(proc)
            writer = threading.Thread(target=self._write_pts, args=(folder, i, proc))
            writer.start()
            self.writers.append(writer)

    def _write_pts(self, folder, i, proc):
        with (folder / f"cam{i}_pts.txt").open("w", buffering=1) as out, proc.stderr:
            out.write("# timecode format v2\n")
            for line in proc.stderr:
                stamp = re.search(rb"\bn:\s*\d+\s+pts:\s*(\d+)", line)
                if stamp:
                    out.write(f"{int(stamp[1]) * 1000 / self.s.fps:.3f}\n")

    def first_timestamps_us(self):
        return [int(self.t0 * 1e6)] * self.count

    def stop(self):
        for proc in self.procs:
            if proc.poll() is None:
                proc.stdin.write(b"q")
                proc.stdin.flush()
        for proc in self.procs:
            proc.wait()
            proc.stdin.close()
        for thread in getattr(self, "writers", []):
            thread.join()
        failed = any(p.returncode for p in self.procs)
        self.procs = []
        if failed:
            raise OSError("Simulated recording failed")

    def preview(self, i):
        from PIL import Image, ImageDraw

        img = Image.new("RGB", (640, 360), (20, 90 + 40 * i, 40))
        d = ImageDraw.Draw(img)
        d.text((20, 20), f"SIM CAM {i}  {time.strftime('%H:%M:%S')}", fill="white")
        buf = io.BytesIO()
        img.save(buf, "JPEG")
        return buf.getvalue()

    def close(self):
        self.stop()


# ---------- recorder ----------

class Recorder:
    def __init__(self, s: Settings, simulate=False):
        self.s = s
        self.s.out.mkdir(parents=True, exist_ok=True)
        saved = self.s.out / "quality.json"   # the phone page's choice survives a reboot
        if getattr(s, "from_page", True) and saved.exists():
            try:
                q = json.loads(saved.read_text()).get("quality")
                if q in QUALITY:
                    s.quality = q; s.width, s.height, s.bitrate = QUALITY[q]
            except Exception:
                pass
        self.cam = SimBackend(s) if simulate else PiBackend(s)
        self.lock = threading.Lock()
        self.session = None  # dict while recording
        self.folder = None
        self.last_stop_reason = None
        self.health = {}
        self._frames = {}  # camera -> (bytes read in pts file, frame count)
        self._finalising = 0
        self.finished = threading.Condition(self.lock)
        self.shutting_down = False
        self.simulate = simulate
        self._recover_unfinished()
        self.monitor_stop = threading.Event()
        self.monitor = threading.Thread(target=self._monitor, daemon=True)
        self.monitor.start()

    # --- start / stop ---

    def start(self, details=None):
        with self.lock:
            if self.shutting_down:
                return False, "Shutting down"
            if self.session:
                return False, "Already recording"
            problem = self._safety_problem()
            if problem:
                return False, problem
            name = datetime.now().strftime("%Y-%m-%d_%H-%M-%S-%f")
            self.folder = self.s.out / name
            self.folder.mkdir()
            self._frames = {i: (0, 0) for i in range(self.cam.count)}
            self.cam.start(self.folder)
            self.session = {
                "match": validate(details or {}),
                "name": name,
                "state": "recording",
                "started": time.time(),
                "cameras": self.cam.count,
                "width": self.s.width, "height": self.s.height, "fps": self.s.fps, "bitrate": self.s.bitrate,
            }
            self._save()
            # Encoders set their first timestamp when the first frame arrives.
            threading.Thread(target=self._grab_first_timestamps, args=(self.folder,), daemon=True).start()
            self.last_stop_reason = None
            return True, name

    def set_quality(self, q):
        if q not in QUALITY:
            return False, "Unknown quality"
        with self.lock:
            if self.session:
                return False, "Stop recording first"
            self.s.quality = q
            self.s.width, self.s.height, self.s.bitrate = QUALITY[q]
            self.cam.reconfigure()
            tmp = self.s.out / "quality.json.tmp"
            tmp.write_text(json.dumps({"quality": q}))
            os.replace(tmp, self.s.out / "quality.json")
        return True, q

    def stop(self, reason="Stopped by user"):
        with self.lock:
            if not self.session:
                return False, "Not recording"
            failed = False
            try:
                self.cam.stop()
            except OSError as exc:
                reason = str(exc)
                failed = True
            sess, folder = self.session, self.folder
            sess["state"] = "incomplete" if failed else "stopped"
            sess["stopped"] = time.time()
            sess["stop_reason"] = reason
            sess["frames"] = [self._count_frames(i) for i in range(self.cam.count)]
            self._save()
            self.session = None
            self.last_stop_reason = reason
            self.queue_finalise(folder)
        return True, reason

    def _grab_first_timestamps(self, folder):
        for _ in range(50):
            time.sleep(0.1)
            with self.lock:
                if not self.session or self.folder != folder:
                    return
                ts = self.cam.first_timestamps_us()
                if len(ts) == self.cam.count and all(t is not None for t in ts):
                    self.session["first_frame_us"] = ts
                    self.session["offset_ms"] = [(t - ts[0]) / 1000 for t in ts]
                    self._save()
                    return

    def _save(self):
        tmp = self.folder / "session.json.tmp"
        tmp.write_text(json.dumps(self.session or {}, indent=2))
        os.replace(tmp, self.folder / "session.json")  # atomic: never a half-written file

    # --- finalising (raw h264 -> mp4, no re-encode) ---

    def queue_finalise(self, folder):
        # Caller holds the lock, so shutdown cannot observe a stopped, unregistered session.
        self._finalising += 1
        threading.Thread(target=self._finalise, args=(folder,), daemon=True).start()

    def prepare_shutdown(self):
        with self.lock:
            self.shutting_down = True
        self.monitor_stop.set()
        self.monitor.join()
        self.stop("Stopped for shutdown")
        with self.finished:
            self.finished.wait_for(lambda: self._finalising == 0)

    def _finalise(self, folder: Path):
        try:
            meta = json.loads((folder / "session.json").read_text())
            for raw in sorted(folder.glob("cam*.h264")):
                mp4 = raw.with_suffix(".mp4")
                r = subprocess.run(
                    ["ffmpeg", "-y", "-loglevel", "error", "-fflags", "+genpts", "-r", str(meta.get("fps", 25)),
                     "-i", str(raw), "-c", "copy", "-movflags", "+faststart", str(mp4)],
                    capture_output=True, text=True,
                )
                if r.returncode == 0 and mp4.stat().st_size > 0:
                    raw.unlink()  # mp4 holds the same frames; pts file is kept for sync
                else:
                    print("mux failed, keeping raw file:", r.stderr[-300:])
            if meta["state"] != "incomplete":
                meta["state"] = "incomplete" if list(folder.glob("cam*.h264")) else "done"
            tmp = folder / "session.json.tmp"
            tmp.write_text(json.dumps(meta, indent=2))
            tmp.replace(folder / "session.json")
            os.sync()
        finally:
            with self.finished:
                self._finalising -= 1
                self.finished.notify_all()

    def _recover_unfinished(self):
        """After a power cut: wrap any recording that never got stopped."""
        for sj in self.s.out.glob("*/session.json"):
            try:
                meta = json.loads(sj.read_text())
            except Exception:
                continue
            if meta.get("state") in ("recording", "stopped"):
                if meta["state"] == "recording":
                    meta["stop_reason"] = "Power lost — recovered on next boot"
                    raws = [*sj.parent.glob("cam*.h264"), *sj.parent.glob("cam*.mp4")]
                    meta["stopped"] = max((f.stat().st_mtime for f in raws), default=meta.get("started"))
                    meta["state"] = "stopped" if list(sj.parent.glob("cam*.h264")) else "incomplete"
                    tmp = sj.with_suffix(".tmp")
                    tmp.write_text(json.dumps(meta, indent=2))
                    tmp.replace(sj)
                with self.lock:
                    self.queue_finalise(sj.parent)

    # --- frame counting from the pts files (only reads new bytes each time) ---

    def _count_frames(self, i):
        p = self.folder / f"cam{i}_pts.txt"
        pos, n = self._frames.get(i, (0, 0))
        try:
            with open(p, "rb") as f:
                f.seek(pos)
                chunk = f.read()
        except OSError:
            return n
        done = chunk.rfind(b"\n") + 1  # only count complete lines
        n += sum(1 for line in chunk[:done].splitlines() if line and not line.startswith(b"#"))
        self._frames[i] = (pos + done, n)
        return n

    # --- safety monitor ---

    def reserve_bytes(self):
        # Two monitor intervals plus a final GOP per camera; muxing is in place.
        return self.s.min_free_gb * 1e9 + 5 * self.cam.count * self.s.bitrate / 8

    def _safety_problem(self):
        t = read_temp()
        if t is not None and t >= self.s.max_temp:
            return f"Too hot ({t:.0f}°C)"
        free = shutil.disk_usage(self.s.out).free / 1e9
        if free * 1e9 < self.reserve_bytes():
            return f"Storage almost full ({free:.1f} GB left)"
        return None

    def _monitor(self):
        while not self.monitor_stop.is_set():
            try:
                problem = self._safety_problem()
                if problem and self.session:
                    print("SAFETY STOP:", problem)
                    self.stop("Safety stop: " + problem)
                self.health = {"temp": read_temp(), "power": read_throttled(), "updated": time.time()}
            except Exception as e:
                print("monitor error:", e)
            self.monitor_stop.wait(2)

    # --- status for the phone page ---

    def status(self):
        du = shutil.disk_usage(self.s.out)
        rate = self.cam.count * self.s.bitrate / 8  # bytes per second while recording
        st = {
            "recording": bool(self.session),
            "quality": self.s.quality, "size": f"{self.s.width}x{self.s.height}",
            "cameras": self.cam.count,
            "temp": self.health.get("temp"),
            "warn_temp": self.s.warn_temp,
            "max_temp": self.s.max_temp,
            "power": self.health.get("power"),
            "free_gb": round(du.free / 1e9, 1),
            "minutes_left": int(max(0, du.free - self.reserve_bytes()) / rate / 60),
            "last_stop_reason": self.last_stop_reason,
            "finalising": self._finalising > 0,
        }
        uploads = []
        for path in self.s.out.glob("*/.upload.json"):
            try:
                progress = json.loads(path.read_text())
                uploads.append({"session":path.parent.name,"status":progress.get("status"),
                                "verified":sum(bool(v.get("verified")) for v in progress.get("files",{}).values()),
                                "files":len(progress.get("files",{}))})
            except (OSError,ValueError):
                continue
        st["uploads"] = uploads
        with self.lock:
            if self.session:
                elapsed = time.time() - self.session["started"]
                frames = [self._count_frames(i) for i in range(self.cam.count)]
                expected = elapsed * self.s.fps
                st.update(
                    name=self.session["name"],
                    elapsed=int(elapsed),
                    frames=frames,
                    # Allow ~1 s of start-up before judging drops.
                    dropped_pct=[round(max(0, 100 * (1 - f / (expected - self.s.fps))), 1) if expected > 2 * self.s.fps else 0 for f in frames],
                    offset_ms=self.session.get("offset_ms"),
                )
        return st

    def recordings(self):
        items = []
        for sj in sorted(self.s.out.glob("*/session.json"), reverse=True):
            try:
                meta = json.loads(sj.read_text())
            except Exception:
                continue
            files = [{"name": f.name, "mb": round(f.stat().st_size / 1e6, 1)}
                     for f in sorted(sj.parent.iterdir()) if f.suffix in (".mp4", ".h264")]
            dur = (meta.get("stopped") or time.time()) - meta.get("started", time.time())
            items.append({"name": sj.parent.name, "state": meta.get("state"), "seconds": int(dur),
                          "stop_reason": meta.get("stop_reason"), "files": files})
        return items
