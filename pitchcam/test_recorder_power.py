"""Run from pitchcam with python3 -m unittest test_recorder_power."""
import contextlib
import io
import json
import subprocess
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from PIL import Image

import recorder


def video_frames(path):
    result = subprocess.check_output([
        'ffprobe', '-v', 'error', '-select_streams', 'v:0', '-count_frames',
        '-show_entries', 'stream=nb_read_frames', '-of', 'csv=p=0', str(path)])
    return int(result)


class RecorderTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def simulate(self):
        rec = recorder.Recorder(recorder.Settings(out=self.root, min_free_gb=0), simulate=True)
        self.addCleanup(rec.prepare_shutdown)
        return rec

    def test_sensor_config_stays_asleep(self):
        backend = recorder.PiBackend.__new__(recorder.PiBackend)
        backend.s = recorder.Settings()
        backend._power = contextlib.nullcontext()
        configs = []
        camera = SimpleNamespace(started=False, configure=configs.append,
                                 create_video_configuration=lambda **kw: kw)
        backend.cams = [camera, camera]
        backend.reconfigure()
        self.assertEqual(len(configs), 2)
        for cfg in configs:
            self.assertNotIn('lores', cfg)
            self.assertEqual(cfg['main']['size'], (1920, 1080))
            self.assertEqual(cfg['controls']['FrameDurationLimits'], (33333, 33333))

    def test_preview_ignores_padding_and_preserves_colour(self):
        import numpy as np
        for w, h in [(1920, 1080), (2304, 1296)]:
            stride = w + 64
            arr = np.zeros((h * 3 // 2, stride), dtype=np.uint8)
            arr[:h, :w] = 76
            uv = arr[h:].reshape(2, h // 2, stride // 2)
            uv[0, :, :w // 2] = 85
            uv[1, :, :w // 2] = 255
            planes = recorder.preview_planes(arr, w, h)
            arr[:] = 0  # camera buffer already returned to the sensor
            image = Image.open(io.BytesIO(recorder.preview_jpeg(*planes)))
            self.assertLessEqual(image.width, 640)
            self.assertEqual(image.width * 9, image.height * 16)
            self.assertGreater(image.getpixel((image.width-1, image.height-1))[0], 240)

    def test_storage_and_temperature(self):
        rec = self.simulate()
        self.assertEqual(rec.reserve_bytes(), 10_000_000)
        with patch('recorder.shutil.disk_usage', return_value=SimpleNamespace(free=9_999_999)):
            self.assertEqual(rec.status()['minutes_left'], 0)
            self.assertIn('Storage', rec.start()[1])
        with patch('recorder.read_temp', return_value=83):
            self.assertIn('hot', rec.start()[1])
        self.assertFalse(rec.session)

    def test_saves_both_streams_before_shutdown(self):
        rec = self.simulate()
        self.assertTrue(rec.start()[0])
        time.sleep(2.3)
        self.assertFalse(rec.set_quality('high')[0])
        rec.prepare_shutdown()
        self.assertFalse(rec.start()[0])
        self.assertFalse(rec.status()['finalising'])
        meta = json.loads((rec.folder / 'session.json').read_text())
        self.assertEqual(meta['state'], 'done')
        self.assertEqual(len(meta['first_frame_us']), 2)
        for i in range(2):
            video = rec.folder / f'cam{i}.mp4'
            self.assertGreater(video_frames(video), 30)
            self.assertGreater(video.read_bytes().count(b'moof'), 1)
            self.assertTrue((rec.folder / f'cam{i}_pts.txt').stat().st_size)
        self.assertFalse(list(rec.folder.glob('*.h264')))

    def test_camera_pipe_and_interrupted_recovery(self):
        # Feed the exact Pi mux command a deterministic H.264 bitstream.
        raw = subprocess.check_output([
            'ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'testsrc2=size=320x180:rate=30',
            '-frames:v', '150', '-c:v', 'libx264', '-preset', 'ultrafast',
            '-g', '30', '-f', 'h264', 'pipe:1'])
        folder = self.root / 'match'
        folder.mkdir()
        clean = recorder.start_mux(folder, 0, 30)
        clean.communicate(raw, timeout=10)
        self.assertEqual(clean.returncode, 0)
        self.assertEqual(video_frames(folder / 'cam0.mp4'), 150)
        interrupted = recorder.start_mux(folder, 1, 30)
        try:
            interrupted.stdin.write(raw)
            interrupted.stdin.flush()
        finally:
            interrupted.kill()
            interrupted.wait()
            interrupted.stdin.close()
        video = folder / 'cam1.mp4'
        before = video.read_bytes()
        self.assertGreaterEqual(video_frames(video), 30)
        meta = dict(state='recording', started=0, cameras=2, container='fragmented_mp4')
        (folder / 'session.json').write_text(json.dumps(meta))
        rec = self.simulate()
        rec.prepare_shutdown()
        self.assertEqual(rec.recordings()[0]['state'], 'incomplete')
        self.assertEqual(video.read_bytes(), before)

    def test_legacy_recovery_and_saved_quality(self):
        (self.root / 'quality.json').write_text('{"quality":"high"}')
        folder = self.root / 'legacy'
        folder.mkdir()
        meta = dict(state='recording', started=0, cameras=1, fps=25)
        (folder / 'session.json').write_text(json.dumps(meta))
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-f', 'lavfi', '-i',
                        'color=size=128x72:rate=25', '-frames:v', '25', '-c:v', 'libx264',
                        '-preset', 'ultrafast', str(folder / 'cam0.h264')], check=True)
        rec = self.simulate()
        rec.prepare_shutdown()
        self.assertEqual(rec.s.quality, 'high')
        self.assertEqual(rec.recordings()[0]['state'], 'done')
        self.assertEqual(video_frames(folder / 'cam0.mp4'), 25)


if __name__ == '__main__':
    unittest.main()
