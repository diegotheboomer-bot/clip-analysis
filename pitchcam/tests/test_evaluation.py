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
