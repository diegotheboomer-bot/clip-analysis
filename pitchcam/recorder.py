"""Hauk Cam recorder: two cameras, recorded together, crash-safe.

Each camera writes raw H.264 (cam0.h264, cam1.h264) plus a timestamp file
(cam0_pts.txt). Raw H.264 stays playable up to the last frame written even if
power is cut, so a dead power bank never loses the match. After a clean stop
the files are wrapped into .mp4 (no re-encode).

Sync: each camera's first frame sensor timestamp (same system clock for both
cameras) is saved in session.json, so the stitcher can line the two videos up.
"""

import io
import json
import os
import shutil
import re
import subprocess
import threading
import time
from datetime import datetime
from pathlib import Path


# Recording quality presets (per camera). High uses the sensor's full-width binned mode as is (about 20% more
# detail than 1080p, ~16 GB per 90-min match for both cameras) but the Pi 5 encodes in software and may not keep up
# with two streams: if dropped frames show on the phone page, switch to Standard (1080p, ~11 GB per match).
QUALITY = {"high": (2304, 1296, 12_000_000), "standard": (1920, 1080, 8_000_000)}


class Settings:
    def __init__(self, **kw):
        self.quality = kw.get("quality") or "high"
        w, h, b = QUALITY.get(self.quality, QUALITY["high"])
        self.width = kw.get("width") or w
        self.height = kw.get("height") or h
        self.fps = kw.get("fps", 30)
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
    volts = max_ma = None
    try:
        # Pi 5 only: the voltage arriving on the USB-C socket. Below ~4.8 V the Pi starts to brown out.
        o = subprocess.run(["vcgencmd", "pmic_read_adc", "EXT5V_V"], capture_output=True, text=True, timeout=2).stdout
        volts = round(float(re.search(r"=([\d.]+)V", o).group(1)), 2)
    except Exception:
        pass
    try:
        # What the supply told the Pi it can give (3000 = 3 A, 5000 = the official 5 A supply).
        max_ma = int.from_bytes(open("/proc/device-tree/chosen/power/max_current", "rb").read()[:4], "big")
    except Exception:
        pass
    return {
        "volts": volts, "max_ma": max_ma,
        "undervoltage_now": bool(v & 0x1),
        "throttled_now": bool(v & 0x4),
        "undervoltage_since_boot": bool(v & 0x10000),
    }


# Cameras switch off after this long with no recording and no live view (heat and power on a battery).
CAM_IDLE_S = 20
# While recording, one row of health data (heat, power, CPU, storage, frames) goes into health.csv this often.
# Written straight to disk each time, so after a dead battery the last row shows how long it lasted.
HEALTH_LOG_S = 10
HEALTH_COLS = ["time", "elapsed_s", "temp_c", "volts", "supply_max_ma", "undervoltage_now", "throttled_now",
               "cpu_mhz", "load_1min", "free_gb", "frames", "dropped_pct"]


def read_cpu_mhz():
    try:
        with open("/sys/devices/system/cpu/cpu0/cpufreq/scaling_cur_freq") as f:
            return int(f.read()) // 1000
    except OSError:
        return None


# ---------- camera backends ----------

class PiBackend:
    """Real cameras via Picamera2 (Raspberry Pi OS)."""

    def __init__(self, s: Settings):
        from picamera2 import Picamera2
        from picamera2.encoders import H264Encoder  # libx264 on Pi 5 (no hardware encoder)

        self._Encoder = H264Encoder
        self.s = s
        # One lock for everything that starts, stops or sets up the cameras: the live view and a quality change
        # touching a camera at the same moment left it stuck ('Camera in Running state trying configure()').
        self._power = threading.RLock()
        self.errors = {}   # camera index -> last error text (None = fine)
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
        with self._power:
            for i, cam in enumerate(self.cams):
                try:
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
                except Exception as e:
                    self.errors[i] = str(e)
                    print(f"camera {i} setup failed:", repr(e), flush=True)
            self.last_use = time.time()
            self.wake()

    def wake(self):
        """Cameras on (they sleep when nothing needs them: no recording, no live view).
        Locked: the two live-view streams call this at the same moment."""
        self.last_use = time.time()
        with self._power:
            for i, cam in enumerate(self.cams):
                if not cam.started:
                    try:
                        cam.start()
                        self.errors[i] = None
                    except Exception as e:
                        self.errors[i] = str(e)   # shown on that camera's tile in the phone page
                        print(f"camera {i} failed to start:", repr(e), flush=True)
                        continue
                    try:
                        # Focus fixed at infinity: the pitch is far away and autofocus would hunt on players.
                        cam.set_controls({"AfMode": 0, "LensPosition": 0.0})
                    except Exception:
                        pass

    def sleep(self):
        """Cameras off while idle: less heat and power. Waking takes about a second."""
        with self._power:
            if time.time() - self.last_use < 5:
                return   # something used them just now (a stream between frames)
            for cam in self.cams:
                if cam.started:
                    cam.stop()

    @property
    def count(self):
        return len(self.cams)

    def start(self, folder: Path):
        from picamera2.outputs import FileOutput

        self.wake()
        if not all(c.started for c in self.cams):
            self.reconfigure()   # a camera got stuck: set both up again once before giving up
        bad = [i for i, c in enumerate(self.cams) if not c.started]
        if bad:
            names = {1: "LEFT", 0: "RIGHT"} if len(self.cams) == 2 else {}
            raise RuntimeError(" + ".join(names.get(i, f"CAM {i + 1}") for i in bad) + " camera not working: check its cable, then restart")

        self.encoders = []
        for i, cam in enumerate(self.cams):
            enc = self._Encoder(bitrate=self.s.bitrate, framerate=self.s.fps, iperiod=self.s.fps)
            out = FileOutput(str(folder / f"cam{i}.h264"), pts=str(folder / f"cam{i}_pts.txt"))
            cam.start_encoder(enc, out)
            self.encoders.append(enc)

    def first_timestamps_us(self):
        """Sensor timestamp (µs, system clock) of each camera's first recorded frame."""
        return [getattr(e, "firsttimestamp", None) for e in self.encoders]

    def stop(self):
        for cam, enc in zip(self.cams, self.encoders):
            try:
                cam.stop_encoder(enc)
            except Exception as e:
                print("stop_encoder failed:", e)
        self.encoders = []

    def preview(self, i):
        from PIL import Image

        self.wake()

        try:
            arr = self.cams[i].capture_array("lores")
            self.errors[i] = None
        except Exception as e:
            self.errors[i] = str(e)
            raise  # YUV420 planar: Y rows then U, V
        h, w = arr.shape[0] * 2 // 3, arr.shape[1]
        y = Image.fromarray(arr[:h])
        uv = arr[h:].reshape(2, h // 2, w // 2)
        u = Image.fromarray(uv[0]).resize((w, h))
        v = Image.fromarray(uv[1]).resize((w, h))
        buf = io.BytesIO()
        Image.merge("YCbCr", (y, u, v)).convert("RGB").save(buf, "JPEG", quality=70)
        return buf.getvalue()

    def frame_rgb(self, i):
        """Small preview frame (640x360, same field of view as the recording) as an RGB array, for the stitched view."""
        import numpy as np
        from PIL import Image

        self.wake()
        try:
            arr = self.cams[i].capture_array("lores")
            self.errors[i] = None
        except Exception as e:
            self.errors[i] = str(e)
            raise
        h, w = arr.shape[0] * 2 // 3, arr.shape[1]   # YUV420 planar: Y rows then U, V (same conversion as preview())
        uv = arr[h:].reshape(2, h // 2, w // 2)
        u = Image.fromarray(uv[0]).resize((w, h))
        v = Image.fromarray(uv[1]).resize((w, h))
        return np.asarray(Image.merge("YCbCr", (Image.fromarray(arr[:h]), u, v)).convert("RGB"))

    def close(self):
        for cam in self.cams:
            cam.close()


class SimBackend:
    """Fake cameras (ffmpeg test pattern) so everything can be tested without a Pi."""

    def reconfigure(self):
        pass  # the test pattern doesn't care about size

    last_use = 0.0

    def wake(self):
        self.last_use = time.time()

    def sleep(self):
        pass

    def __init__(self, s: Settings):
        self.s = s
        self.count = 2
        self.procs = []
        self.t0 = None

    def start(self, folder: Path):
        self.t0 = time.time()
        self.procs = []
        for i in range(self.count):
            src = f"testsrc2=size=640x360:rate={self.s.fps}"
            p = subprocess.Popen(
                ["ffmpeg", "-loglevel", "error", "-re", "-f", "lavfi", "-i", src,
                 "-c:v", "libx264", "-preset", "ultrafast", "-g", str(self.s.fps), "-f", "h264", str(folder / f"cam{i}.h264")],
                stdin=subprocess.PIPE,
            )
            self.procs.append(p)
        # Simulated pts files so frame counting works the same way as on the Pi.
        self._pts_thread = threading.Thread(target=self._write_pts, args=(folder,), daemon=True)
        self._pts_running = True
        self._pts_thread.start()

    def _write_pts(self, folder):
        files = [open(folder / f"cam{i}_pts.txt", "w") for i in range(self.count)]
        for f in files:
            f.write("# timecode format v2\n")
        n = 0
        while self._pts_running:
            for f in files:
                f.write(f"{n * 1000 // self.s.fps}.000\n")
                f.flush()
            n += 1
            time.sleep(1 / self.s.fps)
        for f in files:
            f.close()

    def first_timestamps_us(self):
        return [int(self.t0 * 1e6)] * self.count

    def stop(self):
        self._pts_running = False
        for p in self.procs:
            try:
                p.communicate(b"q", timeout=10)  # ffmpeg quits cleanly on 'q'
            except Exception:
                p.kill()
        self.procs = []

    def preview(self, i):
        from PIL import Image, ImageDraw

        img = Image.new("RGB", (640, 360), (20, 90 + 40 * i, 40))
        d = ImageDraw.Draw(img)
        d.text((20, 20), f"SIM CAM {i}  {time.strftime('%H:%M:%S')}", fill="white")
        buf = io.BytesIO()
        img.save(buf, "JPEG")
        return buf.getvalue()

    def frame_rgb(self, i):
        import numpy as np
        from PIL import Image, ImageDraw

        img = Image.new("RGB", (640, 360), (20, 90 + 40 * i, 40))
        d = ImageDraw.Draw(img)
        for x in range(0, 640, 40):   # a grid so the stitch is visible in simulate mode
            d.line([(x, 0), (x, 359)], fill=(70, 140, 70))
        d.text((20, 20), f"SIM CAM {i}  {time.strftime('%H:%M:%S')}", fill="white")
        return np.asarray(img)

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
        self._recover_unfinished()
        threading.Thread(target=self._monitor, daemon=True).start()

    # --- stitched live view ---

    def pano_ready(self):
        """True when the stitched live view can run: two cameras and the rig calibration present."""
        if self.cam.count != 2:
            return False
        try:
            import rigstitch
        except ImportError:
            return False
        return rigstitch.DEFAULT_CAL.exists()

    def pano_jpeg(self):
        """Both preview frames joined with the fixed rig stitch (camera 1 = left view, camera 0 = right)."""
        import rigstitch
        from PIL import Image

        left, right = self.cam.frame_rgb(1), self.cam.frame_rgb(0)
        h, w = left.shape[:2]
        st = getattr(self, "_stitcher", None)
        if st is None or st.in_size != (w, h):
            st = rigstitch.Stitcher(rigstitch.load(), w, h)   # lookup tables built once (~0.1 s)
            st.in_size = (w, h)
            self._stitcher = st
        buf = io.BytesIO()
        Image.fromarray(st.stitch(left, right)).save(buf, "JPEG", quality=75)
        return buf.getvalue()

    # --- start / stop ---

    def start(self):
        with self.lock:
            if self.session:
                return False, "Already recording"
            problem = self._safety_problem()
            if problem:
                return False, problem
            name = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
            self.folder = self.s.out / name
            self.folder.mkdir()
            self._frames = {i: (0, 0) for i in range(self.cam.count)}
            try:
                self.cam.start(self.folder)
            except Exception as e:
                print("start failed:", repr(e), flush=True)
                shutil.rmtree(self.folder, ignore_errors=True)
                self.folder = None
                return False, str(e)
            self.session = {
                "name": name,
                "state": "recording",
                "started": time.time(),
                "cameras": self.cam.count,
                "width": self.s.width, "height": self.s.height, "fps": self.s.fps, "bitrate": self.s.bitrate,
            }
            self._save()
            # Encoders set their first timestamp when the first frame arrives.
            threading.Thread(target=self._grab_first_timestamps, daemon=True).start()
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
            self.cam.stop()
            sess, folder = self.session, self.folder
            sess["state"] = "stopped"
            sess["stopped"] = time.time()
            sess["stop_reason"] = reason
            sess["frames"] = [self._count_frames(i) for i in range(self.cam.count)]
            self._save()
            self.session = None
            self.last_stop_reason = reason
        os.sync()
        threading.Thread(target=self._finalise, args=(folder,), daemon=True).start()
        return True, reason

    def _grab_first_timestamps(self):
        for _ in range(50):
            time.sleep(0.1)
            ts = self.cam.first_timestamps_us()
            if all(ts):
                with self.lock:
                    if self.session:
                        self.session["first_frame_us"] = ts
                        self.session["offset_ms"] = [(t - ts[0]) / 1000 for t in ts]
                        self._save()
                return

    def _save(self):
        tmp = self.folder / "session.json.tmp"
        tmp.write_text(json.dumps(self.session or {}, indent=2))
        os.replace(tmp, self.folder / "session.json")  # atomic: never a half-written file

    # --- finalising (raw h264 -> mp4, no re-encode) ---

    def _finalise(self, folder: Path):
        self._finalising += 1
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
            meta["state"] = "done"
            (folder / "session.json").write_text(json.dumps(meta, indent=2))
            os.sync()
        finally:
            self._finalising -= 1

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
                    raws = list(sj.parent.glob("cam*.h264"))
                    meta["stopped"] = max((f.stat().st_mtime for f in raws), default=meta.get("started"))
                    meta["state"] = "stopped"
                    sj.write_text(json.dumps(meta, indent=2))
                threading.Thread(target=self._finalise, args=(sj.parent,), daemon=True).start()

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

    def _safety_problem(self):
        t = read_temp()
        if t is not None and t >= self.s.max_temp:
            return f"Too hot ({t:.0f}°C)"
        free = shutil.disk_usage(self.s.out).free / 1e9
        if free < self.s.min_free_gb:
            return f"Storage almost full ({free:.1f} GB left)"
        return None

    def _monitor(self):
        while True:
            try:
                problem = self._safety_problem()
                if problem and self.session:
                    print("SAFETY STOP:", problem)
                    self.stop("Safety stop: " + problem)
                self.health = {"temp": read_temp(), "power": read_throttled(), "updated": time.time()}
                if self.session and time.time() - getattr(self, "_last_log", 0) >= HEALTH_LOG_S:
                    self._last_log = time.time()
                    self._log_health()
                if not self.session and time.time() - self.cam.last_use > CAM_IDLE_S:
                    self.cam.sleep()
            except Exception as e:
                print("monitor error:", e)
            time.sleep(2)

    def _log_health(self):
        """Append one row to <recording>/health.csv and keep a running summary in session.json."""
        st, folder = self.status(), self.folder
        if not st["recording"] or folder is None:
            return
        pw = st.get("power") or {}
        row = [time.strftime("%H:%M:%S"), st.get("elapsed"), st.get("temp"), pw.get("volts"), pw.get("max_ma"),
               int(bool(pw.get("undervoltage_now"))), int(bool(pw.get("throttled_now"))), read_cpu_mhz(),
               round(os.getloadavg()[0], 2), st.get("free_gb"),
               "/".join(map(str, st.get("frames") or [])), "/".join(map(str, st.get("dropped_pct") or []))]
        path = folder / "health.csv"
        new = not path.exists()
        with open(path, "a") as f:
            if new:
                f.write(",".join(HEALTH_COLS) + "\n")
            f.write(",".join("" if v is None else str(v) for v in row) + "\n")
            f.flush()
            os.fsync(f.fileno())
        with self.lock:
            if not self.session:
                return
            h = self.session.setdefault("health", {"max_temp": None, "min_volts": None, "power_dips": 0, "throttled": 0,
                                                   "max_dropped_pct": 0})
            t, v = st.get("temp"), pw.get("volts")
            if t is not None:
                h["max_temp"] = max(t, h["max_temp"] or t)
            if v is not None:
                h["min_volts"] = min(v, h["min_volts"] or v)
            h["power_dips"] += int(bool(pw.get("undervoltage_now")))
            h["throttled"] += int(bool(pw.get("throttled_now")))
            h["max_dropped_pct"] = max([h["max_dropped_pct"]] + list(st.get("dropped_pct") or []))
            self._save()

    # --- status for the phone page ---

    def status(self):
        du = shutil.disk_usage(self.s.out)
        rate = self.cam.count * self.s.bitrate / 8  # bytes per second while recording
        st = {
            "recording": bool(self.session),
            "quality": self.s.quality, "size": f"{self.s.width}x{self.s.height}", "fps": self.s.fps,
            "cameras": self.cam.count,
            "pano": self.pano_ready(),
            "cam_errors": {str(k): v for k, v in getattr(self.cam, "errors", {}).items() if v},
            "temp": self.health.get("temp"),
            "warn_temp": self.s.warn_temp,
            "max_temp": self.s.max_temp,
            "power": self.health.get("power"),
            "free_gb": round(du.free / 1e9, 1),
            "minutes_left": int(max(0, du.free - self.s.min_free_gb * 1e9) / rate / 60),
            "last_stop_reason": self.last_stop_reason,
            "finalising": self._finalising > 0,
        }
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

    def delete(self, name):
        """Deletes one finished recording folder. Never the one recording or still being saved."""
        if not re.fullmatch(r"[\w.-]+", name or ""):
            return False, "Bad name"
        folder = self.s.out / name
        if folder.parent != self.s.out or not (folder / "session.json").is_file():
            return False, "No such recording"
        with self.lock:
            if self.folder is not None and folder == self.folder and self.session:
                return False, "Stop the recording first"
            try:
                state = json.loads((folder / "session.json").read_text()).get("state")
            except Exception:
                state = None
            if state in ("recording", "stopped"):
                return False, "Still saving, try again in a moment"
            shutil.rmtree(folder, ignore_errors=True)
        return (False, "Could not delete") if folder.exists() else (True, "Deleted")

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
                          "stop_reason": meta.get("stop_reason"), "files": files, "health": meta.get("health"),
                          "log": (sj.parent / "health.csv").exists()})
        return items
