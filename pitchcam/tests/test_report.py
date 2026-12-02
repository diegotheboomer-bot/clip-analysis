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
 def test_shape_directions_and_ball(self):
  rows=[]
  for half,keeper in [(1,-48),(2,48)]:
   for tid,x,y,role in [("g",keeper,0,"Keeper A"),("a",-20,-10,"Team A"),("b",10,10,"Team A")]:
    rows.append(dict(half=half,track_id=tid,role=role,time_s=0,frame=0,x_m=x,y_m=y,estimated=False))
  ball={"coordinates":"pitch_metres","frames":[dict(half=1,frame=0,x_m=-20,y_m=-10,estimated=True)]}
  result=build(rows,{"length":100,"width":64},ball)
  a=[r for r in result["shape"] if r["team"]=="A"]
  self.assertEqual([r["defends"] for r in a],[-1,1])
  self.assertEqual(a[0]["width_m"]["value"],20)
  self.assertEqual(a[0]["depth_m"]["value"],30)
  self.assertEqual(a[0]["line_height_m"]["value"],45)
  self.assertTrue(result["ball_proximity"][1]["near_samples"]["uses_estimated_positions"])
 def test_cli_writes_self_contained_page(self):
  import tempfile,json,subprocess,sys
  from pathlib import Path
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp)
   (root/"session.json").write_text(json.dumps({"match":{"length":100,"width":64,"team_a":"<script>","team_b":"B"}}))
   (root/"pano.positions.csv").write_text("frame,time_s,track_id,role,x_m,y_m,estimated\n0,0,a,Team A,0,0,0\n")
   subprocess.run([str(Path(sys.executable).with_name("hauk")),"report",tmp],check=True)
   self.assertTrue((root/"report.json").exists())
   self.assertIn("&lt;script&gt;",(root/"report.html").read_text())
