"""Hauk Cam recorder: two cameras, recorded together.

Each camera writes fragmented MP4 directly, plus a sensor timestamp file.
Complete fragments can survive an interrupted recording. Keep the original
raw H.264 recovery path for sessions from older software.

Sync: each camera's first frame sensor timestamp (same system clock for both
cameras) is saved in session.json, so the stitcher can line the two videos up.
"""

import contextlib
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


# Write a fragment at each keyframe. Avoid a second full recording on the SD card.
FRAGMENTS = ["-movflags", "+frag_keyframe+empty_moov+default_base_moof",
             "-flush_packets", "1", "-f", "mp4"]


def start_mux(folder, i, fps):
    return subprocess.Popen(
        ["ffmpeg", "-nostdin", "-loglevel", "error", "-f", "h264", "-probesize", "32",
         "-r", str(fps), "-i", "pipe:0", "-c:v", "copy", *FRAGMENTS,
         str(folder / f"cam{i}.mp4")], stdin=subprocess.PIPE)


class Settings:
    def __init__(self, **kw):
        self.quality = kw.get("quality") or "standard"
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
CAM_IDLE_S = 5


# ---------- camera backends ----------

class PiBackend:
    """Real cameras via Picamera2 (Raspberry Pi OS)."""

    def __init__(self, s: Settings):
        from picamera2 import Picamera2
        from picamera2.encoders import H264Encoder  # libx264 on Pi 5 (no hardware encoder)

        self._Encoder = H264Encoder
        self.s = s
        self._power = threading.RLock()
        self.muxers = []
        self.errors = {}   # camera index -> last error text (None = fine)
        n = len(Picamera2.global_camera_info())
        if n == 0:
            raise RuntimeError("No cameras found. Check the ribbon cables.")
        self.cams = [Picamera2(i) for i in range(min(n, 2))]
        self.reconfigure()
        self.encoders = []

    def reconfigure(self):
        """(Re)apply size and frame rate from the settings. Only while not recording."""
        with self._power:
            self._configure_streams()

    def _configure_streams(self):
        s = self.s
        frame_us = int(1_000_000 / s.fps)
        for cam in self.cams:
            if cam.started:
                cam.stop()
            kwargs = dict(
                main={"size": (s.width, s.height), "format": "YUV420"},
                controls={"FrameDurationLimits": (frame_us, frame_us)},
            )
            try:
                # Camera Module 3 full-width binned mode, so the wide lens keeps its whole field of view.
                cam.configure(cam.create_video_configuration(sensor={"output_size": (2304, 1296), "bit_depth": 10}, **kwargs))
            except Exception:
                cam.configure(cam.create_video_configuration(**kwargs))
        self.last_use = time.monotonic()

    def wake(self):
        """Cameras on (they sleep when nothing needs them: no recording, no live view).
        Locked: the two live-view streams call this at the same moment."""
        with self._power:
            self.last_use = time.monotonic()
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
            if time.monotonic() - self.last_use < CAM_IDLE_S or self.encoders:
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
        if not all(cam.started for cam in self.cams):
            raise RuntimeError("Camera failed to wake. Check power and cameras.")
        try:
            for i, cam in enumerate(self.cams):
                enc = self._Encoder(bitrate=self.s.bitrate, framerate=self.s.fps, iperiod=self.s.fps)
                mux = start_mux(folder, i, self.s.fps)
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
        failed = False
        for cam, enc in zip(self.cams, self.encoders):
            try:
                cam.stop_encoder(enc)
            except Exception as e:
                print("stop_encoder failed:", e)
                failed = True
        self.encoders.clear()
        for mux in self.muxers:
            with contextlib.suppress(BrokenPipeError):
                mux.stdin.close()
        for mux in self.muxers:
            if mux.wait() != 0:
                failed = True
        self.muxers.clear()
        return not failed

    def preview(self, i):
        from picamera2 import MappedArray

        # Sample only requested frames. No second ISP stream while recording.
        with self._power:
            self.wake()
            try:
                with self.cams[i].captured_request() as request:
                    with MappedArray(request, "main") as mapped:
                        y, u, v = preview_planes(mapped.array, self.s.width, self.s.height)
                self.errors[i] = None
            except Exception as e:
                self.errors[i] = str(e)
                raise
        return preview_jpeg(y, u, v)

    def close(self):
        for cam in self.cams:
            cam.close()


def preview_planes(arr, width, height):
    # Planar YUV420 has a padded luma stride and two half-stride chroma planes.
    stride = arr.shape[1]
    uv = arr[height:].reshape(2, height // 2, stride // 2)
    step = max(1, (width + 639) // 640)
    return (arr[:height:step, :width:step].copy(),
            uv[0, ::step, :width // 2:step].copy(),
            uv[1, ::step, :width // 2:step].copy())


def preview_jpeg(y, u, v):
    from PIL import Image
    image = Image.fromarray(y)
    planes = (image, Image.fromarray(u).resize(image.size), Image.fromarray(v).resize(image.size))
    buf = io.BytesIO()
    Image.merge("YCbCr", planes).convert("RGB").save(buf, "JPEG", quality=70)
    return buf.getvalue()


class SimBackend:
    """Fake cameras (ffmpeg test pattern) so everything can be tested without a Pi."""

    def reconfigure(self):
        pass  # the test pattern doesn't care about size

    last_use = 0.0

    def wake(self):
        self.last_use = time.monotonic()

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
                 "-c:v", "libx264", "-preset", "ultrafast", "-g", str(self.s.fps), *FRAGMENTS, str(folder / f"cam{i}.mp4")],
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
        failed = False
        if hasattr(self, "_pts_thread"):
            self._pts_thread.join()
        for p in self.procs:
            try:
                p.communicate(b"q", timeout=10)  # ffmpeg quits cleanly on 'q'
            except Exception:
                p.kill()
                p.wait()
            if p.returncode:
                failed = True
        self.procs = []
        return not failed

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
        self.simulate = simulate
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
        self.monitor_stop = threading.Event()
        self._recover_unfinished()
        self.monitor = threading.Thread(target=self._monitor, daemon=True)
        self.monitor.start()

    # --- start / stop ---

    def start(self):
        with self.lock:
            if self.shutting_down or self._finalising:
                return False, "Wait for saving to finish"
            if self.session:
                return False, "Already recording"
            problem = self._safety_problem()
            if problem:
                return False, problem
            name = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
            self.folder = self.s.out / name
            if self.folder.exists():
                name += datetime.now().strftime("_%f")
                self.folder = self.s.out / name
            self.folder.mkdir()
            self._frames = {i: (0, 0) for i in range(self.cam.count)}
            self.session = {
                "name": name,
                "state": "recording", "container": "fragmented_mp4",
                "started": time.time(),
                "cameras": self.cam.count,
                "width": self.s.width, "height": self.s.height, "fps": self.s.fps, "bitrate": self.s.bitrate,
            }
            self._save()
            try:
                self.cam.start(self.folder)
            except Exception as exc:
                self.session["state"] = "incomplete"
                self.session["stop_reason"] = str(exc)
                self.session["stopped"] = time.time()
                self._save()
                self.session = None
                return False, f"Could not start recording: {exc}"
            self.session["started"] = time.time()
            self.started_monotonic = time.monotonic()
            # Encoders set their first timestamp when the first frame arrives.
            threading.Thread(target=self._grab_first_timestamps, args=(self.folder,), daemon=True).start()
            self.last_stop_reason = None
            return True, name

    def set_quality(self, q):
        if q not in QUALITY:
            return False, "Unknown quality"
        with self.lock:
            if self.session or self.shutting_down:
                return False, "Stop recording first"
            self.s.quality = q
            self.s.width, self.s.height, self.s.bitrate = QUALITY[q]
            self.cam.reconfigure()
            tmp = self.s.out / "quality.json.tmp"
            tmp.write_text(json.dumps({"quality": q}))
            os.replace(tmp, self.s.out / "quality.json")
        return True, q

    def stop(self, reason="Stopped by user", expected=None):
        with self.lock:
            if not self.session or (expected is not None and self.session is not expected):
                return False, "Not recording"
            saved = self.cam.stop()
            sess, folder = self.session, self.folder
            if not saved:
                reason = "Recording incomplete. Check saved files."
            sess["state"] = "stopped" if saved else "incomplete"
            sess["stopped"] = time.time()
            sess["stop_reason"] = reason
            sess["frames"] = [self._count_frames(i) for i in range(self.cam.count)]
            try:
                self._save()
            except OSError:
                saved = False
                reason = "Saving failed. Check saved files."
            self.session = None
            self.last_stop_reason = reason
            self.queue_finalise(folder)
            try:
                self.cam.sleep()
            except Exception as exc:
                print("Camera sleep failed:", exc)
        return saved, reason

    def _grab_first_timestamps(self, folder):
        for _ in range(50):
            time.sleep(0.1)
            ts = self.cam.first_timestamps_us()
            if ts and all(ts):
                with self.lock:
                    if self.session and self.folder == folder:
                        self.session["first_frame_us"] = ts
                        self.session["offset_ms"] = [(t - ts[0]) / 1000 for t in ts]
                        self._save()
                return

    def _save(self):
        tmp = self.folder / "session.json.tmp"
        tmp.write_text(json.dumps(self.session or {}, indent=2))
        os.replace(tmp, self.folder / "session.json")  # atomic: never a half-written file

    def queue_finalise(self, folder):
        # Register under the recorder lock before a shutdown can observe idle.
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

    def _finalise(self, folder):
        try:
            path = folder / "session.json"
            meta = json.loads(path.read_text())
            # Older versions recorded raw video. Avoid overwriting a good file
            # with a partial conversion if legacy recovery runs out of space.
            for raw in sorted(folder.glob("cam*.h264")):
                tmp = raw.with_suffix(".saving.mp4")
                result = subprocess.run(
                    ["ffmpeg", "-y", "-loglevel", "error", "-fflags", "+genpts",
                     "-r", str(meta.get("fps", 25)), "-i", str(raw), "-c", "copy", str(tmp)])
                if result.returncode == 0 and tmp.stat().st_size:
                    tmp.replace(raw.with_suffix(".mp4"))
                    raw.unlink()
                else:
                    tmp.unlink(missing_ok=True)
            videos = [folder / f"cam{i}.mp4" for i in range(meta["cameras"])]
            failed = any(not v.exists() or not v.stat().st_size for v in videos)
            if failed or any(folder.glob("cam*.h264")) or meta["state"] != "stopped":
                meta["state"] = "incomplete"
            else:
                meta["state"] = "done"
            tmp = path.with_suffix(".tmp")
            tmp.write_text(json.dumps(meta, indent=2))
            tmp.replace(path)
            os.sync()
            if meta["state"] == "incomplete":
                self.last_stop_reason = "Recording incomplete. Check saved files."
        except Exception as exc:
            self.last_stop_reason = f"Saving failed: {exc}"
        finally:
            with self.finished:
                self._finalising -= 1
                self.finished.notify_all()

    def _recover_unfinished(self):
        for path in self.s.out.glob("*/session.json"):
            try:
                meta = json.loads(path.read_text())
            except (OSError, ValueError):
                continue
            if meta.get("state") not in ("recording", "stopped"):
                continue
            if meta["state"] == "recording":
                fragmented = meta.get("container") == "fragmented_mp4"
                videos = path.parent.glob("cam*.mp4" if fragmented else "cam*.h264")
                meta["stopped"] = max((v.stat().st_mtime for v in videos), default=meta["started"])
                meta["stop_reason"] = "Power interrupted. Check saved video."
                meta["state"] = "incomplete" if fragmented else "stopped"
                tmp = path.with_suffix(".tmp")
                tmp.write_text(json.dumps(meta, indent=2))
                tmp.replace(path)
            with self.lock:
                self.queue_finalise(path.parent)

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
        # Leave room for the monitor interval and the last fragments.
        return self.s.min_free_gb * 1e9 + 5 * self.cam.count * self.s.bitrate / 8

    def _safety_problem(self):
        t = read_temp()
        self.health["temp"] = t
        if t is not None and t >= self.s.max_temp:
            return f"Too hot ({t:.0f}°C)"
        free = shutil.disk_usage(self.s.out).free
        if free < self.reserve_bytes():
            return f"Storage almost full ({free / 1e9:.1f} GB left)"
        return None

    def _monitor(self):
        next_power = last_power = 0
        while not self.monitor_stop.is_set():
            try:
                problem = self._safety_problem()
                with self.lock:
                    current = self.session
                    if current and any(m.poll() is not None for m in getattr(self.cam, "muxers", [])):
                        problem = "Video writer stopped"
                if problem and current:
                    self.stop("Safety stop: " + problem, current)
                now = time.monotonic()
                if now >= next_power or (current and self.started_monotonic > last_power):
                    self.health["power"] = read_throttled()
                    last_power = now
                    next_power = now + (4 if self.session else 15)
                with self.lock:
                    if not self.session and now - self.cam.last_use > CAM_IDLE_S:
                        self.cam.sleep()
            except Exception as e:
                print("monitor error:", e)
            self.monitor_stop.wait(2)

    # --- status for the phone page ---

    def status(self):
        du = shutil.disk_usage(self.s.out)
        rate = self.cam.count * self.s.bitrate / 8  # bytes per second while recording
        st = {
            "quality": self.s.quality, "size": f"{self.s.width}x{self.s.height}", "fps": self.s.fps,
            "cameras": self.cam.count,
            "cam_errors": {str(k): v for k, v in getattr(self.cam, "errors", {}).items() if v},
            "temp": self.health.get("temp"),
            "warn_temp": self.s.warn_temp,
            "max_temp": self.s.max_temp,
            "power": self.health.get("power"),
            "free_gb": round(du.free / 1e9, 1),
            "minutes_left": int(max(0, du.free - self.reserve_bytes()) / rate / 60),
            "last_stop_reason": self.last_stop_reason,
        }
        with self.lock:
            st.update(recording=bool(self.session), finalising=self._finalising > 0)
            if self.session:
                elapsed = time.monotonic() - self.started_monotonic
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
