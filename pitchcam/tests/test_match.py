import unittest
from match_details import validate
class MatchTest(unittest.TestCase):
    def test_presets_and_invalid(self):
        self.assertEqual(validate({})["length"],100)
        self.assertEqual(validate({"format":"7v7"})["width"],40)
        with self.assertRaises(ValueError):
            validate({"width":float("nan")})
        with self.assertRaises(ValueError):
            validate({"half":3})
