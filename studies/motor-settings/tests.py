import unittest
import numpy as np

from motor import RAMP, TICKS, GRID, features, fit, identify, simulate, synthetic
from responses import extract, changes


class Checks(unittest.TestCase):
    def test_simulation(self):
        self.assertAlmostEqual(RAMP, 38.96, delta=0.01)
        xs = simulate(0.3, [False, True], np.array([[20., 150., 1., 1000., 8.]] * 2))
        np.testing.assert_array_equal(xs[:, :2], 0)
        self.assertLess(xs[0, 7], xs[1, 7])
        self.assertTrue(np.allclose(xs[:, -1], 0.3, atol=0.005))

    def test_recover_profile(self):
        pars = np.array([[5, 130, 0.9, 480, 7]], float)
        self.assertIn(pars.tolist()[0], GRID.tolist())
        for fast in (False, True):
            shape = simulate(0.3, fast, pars)
            indices, got = fit([0.3], shape)
            self.assertEqual(got, fast)
            np.testing.assert_allclose(simulate(0.3, got, GRID[[indices[got]]]), shape)

    def test_paired(self):
        x, labels = synthetic(8, 777)
        self.assertEqual(x.shape, (16, 26))
        np.testing.assert_array_equal(x[:8, 0], x[8:, 0])
        np.testing.assert_array_equal(labels[:8], ~labels[8:])
        np.testing.assert_array_equal(x, synthetic(8, 777)[0])

    def test_flip(self):
        t = np.arange(1001) / 1000.
        u = (t >= 0.2)*0.3
        q = 0.8*np.clip(t - 0.2, 0., 0.3)
        a, x = extract(t, u, q)
        b, y = extract(t, -u, 0.3-q)
        np.testing.assert_allclose(features(a, x), features(b, y))
        np.testing.assert_allclose(x[0], TICKS*0.8)
        self.assertEqual(list(changes(t, u*0.1)), [])
        self.assertEqual(list(changes(t, u*(t < 0.28))), [])


if __name__ == "__main__":
    unittest.main()
