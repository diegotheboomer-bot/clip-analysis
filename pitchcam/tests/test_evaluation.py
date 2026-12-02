import unittest
from pitchcam.evaluation import position_score
class EvaluationTest(unittest.TestCase):
 def test_switch_and_miss(self):
  truth={0:[dict(x=0,y=0,id="person",role="Team A")],1:[dict(x=1,y=0,id="person",role="Team A")]}
  predictions={0:[dict(x=0,y=0,id="a",role="Team A")],1:[dict(x=1,y=0,id="b",role="Team A"),dict(x=50,y=0,id="c",role="Team A")]}
  result=position_score(predictions,truth,identities=True)
  self.assertEqual(result["id_switches"],1)
  self.assertEqual(result["extra"],1)
  self.assertEqual(result["median_error_m"],0)
 def test_saved_run_and_heldout(self):
  import tempfile,json
  from pathlib import Path
  from pitchcam.evaluation import evaluate
  with tempfile.TemporaryDirectory() as tmp:
   folder=Path(tmp)
   (folder/"pano.positions.csv").write_text("frame,time_s,track_id,role,x_m,y_m,estimated\n0,0,a,Team A,0,0,0\n10,1,b,Team A,0,0,0\n")
   key=folder/"key.json"
   key.write_text(json.dumps({"coordinates":"pitch_metres","frames":[
    {"frame":f,"players":[dict(x=0,y=0,id="person",role="Team A")]} for f in [0,10]]}))
   result=evaluate(folder,id_key=key,min_frame=10)
   self.assertEqual(result["identities"]["truth"],1)
   self.assertEqual(result["identities"]["id_switches"],0)
   self.assertEqual(len(list((folder/"evaluations").glob("*.json"))),1)
