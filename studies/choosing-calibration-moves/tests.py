"""Before scoring: verify observation limits, grid fits and pairing."""
import unittest
import numpy as np
from planner import (PAIRS, SIZES, FAST, menu, fit_all, population, actions,
                     InformationRule, Learned, other_actions)
from run import interval


class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bank = menu()
        cls.x, _, _ = population(32, 888)

    def test_hidden_observations(self):
        # Exercise both real selector implementations on a separate synthetic fixture.
        rules = [InformationRule(self.bank),
                 Learned(2, self.x, np.random.default_rng(88).random((32, 6)))]
        for rule in rules:
            base = actions(rule, self.x)
            muted = np.full_like(self.x, np.nan)
            muted[:, rule.first] = self.x[:, rule.first]
            np.testing.assert_array_equal(base, actions(rule, muted))
            self.assertTrue(np.isin(base, other_actions(rule.first)).all())

    def test_unseen_steps_cannot_change_selected_fit(self):
        original = fit_all(self.x, self.bank)
        for k, pair in enumerate(PAIRS):
            x = self.x.copy()
            x[:, [j for j in range(4) if j not in pair]] = 3.
            np.testing.assert_array_equal(original[:, k], fit_all(x, self.bank)[:, k])

    def test_squared_error(self):
        fits = fit_all(self.x[:3], self.bank)
        for row, x in zip(fits, self.x[:3], strict=True):
            for idx, pair in zip(row, PAIRS, strict=True):
                actual = sum(np.sum((self.bank[i]-x[i])**2, axis=1) for i in pair)
                self.assertAlmostEqual(actual.min(), actual[idx], places=11)

    def test_isolation(self):
        x, y, labels = population(16, 889)
        self.assertEqual(len(set(PAIRS)), 6)
        self.assertTrue(all(i < j for i,j in PAIRS))
        self.assertEqual(x.shape, (16, 4, 25))
        self.assertEqual(y.shape, x.shape)
        self.assertEqual(int(sum(labels)), 8)
        self.assertEqual(len(FAST), 7056)
        self.assertEqual(len(SIZES), 4)
        self.assertFalse(np.array_equal(x, self.x[:16]))

    def test_paired_interval(self):
        a = np.linspace(1, 20, 60)
        np.testing.assert_allclose(interval(a, a*2, 6), [50., 50.])


if __name__ == "__main__":
    unittest.main()
