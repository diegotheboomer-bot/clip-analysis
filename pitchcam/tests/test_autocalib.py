import unittest
import cv2
import numpy as np
from pitchcam.autocalib import propose
class AutoTest(unittest.TestCase):
 def test_synthetic_views(self):
  for corners in [[[100,80],[700,80],[700,500],[100,500]],
                  [[220,90],[600,140],[740,500],[60,500]],
                  [[100,180],[650,50],[740,450],[170,540]]]:
   img=np.full((600,800,3),(30,115,30),np.uint8)
   points=np.float32(corners)
   cv2.polylines(img,[points.astype(int)],True,(255,255,255),3)
   result=propose(img,100,64)
   self.assertEqual(len(result["points"]),4)
   H=np.array(result["homography"])
   expected=np.float32([[-50,32],[50,32],[50,-32],[-50,-32]])
   predicted=cv2.perspectiveTransform(points[None],H)[0]
   error=float(np.linalg.norm(expected-predicted,axis=1).mean())
   print("Synthetic calibration mean corner error m",round(error,3))
   self.assertLess(error,1.5)
   self.assertTrue(result["manual_required"])
 def test_blank_falls_back(self):
  self.assertEqual(propose(np.zeros((100,100,3),np.uint8),100,64)["confidence"],0)
