import copy
import unittest
from pitchcam.ball_physics import flags
class PhysicsTest(unittest.TestCase):
 def test_turn_and_bounce_flags_only(self):
  path={"coordinates":"pitch_metres","frames":[
   dict(frame=0,x_m=0,y_m=0,z_m=1),dict(frame=1,x_m=1,y_m=0,z_m=.1),
   dict(frame=2,x_m=1,y_m=1,z_m=1)]}
  original=copy.deepcopy(path)
  result=flags(path,[],fps=10)
  self.assertIn("direction_change_without_nearby_player",result["flags"][0]["flags"])
  self.assertIn("probable_bounce",result["flags"][0]["flags"])
  self.assertEqual(path,original)
  result=flags(path,[dict(frame=1,x_m=1,y_m=0)],fps=10)
  self.assertNotIn("direction_change_without_nearby_player",result["flags"][0]["flags"])
 def test_pixels_rejected(self):
  with self.assertRaises(ValueError):
   flags({"coordinates":"pixels"},[])
