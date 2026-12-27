"""Checks the light.  Run: python -m unittest -v"""
import unittest

from light import check_all_homes, signal_loss, will_work


class LightTest(unittest.TestCase):
    def test_1_lesson_3_sums(self):
        for km, loss in [(10, 27.0), (3.5, 24.4), (20, 31.0)]:
            self.assertAlmostEqual(signal_loss(km), loss)

    def test_2_lesson_3_answers(self):
        self.assertTrue(will_work(3.5))
        self.assertFalse(will_work(20))

    def test_3_every_home_in_town(self):
        homes = check_all_homes()
        self.assertEqual(len(homes), 409)
        self.assertTrue(all(will_work(km) for km in homes.values()))


if __name__ == "__main__":
    unittest.main()
