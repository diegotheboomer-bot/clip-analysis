"""Run from this directory with python -m unittest -v test_power."""
import unittest
from power import Inputs, budget


class TestBudget(unittest.TestCase):
    def test_reference(self):
        r = budget(Inputs())
        self.assertAlmostEqual(r["nominal_wh"], 72)
        self.assertAlmostEqual(r["usable_rail_wh"], 44.064)
        self.assertAlmostEqual(r["hours_to_reserve"], 2.2032)
        self.assertAlmostEqual(r["max_average_rails_w"], 17.6256)
        self.assertAlmostEqual(r["min_nominal_pack_wh"], 50 / 0.612)
        self.assertAlmostEqual(r["absorbed_sun_w"], 3.2)
        self.assertAlmostEqual(r["max_plate_ambient_k_w"], 29 / (20 / 0.9 + 4.2))

    def test_ideal_chain(self):
        r = budget(Inputs(retained=1, efficiency=1, reserve=0, rails_w=18,
                          sun_w_m2=0, internal_loss_w=0))
        self.assertEqual(r["hours_to_reserve"], 4)
        self.assertEqual(r["heat_to_reject_w"], 18)

    def test_shade(self):
        shade, sun = budget(Inputs(absorptance=0)), budget(Inputs())
        self.assertGreater(shade["max_plate_ambient_k_w"], sun["max_plate_ambient_k_w"])
        self.assertEqual(shade["usable_rail_wh"], sun["usable_rail_wh"])

    def test_no_passive_headroom(self):
        self.assertIsNone(budget(Inputs(ambient_c=64))["max_plate_ambient_k_w"])

    def test_bad_values(self):
        for kwargs in (dict(rails_w=0), dict(rails_w=7), dict(efficiency=0),
                       dict(ambient_c=float("nan")), dict(retained=1.1),
                       dict(reserve=1), dict(projected_m2=-1), dict(hours=0)):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                budget(Inputs(**kwargs))


if __name__ == "__main__":
    unittest.main()
