import tempfile
from pathlib import Path
import unittest
import cv2
import numpy as np
from pitchcam.training.make_player_tiles import build
class TilesTest(unittest.TestCase):
 def test_box_geometry(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);video=root/"clip.avi"
   w=cv2.VideoWriter(str(video),cv2.VideoWriter_fourcc(*"MJPG"),25,(100,100))
   w.write(np.zeros((100,100,3),np.uint8));w.release()
   build(video,{"frames":[{"frame":0,"boxes":[[10,20,30,60]]}]},root/"tiles",split="val")
   text=next((root/"tiles/labels/val").glob("*.txt")).read_text()
   self.assertEqual(text,"0 0.200000 0.400000 0.200000 0.400000\n")
