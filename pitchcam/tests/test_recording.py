"""Integration with real ffmpeg processes and the recorder's simulated cameras."""
import json
import os
import subprocess
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from recorder import Recorder, Settings
from stitch import frame_pairs, read_pts, reader, selected_frames


class RecorderTest(unittest.TestCase):
    def test_drop_and_shutdown(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(os.environ.get("HAUK_SIM_OUT", tmp))
            rec = Recorder(Settings(out=root, min_free_gb=.01), simulate=True)
            rec.cam.drop = (25, 30)
            self.assertTrue(rec.start()[0])
            while rec._count_frames(0) < 90:
                time.sleep(.1)
                self.assertLess(time.time() - rec.session["started"], 12)
            folder = rec.folder
            gate = threading.Event()
            entered = threading.Event()
            finalise = rec._finalise
            def delayed(path):
                entered.set()
                gate.wait(5)
                finalise(path)
            rec._finalise = delayed
            rec.stop()
            self.assertTrue(entered.wait(2))
            shutdown = threading.Thread(target=rec.prepare_shutdown)
            shutdown.start()
            time.sleep(.03)
            self.assertTrue(shutdown.is_alive())
            self.assertFalse(rec.start()[0])
            gate.set()
            shutdown.join(10)
            self.assertFalse(shutdown.is_alive())
            tracks = []
            for cam in range(2):
                video = folder / f"cam{cam}.mp4"
                pts = read_pts(video)
                meta = subprocess.check_output(["ffprobe", "-v", "error", "-count_frames",
                    "-select_streams", "v:0", "-show_entries", "stream=nb_read_frames",
                    "-of", "csv=p=0", str(video)])
                self.assertEqual(int(meta), len(pts))
                self.assertIn(b"moof", video.read_bytes())
                tracks.append(pts)
            left, right = tracks
            self.assertAlmostEqual(right[25] - right[24], 31 / 25)
            pairs = frame_pairs(left, right, 0, 25)
            post = [(i,j) for i,j in pairs if i >= 55]
            self.assertGreater(len(post), 25)
            error = max(abs(left[i]-right[j]) for i,j in post)
            self.assertLessEqual(error, 1/25)
            streams = [selected_frames(reader(str(folder / f"cam{k}.mp4"), 0, 640, 360),
                       [p[k] for p in pairs]) for k in range(2)]
            for i,(a,b) in enumerate(zip(*streams)):
                if i >= 55:
                    self.assertLess(abs(a.astype(float)-b).mean(), 4)
            self.assertEqual(i+1, len(pairs))
            print(f"{folder}: {len(left)}/{len(right)} frames, {len(post)} post-gap pairs, max {error*1000:.2f} ms")
            self.assertEqual(json.loads((folder/"session.json").read_text())["state"], "done")
            with patch("recorder.shutil.disk_usage") as disk:
                disk.return_value.free = rec.reserve_bytes()-1
                self.assertIn("Storage", rec._safety_problem())

    def test_interrupted_fragment(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Settings(out=Path(tmp), min_free_gb=.01)
            rec = Recorder(cfg, simulate=True)
            self.assertTrue(rec.start()[0])
            video = rec.folder / "cam0.mp4"
            deadline = time.monotonic() + 10
            while not video.exists() or video.read_bytes().count(b"moof") < 2:
                self.assertLess(time.monotonic(), deadline)
                time.sleep(.1)
            rec.monitor_stop.set()
            rec.monitor.join()
            for proc in rec.cam.procs:
                proc.kill()
                proc.wait()
                proc.stdin.close()
            for writer in rec.cam.writers:
                writer.join()
            before = video.read_bytes()
            rebooted = Recorder(cfg, simulate=True)
            rebooted.prepare_shutdown()
            self.assertEqual(video.read_bytes(), before)
            subprocess.run(["ffmpeg","-v","error","-i",str(video),"-frames:v","5","-f","null","-"],check=True)
            self.assertEqual(json.loads((rec.folder/"session.json").read_text())["state"], "incomplete")
