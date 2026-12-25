"""Read the published pair rows and independently recompute the cross-engine checks."""

import csv
import itertools
import json
import statistics
import unittest
from pathlib import Path

with open("pairs.csv") as f:
    rows = list(csv.DictReader(f))
report = json.loads(Path("results.json").read_text())
results = report["settings"]
kinds = ("random", "closer")
seeds = (17, 29, 43)
settings = ("mj_rk4", "dr_rk3", "mj_e10", "dr_e10", "mj_e1", "dr_e1")


def block(name, kind, seed=0):
    return [
        r
        for r in rows
        if r["setting"] == name
        and r["kind"] == kind
        and (not seed or int(r["seed"]) == seed)
    ]


def hits(records, key, t=32):
    return sum(int(r[key]) <= t for r in records)


def revr(r):
    return (
        float(r["moving_mm"]) > 0.1
        and float(r["rest_mm"]) < -0.1
        and float(r["early_gain_mm"]) >= 5
    )


class Study(unittest.TestCase):
    def test_design(self):
        keys = [
            (
                x["setting"],
                x["kind"],
                int(x["seed"]),
                int(x["scene"]),
                int(x["initial"]),
            )
            for x in rows
        ]
        self.assertEqual(
            keys, list(itertools.product(settings, kinds, seeds, range(32), range(2)))
        )
        self.assertEqual(len(set(report["networks_sha256"].values())), 6)
        self.assertEqual({(r["old_early"], r["old_late"]) for r in rows}, {("0", "8")})

    def test_calibration(self):
        d = report["calibration"]
        self.assertLess(d["position_m"], 1e-9)
        self.assertLess(d["inertia_kg_m2"], 1e-9)
        self.assertLess(d["acceleration_rad_s2"], 1e-7)
        for v in results.values():
            self.assertLess(v["max_abs_elbow_rad_at_samples"], 3)

    def test_scoring(self):
        for name, kind in itertools.product(settings, kinds):
            rec = block(name, kind)
            d = results[name]["pooled"][kind]
            for b, p in (("before", "early"), ("after", "late")):
                for t in (32, 48):
                    self.assertEqual(hits(rec, b, t), d[f"{p}_{20 * t}"])
            self.assertEqual(hits(rec, "same", 48), d["unchanged_960"])
            self.assertEqual(sum(revr(x) for x in rec), d["reversal"])
            self.assertEqual(sum(float(x["moving_mm"]) > 0.1 for x in rec), d["away"])
            self.assertEqual(
                sum(float(x["moving_mm"]) < -0.1 for x in rec), d["toward"]
            )
            self.assertEqual(
                sum(float(x["rest_mm"]) < -0.1 for x in rec), d["rest_toward"]
            )
            delays = [
                20 * (int(r["after"]) - int(r["before"]))
                for r in rec
                if "99" not in (r["after"], r["before"])
            ]
            self.assertEqual(statistics.median(delays), d["median_delay_ms"])

    def test_advance_rules(self):
        for name in settings:
            motion, timing, training = True, True, True
            for seed in seeds:
                a, b = [block(name, k, seed) for k in kinds]
                margin = hits(a, "before") - hits(a, "after")
                good = sum(
                    min(float(x["early_gain_mm"]), float(x["late_gain_mm"])) >= 5
                    for x in a
                )
                reliable = [
                    sum(float(x["early_gain_mm"]) >= 5 for x in r) for r in (a, b)
                ]
                motion &= sum(map(revr, a)) / 64 >= 0.95
                timing &= (
                    hits(a, "same", 48) / 64 >= 0.8
                    and good / 64 >= 0.8
                    and margin / 64 >= 0.15
                )
                training &= (reliable[0] - reliable[1]) / 64 >= 0.2
            self.assertEqual(
                results[name]["decisions"],
                {"timing": timing, "motion": motion, "training_coverage": training},
            )

    def test_paired_disagreements(self):
        for i, name in enumerate(settings):
            for kind in kinds:
                a = block(name, kind)
                for ref, key in [
                    (settings[i - i % 2], "vs_mujoco_in_pair"),
                    (settings[0], "vs_parent"),
                ]:
                    b = block(ref, kind)
                    d = results[name][key][kind]
                    for s, col in (("before", "early"), ("after", "late")):
                        self.assertEqual(
                            sum(
                                (int(x[s]) <= 32) != (int(y[s]) <= 32)
                                for x, y in zip(a, b, strict=True)
                            ),
                            d[f"changed_{col}_640"],
                        )
                    self.assertEqual(
                        sum(
                            any(x[j] != y[j] for j in ("before", "after", "same"))
                            for x, y in zip(a, b, strict=True)
                        ),
                        d["changed_any_reach_tick"],
                    )

    def test_boundary_review_after_scoring(self):
        # Descriptive follow-up to the locked 640 ms test. No rescoring.
        for i in (0, 1):
            ref = block(settings[i], "random")
            for offset, count in [(2, 17), (4, 1)]:
                alt = block(settings[i + offset], "random")
                flips = [
                    (int(x["after"]), int(y["after"]))
                    for x, y in zip(ref, alt, strict=True)
                    if (int(x["after"]) <= 32) != (int(y["after"]) <= 32)
                ]
                self.assertEqual(flips, [(32, 33)] * count)

    def test_main_reproduction(self):
        self.assertTrue(
            report["primary_motion_repeated"] and report["primary_timing_stable"]
        )
        for name in settings[:2]:
            r = block(name, "random")
            self.assertEqual(
                (hits(r, "before"), hits(r, "after"), hits(r, "after", 48)),
                (192, 166, 192),
            )
            self.assertEqual(sum(map(revr, r)), 192)
            self.assertFalse(results[name]["decisions"]["timing"])
            self.assertFalse(results[name]["decisions"]["training_coverage"])
        for k in kinds:
            self.assertEqual(
                results["dr_rk3"]["vs_parent"][k]["changed_any_reach_tick"], 0
            )


if __name__ == "__main__":
    unittest.main()
