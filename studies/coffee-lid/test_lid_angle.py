"""Run with python -B test_lid_angle.py in the study directory."""
import unittest

import numpy as np

from lid_angle import estimate, verdict


class TiltTests(unittest.TestCase):
    def test_threshold(self):
        self.assertEqual(verdict(15, 0), "open")
        for t in (14.5, 15, 15.5, None):
            self.assertEqual(verdict(t), "review")
        self.assertEqual(verdict(14), "closed")
        self.assertEqual(verdict(16), "open")

    def test_missing_and_degenerate_data(self):
        for cloud in (np.empty((0, 3)), np.ones((200, 3)),
                      np.full((200, 3), np.nan), np.eye(3), np.arange(600).reshape(200, 3)):
            self.assertIsNone(estimate(cloud)[0])

    def test_known_slope_with_outliers(self):
        rng = np.random.default_rng(24)
        xy = rng.uniform(-.05, .05, (800, 2))
        noise = rng.uniform(.15, .21, (120, 3))
        for t in (0, 14, 16, 60):
            z = np.tan(np.deg2rad(t)) * xy[:, 0]
            cloud = np.vstack((np.column_stack((xy, z)), noise))
            angle, count, rms = estimate(cloud)
            self.assertAlmostEqual(t, angle, places=6)
            self.assertEqual(count, 800)
            self.assertLess(rms, 1e-5)


if __name__ == "__main__":
    unittest.main()
