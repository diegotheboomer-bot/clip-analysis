import json
from pathlib import Path
import tempfile
import unittest
import cv2
import numpy as np
from pitchcam.plugin_runner import run


class PluginTest(unittest.TestCase):
    def test_red_frame(self):
        manifest = Path(__file__).resolve().parents[1]/"plugins/mean_rgb/plugin.json"
        with tempfile.TemporaryDirectory() as tmp:
            video = Path(tmp)/"red.avi"
            w = cv2.VideoWriter(str(video),cv2.VideoWriter_fourcc(*"MJPG"),25,(64,64))
            for _ in range(26):
                w.write(np.full((64,64,3),[0,0,255],dtype=np.uint8))
            w.release()
            output = video.with_suffix(".jsonl")
            run(video,manifest,output)
            rows = [json.loads(line) for line in output.read_text().splitlines()]
            self.assertEqual([r["frame"] for r in rows],[0,25])
            np.testing.assert_allclose(rows[0]["outputs"]["means"],[[1,0,0]],atol=.02)
