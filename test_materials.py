"""Checks the material list.  Run: python -m unittest -v"""
import unittest

from materials import count_items, load_prices, material_list, with_spare


class MaterialsTest(unittest.TestCase):
    def test_1_spare_fiber(self):
        self.assertAlmostEqual(with_spare(100), 110)

    def test_2_small_list(self):
        rows, total = material_list({"Splitter": 10, "Fiber": 200}, {"Splitter": 80, "Fiber": 0.5})
        self.assertEqual([r["cost"] for r in rows], [800, 100])
        self.assertEqual(total, 900)

    def test_3_real_town(self):
        items, (prices, _) = count_items(), load_prices()
        self.assertEqual(set(items), set(prices))
        self.assertEqual((items["Splitter 1:32"], items["Home box (ONT)"], items["Trench along streets"]), (15, 409, 6198))


if __name__ == "__main__":
    unittest.main()
