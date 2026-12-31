"""Synthetic checks. No experimental results are read or written."""
import io
import json
import unittest

import score


def fixture(saves=52):
    rows = [",".join(score.HEADER)]
    for e in score.ENGINES:
        for i in range(512):
            group = "familiar" if i % 4 < 2 else "new"
            for m in score.METHODS:
                # Repeat, heuristic, and re-aim tie on wins. Repeat spends more time.
                first = i < (250 if m == "repeat" else 256)
                recovered = not first and i < 256 + (saves if m == "adaptive" else 0)
                seconds = 5 if first else 7.25 if recovered else 14.25
                rows.append(f"{e},{i},{group},{m},{int(first)},{int(recovered)},{seconds}")
    return "\n".join(rows) + "\n"


class TestScore(unittest.TestCase):
    def test_matched(self):
        raw = fixture()
        summary = score.report(io.StringIO(raw))
        self.assertEqual(summary, score.report(io.StringIO(raw)))
        self.assertTrue(summary["passes_both"])
        json.dumps(summary, allow_nan=False)
        for e in summary["engines"].values():
            self.assertEqual(e["baseline"], "fixed")
            self.assertEqual(e["new"]["comparison"]["wins"], 26)
            self.assertEqual(e["familiar"]["comparison"]["wins"], 26)
            a = e["all"]["methods"]["adaptive"]
            self.assertEqual((a["completed"], a["resets"], a["seconds"]), (308, 204, 4564))
            c = e["all"]["comparison"]
            self.assertEqual((c["wins"], c["losses"], c["delta_pp"]), (52, 0, 10.1562))
            self.assertEqual(c["reset_reduction_pct"], 20.3125)
            self.assertLess(c["ci95_pp"][0], c["delta_pp"])
            self.assertGreater(c["ci95_pp"][1], c["delta_pp"])

    def test_tied_and_below_gate(self):
        self.assertFalse(score.report(io.StringIO(fixture(51)))["passes_both"])
        tied = score.report(io.StringIO(fixture(0)))["engines"]["jolt"]["all"]["comparison"]
        self.assertEqual(tied["ci95_pp"], [0, 0])
        self.assertIsNone(score.totals([(1, 0, 5)])["recovery_pct"])

    def test_corruption(self):
        rows = fixture().splitlines()
        for wrong in ("", rows[2], rows[1].replace("familiar", "new"),
                      rows[1].replace("1,0,5", "1,1,5"), rows[1].replace("1,0,5", "1,0,nan")):
            with self.assertRaises(ValueError):
                score.report(io.StringIO("\n".join([rows[0], wrong, *rows[2:]])))


if __name__ == "__main__":
    unittest.main()
