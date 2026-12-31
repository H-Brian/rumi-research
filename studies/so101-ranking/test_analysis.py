import json
import unittest
from collections import defaultdict
from itertools import product

import analyze as a


class AuditTest(unittest.TestCase):
    def setUp(self):
        self.src = a.load("so101.csv")
        self.pairs = list(a.pair_rows(self.src))
        self.out = a.summarize(self.src, self.pairs)

    def test_published_table_6(self):
        self.assertEqual(list(self.out["overall_successes_sim_then_arm"].values()),
                         [[38, 29], [30, 24], [25, 11], [22, 8], [11, 7]])

    def test_pairs_are_unique(self):
        self.assertEqual(len(self.pairs), 50)
        self.assertEqual(len({(p["family"], p["first"], p["second"])
                              for p in self.pairs}), 50)
        self.assertEqual(self.out["family_pairs"], {"agreement": 34, "tie": 11, "reversal": 5})

    def test_exact(self):
        self.assertEqual(a.two_sided(9, 8, 2), (.03125, .0703125))
        self.assertEqual(a.two_sided(9, 9, 0), (2/512, 2/512))
        self.assertEqual(a.two_sided(9, 4, 4), (1, 1))
        for x, y in product(range(10), repeat=2):
            self.assertEqual(a.two_sided(9, x, y), a.two_sided(9, y, x))
        with self.assertRaises(ValueError):
            a.two_sided(9, -1, 4)

    def test_q_max_exhaustive(self):
        # Enumerate all 2^18 paired binary vectors in three strata.
        binary = list(product((0, 1), repeat=9))
        best = defaultdict(int)
        for x, y in product(binary, repeat=2):
            d = [i-j for i, j in zip(x, y)]
            q = 3 * sum(v*v for v in d) - sum(sum(d[t:t+3])**2 for t in (0, 3, 6))
            key = sum(x), sum(y)
            best[key] = max(best[key], q)
        self.assertEqual(a.q_upper(3, 3), best)

    def test_reference_cutoffs(self):
        # Checked against the 13 October upstream implementation, all 100 cells.
        expected = [(2, 3), (2, 5), (2, 5), (2, 5), (2, 5), (2, 4),
                    (2, 3), (2, None), (None, None), (None, None)]
        self.assertEqual([a.thresholds(i, 3, 3) for i in range(10)], expected)
        for lo, hi in [(-1, 5), (1, 10)]:
            with self.assertRaises(ValueError):
                a.jiang(lo, hi)

    def test_minimum_p_for_reversals(self):
        self.assertEqual(min(p["arm_p_min"] for p in self.pairs if p["order"] == "reversal"),
                         .125)
        self.assertEqual(self.out["by_domain"]["arm"]["two_sided_exact"],
                         {"all_pairings": 3, "some_pairings": 2, "no_pairing": 45})

    def test_recount(self):
        self.assertEqual(self.out["libero"], {
            "no_improvement": 363, "provably_not_significant": 117, "indeterminate": 165,
            "provably_significant": 144, "total": 789, "significant_percent": 18.3})

    def test_recorded_results(self):
        self.assertEqual(self.out, json.loads((a.ROOT / "summary.json").read_text()))
        expected = [{k: str(v) for k, v in p.items()} for p in self.pairs]
        self.assertEqual(a.load("pairs.csv"), expected)


if __name__ == "__main__":
    unittest.main()
