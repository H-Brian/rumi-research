"""Independent evidence checks. Run in the study directory with a stock Python 3.12."""

import csv
import itertools
import json
import math
import statistics
import unittest
from pathlib import Path

with open("pairs.csv") as f:
    rows = list(csv.DictReader(f))
report = json.loads(Path("results.json").read_text())
example = json.loads(Path("example.json").read_text())
kinds = ("random", "closer")
seeds = ("17", "29", "43")
arms = ("before", "after", "same")


def groups():
    for k in kinds:
        group = [r for r in rows if r["kind"] == k]
        yield group, report[k]["pooled"]
        for seed in seeds:
            yield [r for r in group if r["seed"] == seed], report[k]["by_seed"][seed]


def tick(row, arm):
    return int(row[arm + "_reach_tick"] or 99)


def help_at(row, branch):
    value = lambda name: float(row[branch + "_" + name])
    return value("new8") + 5 <= value("old8") and value("new8") + 5 <= value("start")


class Checks(unittest.TestCase):
    def test_design(self):
        self.assertEqual(len(rows), 384)
        self.assertEqual(
            {(r["kind"], r["seed"], int(r["scene"]), int(r["initial"])) for r in rows},
            set(itertools.product(kinds, seeds, range(32), range(2))),
        )
        for r in rows:
            for b in arms:
                self.assertTrue(3 <= tick(r, b) <= 48 or not r[b + "_reach_tick"])

    def test_commands_and_state(self):
        for r in rows:
            self.assertEqual([int(r[b + "_off_task"]) for b in arms], [0, 8, 0])
            # A prediction when keeping the old request must reproduce the later branch.
            self.assertEqual(r["before_old8"], r["after_start"])

    def test_reaches(self):
        for block, result in groups():
            self.assertEqual(len(block), result["pairs"])
            for b in arms:
                for t in (24, 32, 48):
                    self.assertEqual(
                        sum(tick(r, b) <= t for r in block), result[b][f"reach_{t}"]
                    )
            for t in (32, 48):
                pair = result[f"paired_{t}"]
                for name, key in zip(
                    ("both", "only_before", "only_after", "neither"),
                    [(1, 1), (1, 0), (0, 1), (0, 0)],
                    strict=True,
                ):
                    self.assertEqual(
                        sum(
                            (tick(r, "before") <= t, tick(r, "after") <= t) == key
                            for r in block
                        ),
                        pair[name],
                    )

    def test_same_pose_comparisons(self):
        for block, result in groups():
            self.assertEqual(
                sum(help_at(r, "before") and help_at(r, "after") for r in block),
                result["helpful_both"],
            )
            for b in ("before", "after"):
                helpful = [r for r in block if help_at(r, b)]
                self.assertEqual(len(helpful), result[b]["helpful"])
                away = [
                    r
                    for r in helpful
                    if float(r[b + "_first"]) > float(r[b + "_start"]) + 0.1
                ]
                self.assertEqual(len(away), result[b]["helpful_and_first_away"])
                toward = [
                    r
                    for r in away
                    if float(r[b + "_rest"]) + 0.1 < float(r[b + "_start"])
                ]
                self.assertEqual(len(toward), result[b]["of_those_toward_from_rest"])

    def test_decision(self):
        margin = []
        coverage = []
        for seed in seeds:
            a, b = (report[k]["by_seed"][seed] for k in kinds)
            self.assertGreaterEqual(a["same"]["reach_48"], 52)
            self.assertGreaterEqual(a["helpful_both"], 52)
            margin.append(a["paired_32"]["only_before"] - a["paired_32"]["only_after"])
            coverage.append(a["before"]["helpful"] - b["before"]["helpful"])
        self.assertEqual(margin, [10, 5, 11])
        self.assertEqual(coverage, [0, 0, 0])
        self.assertEqual(
            report["advance"],
            {"timing": min(margin) >= 10, "training_coverage": min(coverage) >= 13},
        )

    def test_descriptive_summaries(self):
        block = [r for r in rows if r["kind"] == "random"]
        self.assertEqual(
            len(
                {
                    r["scene"]
                    for r in block
                    if tick(r, "before") <= 32 < tick(r, "after")
                }
            ),
            11,
        )
        self.assertEqual(
            statistics.median(tick(r, "after") - tick(r, "before") for r in block), 9
        )
        for col, val in [("first", 2.43), ("rest", -3.24), ("new8", -55.35)]:
            self.assertEqual(
                round(
                    statistics.median(
                        float(r["before_" + col]) - float(r["before_start"])
                        for r in block
                    ),
                    2,
                ),
                val,
            )

    def test_trace(self):
        for b in arms:
            trace = example["traces"][b]
            self.assertEqual(len(trace["moves"]), 56)
            for i, (request, token, u, v, x, y) in enumerate(trace["moves"]):
                at, task, used = trace["requests"][request - 1]
                self.assertTrue(used)
                self.assertEqual(at, 8 * (i // 8))
                self.assertEqual(task, ("reach red", "reach blue")[token])
                self.assertEqual(
                    token, int(i >= {"before": 8, "after": 16, "same": 56}[b])
                )
                self.assertLessEqual(max(abs(u), abs(v)), 1)
            goal = example["targets"][int(b != "same")]
            ds = [1000 * math.dist(m[-2:], goal) for m in trace["moves"][8:]]
            reached = next(
                i for i in range(3, 49) if all(x <= 15 for x in ds[i - 3 : i])
            )
            self.assertEqual(reached, tick(rows[0], b))


if __name__ == "__main__":
    unittest.main()
