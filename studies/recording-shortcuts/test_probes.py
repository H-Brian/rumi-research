import csv
import json
import unittest

import probes as p


class ProbeTests(unittest.TestCase):
    def test_cutoff(self):
        self.assertEqual(p.cutoff([[9, 10, 11], [1, 2, 3]]), 6)
        self.assertEqual(p.cutoff([[9, 10], [1, 2]]), 5.5)

    def test_null(self):
        # Constant approval always has 50% balanced accuracy with both classes.
        self.assertEqual(p.score([0, 31, 0, 149]), 50)
        self.assertEqual(p.score([31, 0, 0, 149]), 100)

    def test_scores(self):
        expected = json.loads((p.ROOT / "results.json").read_text())
        for name, n, npos in [("armnet", 2047, 515), ("coffee", 180, 149)]:
            with (p.ROOT / (name + ".csv")).open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), n)
            self.assertEqual(len({r["episode_index"] for r in rows}), n)
            self.assertEqual(sum(int(r["label"]) for r in rows), npos)
            res = expected[name]
            for key in ("held", "same", "other"):
                conf = [0] * 4
                votes = 1 if key == "held" else expected["draws"]
                col = "held_prediction" if key == "held" else key + "_source_positive_votes"
                for r in rows:
                    offset = 2 * int(r["label"])
                    count = int(r[col])
                    self.assertTrue(0 <= count <= votes)
                    conf[offset] += votes - count
                    conf[offset + 1] += count
                if key == "held":
                    self.assertEqual(conf, res["confusion_tn_fp_fn_tp"])
                    self.assertEqual(p.score(conf), res["balanced_accuracy"])
                else:
                    self.assertEqual(p.score(conf), res["source_sensitivity"][key]
                                     ["pooled_balanced_accuracy"])
            self.assertEqual(res["session_resampling"]["valid"], expected["replays"])


if __name__ == "__main__":
    unittest.main()
