import unittest
from pitchcam.report import build
class ReportTest(unittest.TestCase):
 def test_known_motion_and_halves(self):
  rows=[dict(half=1,track_id="a",role="Team A",time_s=t,frame=t,x_m=7*t,y_m=0,estimated=t==1) for t in range(3)]
  rows += [dict(half=2,track_id="a",role="Team A",time_s=3,frame=3,x_m=-40,y_m=0,estimated=False)]
  result=build(rows,{"length":100,"width":64})
  p=result["players"][0]
  self.assertEqual(p["distance_m"]["value"],14)
  self.assertEqual(p["sprints"]["value"],1)
  self.assertEqual(p["top_speed_m_s"]["value"],7)
  self.assertTrue(p["distance_m"]["uses_estimated_positions"])
  self.assertEqual(result["players"][1]["distance_m"]["value"],0)
