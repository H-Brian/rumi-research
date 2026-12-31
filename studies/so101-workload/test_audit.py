"""Offline unit tests and regression checks against the released Table 2."""
import csv
import unittest
from collections import Counter
from fractions import Fraction as F
from itertools import product

import audit as a


def example():
    return [dict(task=t, policy=p, run=r, score=r % 5)
            for t, p, r in product(a.TASKS, a.POLICIES, range(1, 26))]


def output(name):
    with (a.HERE / name).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


class Audit(unittest.TestCase):
    def test_incomplete_or_repeated(self):
        rows = example()
        for bad in (rows[:-1], rows[:-1] + [rows[0]]):
            with self.assertRaises(ValueError):
                a.parse(bad)

    def test_invalid_inputs(self):
        for field, value in (("score", 5), ("run", 26), ("task", "extra")):
            rows = example()
            rows[0][field] = value
            with self.assertRaises(ValueError):
                a.parse(rows)
        with self.assertRaises(ValueError):
            a.verified(b"wrong release")

    def test_progress_does_not_count_as_completion(self):
        table = a.totals(a.parse(example()))
        self.assertEqual(table[a.ALL, "groot"], (25, 250, 125))
        self.assertEqual(list(a.standings(table))[0][4:], ("20.0", 1, 50, "50.0", 1))

    def test_so101_table_2(self):
        # Percentages from Nguyen et al., Table 2, in the source's policy order.
        expected = [
            ([97, 94, 88, 51, 62], [96, 92, 84, 36, 40]),
            ([90, 93, 69, 72, 67], [80, 84, 40, 52, 52]),
            ([98, 86, 84, 66, 84], [96, 80, 80, 36, 64]),
            ([81, 90, 69, 42, 20], [68, 84, 52, 16, 0]),
            ([79, 64, 49, 63, 43], [72, 48, 40, 60, 28]),
            ([89, 85.4, 71.8, 58.8, 55.2], [82.4, 77.6, 59.2, 40, 36.8]),
        ]
        rows = output("standings.csv")
        self.assertEqual(len(rows), 30)
        for task, (ps, sr) in zip((*a.TASKS, a.ALL), expected):
            cells = [r for r in rows if r["task"] == task]
            self.assertEqual([r["policy"] for r in cells], list(a.POLICIES))
            self.assertEqual([float(r["progress_pct"]) for r in cells], ps)
            self.assertEqual([float(r["success_pct"]) for r in cells], sr)

    def test_pairs(self):
        self.assertEqual(a.compare(-1, -1), "agree")
        self.assertEqual(a.compare(1, -1), "reverse")
        self.assertEqual(a.compare(0, -1), "tie")
        rows = output("comparisons.csv")
        self.assertEqual(len(rows), 50)
        for key, values in (("vs_all", (40, 8, 2)), ("vs_other4", (37, 9, 4)),
                            ("vs_progress", (45, 2, 3))):
            counts = Counter(r[key] for r in rows)
            self.assertEqual(tuple(counts[k] for k in ("agree", "reverse", "tie")), values)

    def test_workload(self):
        self.assertEqual(a.crossover(-4, 6), F(3, 5))
        self.assertIsNone(a.crossover(1, 1))
        for x in (F(0), F(3, 5), F(1)):
            self.assertEqual(a.mix(17, 18, x), (18 - x) / 25)
        with self.assertRaises(ValueError):
            a.mix(17, 18, F(2))
        rows = output("mix.csv")
        self.assertEqual(len(rows), 101)
        self.assertEqual(rows[60]["groot_success_pct"], "69.60")
        self.assertEqual(rows[60]["pi05_success_pct"], "69.60")
        for pct in range(101):
            ratio = float(rows[pct]["break_even_groot_to_pi05_ratio"])
            self.assertEqual((ratio > 1) - (ratio < 1), (pct < 60) - (pct > 60))

    def test_one_trial_sensitivity(self):
        table = {(r["task"], r["policy"]): (int(r["completed"]), int(r["points"]), int(r["n"]))
                 for r in output("standings.csv")}
        self.assertEqual(a.report(table), (F(3, 5), F(6, 11), F(2, 3), F(103, 97)))


if __name__ == "__main__":
    unittest.main()
