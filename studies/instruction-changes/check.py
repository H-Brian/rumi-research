"""Independent checks of paired coverage and the 1D replay. Run beside results.json."""

import itertools
import json
import unittest
from pathlib import Path

data = json.loads(Path("results.json").read_text())
pairs = data["pairs"]


class Checks(unittest.TestCase):
    def test_design(self):
        grid = set(itertools.product(("guided", "append"), (12, 20), (4, 8), (0, 2)))
        self.assertTrue(data["repeat_identical"])
        self.assertEqual(len(pairs), len(grid))
        self.assertEqual(
            {
                tuple(p[k] for k in ("mode", "size", "refill", "new_delay"))
                for p in pairs
            },
            grid,
        )

    def test_source(self):
        for p in pairs:
            for side in ("before", "after"):
                x = p[side]
                self.assertTrue(x["first_correct"])
                self.assertEqual(
                    x["old"], x["from_first_prediction"] + x["from_second_prediction"]
                )
                self.assertGreaterEqual(x["first_new_tick"], x["old"])

    def test_replay(self):
        for deadline, r in data["replay"].items():
            for mode in ("guided", "append"):
                subset = [x for x in pairs if x["mode"] == mode]
                for side in ("before", "after"):
                    self.assertEqual(
                        sum(
                            p[side]["old"] + p[side]["first_new_tick"] + 6
                            <= int(deadline)
                            for p in subset
                        ),
                        r[mode + "_" + side],
                    )
                self.assertEqual(
                    sum(
                        p["after"]["first_new_tick"] + 6 <= int(deadline)
                        for p in subset
                    ),
                    r[mode + "_matched_wait"],
                )

    def test_queue_lengths(self):
        # Accounting independent of the source tags in the worker.
        for p in pairs:
            self.assertEqual(p["before"]["old"], 0)
            self.assertEqual(p["before"]["first_new_tick"], p["new_delay"])
            expected = (
                p["size"] - p["refill"] + p["new_delay"]
                if p["mode"] == "guided"
                else p["size"] + p["refill"]
            )
            self.assertEqual(p["after"]["old"], expected)
            self.assertEqual(p["after"]["first_new_tick"], expected)
        self.assertEqual(data["controls"]["sync_old"], {"during": 1, "between": 0})

    def test_controls(self):
        for m in ("guided", "append"):
            self.assertFalse(data["controls"][m]["wrong"]["first_correct"])
            self.assertFalse(data["controls"][m]["no_change"]["hold"])
            p = next(
                p
                for p in pairs
                if (p["mode"], p["size"], p["refill"], p["new_delay"]) == (m, 12, 4, 2)
            )
            self.assertEqual(p["after"], data["controls"][m]["reverse"])


if __name__ == "__main__":
    unittest.main()
