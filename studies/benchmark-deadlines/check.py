"""Recompute decisions independently from exported success histories. No dependencies."""

import csv
import itertools
import json
import unittest
from pathlib import Path

with open("cases.csv") as f:
    rows = list(csv.DictReader(f))
report = json.loads(Path("results.json").read_text())
tasks = ("push", "slide", "reach-v3", "push-v3", "pick-place-v3", "drawer-open-v3")


def batches():
    for task in tasks:
        for i, name in enumerate(["screen", "confirm"]):
            if name in report[task]:
                yield task, i, report[task][name]


def samples(k, b, f):
    return [
        r
        for r in rows
        if (r["task"], int(r["batch"]), int(r["substep_multiplier"])) == (k, b, f)
    ]


def decode(r):
    x = int(r["success_bits_hex"], 16)
    length = 500 if r["task"].endswith("-v3") else 55
    assert x.bit_length() <= length
    return [int(i) for i in f"{x:0{length}b}"[::-1]]


def success(r, t):
    xs = decode(r)
    return max(xs[:t]) if len(xs) == 500 else xs[t - 1]


def paired(a, b):
    win = sum(x < y for x, y in zip(a, b, strict=True))
    lose = sum(x > y for x, y in zip(a, b, strict=True))
    return {
        "lost": lose,
        "gained": win,
        "flips": win + lose,
        "net_pp": round(100 * (win - lose) / len(a), 3),
    }


class Audit(unittest.TestCase):
    def test_design(self):
        self.assertEqual(set(tasks), set(report))
        count = 0
        for k, b, d in batches():
            n = 50 if k.endswith("-v3") else 128
            self.assertEqual(n, d["n"])
            count += 3 * n
            starts = []
            for f in (1, 2, 4):
                sample = samples(k, b, f)
                self.assertEqual([int(r["case"]) for r in sample], list(range(n)))
                starts.append([r["reset_and_first_action_sha256"] for r in sample])
            self.assertEqual(starts[0], starts[1])
            self.assertEqual(starts[1], starts[2])
            self.assertEqual(len(set(starts[0])), n)
            if b == 1:
                old = {r["reset_and_first_action_sha256"] for r in samples(k, 0, 1)}
                self.assertFalse(old.intersection(starts[0]))
        self.assertEqual(count, len(rows))

    def test_scores(self):
        for k, b, d in batches():
            for key, m in d["scale"].items():
                block = samples(k, b, int(key))
                last = 500 if k.endswith("-v3") else 50
                self.assertEqual(d["end"], last)
                self.assertEqual(m["ever"], sum(max(decode(r)[:last]) for r in block))
                self.assertEqual(m["final"], sum(decode(r)[last - 1] for r in block))
                self.assertEqual(
                    m["last_five_all"],
                    sum(min(decode(r)[last - 5 : last]) for r in block),
                )
                for t, n in m["success_by_cutoff"].items():
                    self.assertEqual(n, sum(success(r, int(t)) for r in block))

    def test_fetch_geometry(self):
        for r in rows:
            if not r["task"].endswith("-v3"):
                mm = float(r["step_50_mm"])
                if abs(mm - 50) > 0.0001:
                    self.assertEqual(success(r, 50), mm < 50)
                self.assertLessEqual(float(r["return_50"]), 0)

    def test_physics(self):
        for k, b, d in batches():
            for i, j in itertools.combinations((1, 2, 4), 2):
                self.assertEqual(
                    paired(
                        *[
                            [success(r, d["end"]) for r in samples(k, b, f)]
                            for f in (i, j)
                        ]
                    ),
                    d["physics"][f"{i}_to_{j}"],
                )

    def test_time(self):
        for k, b, d in batches():
            for key, m in d["scale"].items():
                data = samples(k, b, int(key))
                a = [success(r, d["end"]) for r in data]
                for t, flips in m["scoring_time_flips"].items():
                    self.assertEqual(
                        paired(a, [success(r, int(t)) for r in data]), flips
                    )

    def test_rules(self):
        for k, b, d in batches():
            n = d["n"]
            t = d["scale"]["1"]["scoring_time_flips"]
            triggers = {
                "physics": min(d["physics"][f"1_to_{f}"]["flips"] for f in (2, 4)) / n
                >= 0.10,
                "one_earlier": t[str(d["end"] - 1)]["flips"] / n >= 0.05,
                "ten_percent_earlier": t[str(d["end"] * 9 // 10)]["flips"] / n >= 0.10,
            }
            if n == 128:
                triggers["one_later"] = t["51"]["flips"] / n >= 0.05
            self.assertEqual(d["triggers"], triggers)
            if not b:
                self.assertEqual(any(triggers.values()), "confirm" in report[k])
            if b:
                self.assertEqual(
                    set(report[k]["confirmed"]),
                    {
                        j
                        for j, v in triggers.items()
                        if v and report[k]["screen"]["triggers"][j]
                    },
                )


if __name__ == "__main__":
    unittest.main()
