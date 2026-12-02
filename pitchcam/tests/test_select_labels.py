import unittest
from select_labels import select
class SelectTest(unittest.TestCase):
 def test_disagree_and_guess(self):
  rows=select({"0":[[10,10,3,3,.9]],"1":[[10,10,3,3,.8],[50,50,3,3,.7]],"2":[]},{"0":{"estimated":True}})
  self.assertEqual([r["frame"] for r in rows],[0,1,2])
