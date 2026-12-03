import unittest
import numpy as np
from analysis import effect, holm


class Tests(unittest.TestCase):
    def test_holm_sorted_adjustment_and_original_order(self):
        np.testing.assert_allclose(holm([.04,.01,.03]),[.06,.03,.06])

    def test_effect_direction_and_ci(self):
        result = effect(np.repeat([1,0],[30,70]),np.repeat([1,0],[10,90]),"conversion")
        self.assertAlmostEqual(result["difference"],.2)
        self.assertGreater(result["ci95"][0],0)

    def test_identical_zero_spend(self):
        result = effect([0,0],[0,0],"spend")
        self.assertEqual(result["p_value"],1)
        self.assertEqual(result["ci95"],[0,0])
