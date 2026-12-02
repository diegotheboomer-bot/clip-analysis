"""Known camera rotation, generated texture and constant detector. No match data required."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import cv2
import numpy as np
from test_infer import constant_detector


class StereoCliTest(unittest.TestCase):
    def test_until_calibration_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rng = np.random.default_rng(42)
            texture = np.full((640,1400,3),[50,110,40],np.uint8)
            for _ in range(5000):
                x,y = rng.integers([0,0],[1400,640])
                cv2.circle(texture,(x,y),int(rng.integers(2,9)),rng.integers(0,255,3).tolist(),-1)
            y,x = np.indices((360,640),dtype=np.float32)
            rays = np.array([(x.ravel()-320)/360,(y.ravel()-180)/360,np.ones(x.size)])
            for i,angle in enumerate([-.30,.30]):
                rx,ry,rz = cv2.Rodrigues(np.array([0,angle,0]))[0] @ rays
                mx = (700+500*rx/rz).reshape(x.shape).astype("f")
                my = (320+500*ry/rz).reshape(x.shape).astype("f")
                image = cv2.remap(texture,mx,my,cv2.INTER_LINEAR)
                writer = cv2.VideoWriter(str(root/f"cam{i}.mp4"),cv2.VideoWriter_fourcc(*"mp4v"),25,(640,360))
                for _ in range(32):
                    writer.write(image)
                writer.release()
                (root/f"cam{i}_pts.txt").write_text("".join(f"{n*40}\n" for n in range(32)))
            (root/"session.json").write_text(json.dumps({"first_frame_us":[1000,1000]}))
            (root/"hauk.json").write_text(json.dumps({"stitch":["--lens","none","--width","900"],"player":"test.onnx"}))
            constant_detector(root/"test.onnx",64)
            for attempt in range(2):
                result = subprocess.run([str(Path(sys.executable).with_name("hauk")),"process",str(root)],
                                        capture_output=True,text=True)
                self.assertEqual(result.returncode,1,result.stdout)
                self.assertIn("kits needs points.json",result.stderr)
                if attempt:
                    self.assertIn("Skip detect",result.stdout)
            self.assertEqual(len((root/"pano.tracks.jsonl").read_text().splitlines()),16)
