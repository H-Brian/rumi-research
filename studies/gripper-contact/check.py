"""Tests of the protocol and aggregate evidence, without downloading sensor files."""

import json
import unittest
from pathlib import Path

import numpy as np

from study import events, features, reference, threshold

s = json.loads(Path("results.json").read_bytes())
raw = json.loads(Path("raw.json").read_bytes())
extra = json.loads(Path("secondary.json").read_bytes())


class TestContact(unittest.TestCase):
    def test_history(self):
        a = np.arange(20, dtype=float)
        c = a + 1
        x = features(a, c)
        a[11:] = 300
        c[10:] = 600
        y = features(a, c)
        for k in x:
            np.testing.assert_array_equal(x[k].copy()[:7], y[k][:7])
        self.assertTrue(np.all(x["gap"] == 0))

    def test_sustained(self):
        self.assertEqual(
            reference(np.array([0, 1, 0, 2, 1, 0, 3])).tolist(),
            [False, False, False, True, False, False],
        )

    def test_equal_scores(self):
        self.assertEqual(
            threshold(
                np.array([1.0, 1.0, 2.0, 3.0]), np.array([False, False, True, True])
            ),
            2.0,
        )
        self.assertGreater(
            threshold(np.array([1.0, 1.0]), np.array([True, False])), 1.0
        )

    def test_transitions(self):
        self.assertEqual(
            events(np.array([0, 1, 0, 1, 1]), np.array([0, 0, 0, 0, 1]), 1), (2, 1, [1])
        )
        self.assertEqual(
            events(np.array([1, 0, 0]), np.array([1, 1, 0]), -1), (1, 1, [1])
        )

    def test_counts(self):
        self.assertEqual(sum(v["episodes"] for v in s["folds"].values()), 162)
        self.assertEqual(sum(v["reviewed"] for v in s["folds"].values()), 62)
        for k in s["macro_ba"]:
            for name in ["tp", "tn", "fp", "fn", "closed_fp", "closed_unloaded"]:
                self.assertEqual(
                    sum(v["results"][k][name] for v in s["folds"].values()),
                    s["pooled"]["all"][k][name],
                )
            b = []
            for v in s["folds"].values():
                r = v["results"][k]
                self.assertEqual(
                    sum(r[t] for t in ("tp", "tn", "fp", "fn")), v["frames"]
                )
                b.append(
                    0.5
                    * (r["tp"] / (r["tp"] + r["fn"]) + r["tn"] / (r["tn"] + r["fp"]))
                )
            self.assertAlmostEqual(float(np.mean(b)), s["macro_ba"][k], delta=1.1e-6)

    def test_sensors(self):
        self.assertEqual(len({(v["episode"], v["pad"]) for v in raw["checks"]}), 32)
        self.assertEqual(raw["totals"]["nonzero"], raw["totals"]["within_100ms"])
        self.assertEqual(raw["totals"]["missing"], 0)
        self.assertEqual(s["pooled"]["all"]["actual"]["closed_fp"], extra["closed_fp"])
        self.assertLessEqual(extra["both"], min(extra["on"], extra["off"]))


if __name__ == "__main__":
    unittest.main()
