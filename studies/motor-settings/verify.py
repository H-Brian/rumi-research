"""Audit the public tables with Python's standard library. --local adds raw rescoring."""
import argparse
import bisect
import csv
import hashlib
import json
import math
from pathlib import Path
from statistics import mean, median

ROOT = Path(__file__).resolve().parent
JOINTS = "shoulder_pan shoulder_lift elbow_flex wrist_flex wrist_roll gripper".split()
CONDITIONS = ("leader0", "leader254", "follower254")
POSES = ("mid", "high", "side")
METHODS = ("standard", "midpoint", "direct", "trees", "register", "delay", "curve")


def near(a, b):
    assert math.isclose(float(a), float(b), abs_tol=1e-8, rel_tol=1e-10), (a, b)


def decisions(data, record):
    unique = {(r["condition"], r["pose"], r["joint"]): r for r in data}
    assert len(data) == len(unique) == 54
    assert set(unique) == {(c, p, j) for c in CONDITIONS for p in POSES for j in JOINTS}
    for (s, _, j), r in unique.items():
        assert r["fast_expected"] == str(int(s == "leader0" and j != "shoulder_lift"))
        assert r["fast_trees"] == str(int(float(r["fast_probability"]) > 0.5))
        assert r["fast_standard"] == "0"
    for k in ("calibration_steps", "test_steps"):
        assert sum(int(r[k]) for r in data) == record[k]
    for m in METHODS[:4]:
        key = "fast_"+m
        a = record["accuracy"][m]
        good = [r for r in data if r[key] == r["fast_expected"]]
        fast = sum(int(r[key]) for r in good)
        assert (len(good), fast, len(good)-fast) == (a["correct"], a["fast_correct"], a["standard_correct"])
        near((fast/15 + (len(good)-fast)/39)/2, a["balanced_accuracy"])
        bad = {(r["condition"], r["pose"]) for r in data if r[key] != r["fast_expected"]}
        assert 9-len(bad) == a["exact_maps"]
        paired = [(j, p) for j in JOINTS for p in POSES
                  if unique["leader0", p, j][key] == str(int(j != "shoulder_lift"))
                  and unique["leader254", p, j][key] == "0"]
        assert sum(j != "shoulder_lift" for j, _ in paired) == a["fast_to_standard"]
        assert sum(j == "shoulder_lift" for j, _ in paired) == a["unchanged_standard"]
        assert sum(all((j, p) in paired for j in JOINTS) for p in POSES) == a["exact_pairs"]
    err = record["transfer_mrad"]
    for m in METHODS:
        for s in (*CONDITIONS, "overall"):
            near(mean(float(r[m+"_mrad"]) for r in data if s in ("overall", r["condition"])), err[m][s])
    ref = min((m for m in METHODS if m not in ("trees", "register")), key=lambda m: err[m]["overall"])
    assert ref == record["best_control"]
    counts = record["accuracy"]
    a = counts["trees"]
    gates = dict(standard=a["standard_correct"] >= 36, fast=a["fast_correct"] >= 14,
                 better_balance=a["balanced_accuracy"] > max(counts[m]["balanced_accuracy"]
                                                             for m in ("direct", "midpoint")),
                 transfer_gain=err["trees"]["overall"]/err[ref]["overall"] <= 0.90,
                 no_regression=max(err["trees"][s]-err[ref][s] for s in CONDITIONS) <= 0)
    assert gates == record["gates"]
    return all(gates.values())


def raw_windows(file, joint):
    # Independent CSV and interpolation path. Uses no NumPy to construct targets.
    with (ROOT / "cache" / file).open() as f:
        d = list(csv.DictReader(f))
    ts = [float(r["t"]) for r in d]
    u = [float(r["command_"+joint]) for r in d]
    q = [float(r["angle_"+joint]) for r in d]
    targets = []
    for i in range(1, len(ts)):
        t = ts[i]
        delta = u[i]-u[i-1]
        if abs(delta) < .08 or t-ts[0] < .10 or ts[-1]-t < .26:
            continue
        prior = u[bisect.bisect_left(ts, t-.1):i]
        after = u[i:bisect.bisect_right(ts, t+.26)]
        if max(prior)-min(prior) >= .002 or max(after)-min(after) >= .002:
            continue
        if ts[bisect.bisect_left(ts, t+.25)] > t+.26:
            continue
        zero = median(q[bisect.bisect_left(ts, t-.05):i])
        def at(clock):
            k = bisect.bisect_left(ts, clock)
            w = (clock-ts[k-1])/(ts[k]-ts[k-1])
            return (q[k-1]*(1-w) + q[k]*w - zero) * (1 if delta > 0 else -1)
        targets.append((abs(delta), [at(t+n*.01) for n in range(1, 26)]))
    return targets


def rescore(primary, extra):
    import numpy as np
    import itertools
    files = json.loads((ROOT / "inputs.json").read_text())["files"]
    paths = {(r["setting"], r["pose"], r["task"]): r["path"] for r in files}
    choices = {}
    for r in primary:
        s, p, j, task = (r[k] for k in ("condition", "pose", "joint", "calibration"))
        cal = raw_windows(paths[s, p, task], j)
        targets = raw_windows(paths[s, p, "random1"], j)
        assert len(cal) == int(r["calibration_steps"]) and len(targets) == int(r["test_steps"])
        truth = np.array([x[1] for x in targets])
        with np.load(ROOT / "cache" / "predictions" / f"{task}_{s}_{p}_{j}.npz") as arrays:
            for m in METHODS:
                near(np.sqrt(np.mean((arrays[m]-truth)**2))*1000, r[m+"_mrad"])
        if task == "steps":
            choices[s, p, j] = r
    # Rebuild follow-up predictions independently using the published grid indices.
    grid = list(itertools.product([0, 5, 10, 15, 20, 30], [22, 35, 55, 85, 130, 200, 300],
                                  [.55, .9, 1.4], [30, 60, 120, 240, 480, 960, 1920], [2, 4, 7, 11]))
    extra_paths = {(e["setting"], e["pose"], e["group"]): e["path"]
                   for e in json.loads((ROOT / "extra_inputs.json").read_text())}
    for r in extra:
        s, p, j = r["condition"], r["pose"], r["joint"]
        targets = raw_windows(extra_paths[s, p, r["group"]], j)
        assert len(targets) == int(r["test_steps"])
        for name, key in [("trees", "fast_trees"), ("register", "fast_expected")]:
            fit = choices[s, p, j]
            assert r[key] == fit[key]
            fast = int(r[key])
            delay, freq, damping, drive, vmax = grid[int(fit["grid_fast" if fast else "grid_standard"])]
            accel = 25400*math.tau/4096 * (100 if fast else 1)
            sq = []
            for size, truth in targets:
                half, x, v = math.sqrt(size/accel), 0., 0.
                for i in range(1, 251):
                    t = max(0, i-delay)*.001
                    goal = (0.5*accel*t**2 if t < half else size-0.5*accel*max(0, 2*half-t)**2)
                    a = freq**2*(goal-x)-2*damping*freq*v
                    v = min(vmax, max(-vmax, v+.001*min(drive, max(-drive, a))))
                    x += .001*v
                    if i%10 == 0:
                        sq.append((x-truth[i//10-1])**2)
            near(1000*math.sqrt(mean(sq)), r[name+"_mrad"])
    print("Recomputed 756 primary/stress errors and 108 additional errors from source readings")


def verify(folder, local=False):
    assert __debug__
    for filename in ["RUN.sha256", "PLAN.sha256", "FOLLOWUP.sha256"]:
        for line in (ROOT / filename).read_text().splitlines():
            digest, path = line.split()
            assert hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == digest
    with (folder / "scores.csv").open() as f:
        primary = list(csv.DictReader(f))
    with (folder / "extra.csv").open() as f:
        extra = list(csv.DictReader(f))
    report = json.loads((folder / "summary.json").read_text())
    assert report["plan_sha256"] == (ROOT / "PLAN.sha256").read_text().split()[0]
    assert report["simulation_correct"] == sum(report["synthetic_by_class"])
    assert len(primary) == 108 and len(extra) == 54
    for task in ["steps", "small"]:
        data = [r for r in primary if r["calibration"] == task]
        result = decisions(data, report[task])
        if task == "steps":
            assert result == report["advance"]
            print("Primary decision disagreements between ML and midpoint",
                  sum(r["fast_trees"] != r["fast_midpoint"] for r in data))
    for label, block in [("initial", primary[:54]), ("additional", extra)]:
        mismatch = [r for r in block if r["fast_trees"] != r["fast_expected"]]
        wins = sum(float(r["trees_mrad"]) < float(r["register_mrad"]) for r in mismatch)
        print(label, "disagreements with documented settings", len(mismatch), "lower error", wins)
        for part in (block, mismatch):
            print(len(part), "rows", [round(mean(float(r[k+"_mrad"]) for r in part), 4)
                                     for k in ("trees", "register")])
    if local:
        rescore(primary, extra)
    print("Verified. Advance", report["advance"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path, default="results", nargs="?")
    parser.add_argument("--local", action="store_true")
    args = parser.parse_args()
    verify(args.folder, args.local)
