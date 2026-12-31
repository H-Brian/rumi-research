"""Audit matched simulation outcomes. Usage: python score.py outcomes.csv > summary.json"""
import csv
import json
import sys

import numpy as np

ENGINES = ("jolt", "builtin")
GROUPS = ("familiar", "new")
BASELINES = ("repeat", "reaim", "fixed", "heuristic", "learned")
METHODS = BASELINES + ("greedy", "memoryless", "adaptive")
HEADER = "engine,id,group,method,first,recovered,seconds".split(",")
N, DRAWS, SEED = 512, 5000, 31122026


def read_trials(stream):
    reader = csv.DictReader(stream)
    if reader.fieldnames != HEADER:
        raise ValueError("Expected columns " + ",".join(HEADER))
    trials = {}
    for row in reader:
        e, i, m = row["engine"], int(row["id"]), row["method"]
        first, saved = int(row["first"]), int(row["recovered"])
        key = (e, i, m)
        if (None in row or e not in ENGINES or not 0 <= i < N or m not in METHODS
                or row["group"] != GROUPS[(i // 2) % 2] or key in trials):
            raise ValueError(f"Invalid or duplicate trial on line {reader.line_num}: {key}")
        if (first, saved) not in ((1, 0), (0, 1), (0, 0)):
            raise ValueError(f"Invalid lift flags for {key}")
        seconds = 2 + 2.25 * (1-first) + 3 * (first+saved) + 10 * (1-first-saved)
        if seconds != float(row["seconds"]):
            raise ValueError(f"Incorrect modeled time for {key}")
        trials[key] = first, saved, seconds
    if len(trials) != N * len(ENGINES) * len(METHODS):
        raise ValueError(f"Incomplete trial grid ({len(trials)} rows)")
    return trials


def totals(rows):
    n = len(rows)
    first, recovered, seconds = map(sum, zip(*rows))
    done = first + recovered
    return dict(n=n, first=first, recovered=recovered, completed=done, resets=n-done,
                first_pct=round(100*first/n, 4),
                recovery_pct=round(100*recovered/(n-first), 4) if first < n else None,
                completion_pct=round(100*done/n, 4), seconds=seconds,
                jobs_h=round(3600*done/seconds, 4))


def compare(stats, baseline, differences, draws):
    a, b = stats["adaptive"], stats[baseline]
    n, gain = len(differences), sum(differences)
    faster = a["completed"]*b["seconds"] > b["completed"]*a["seconds"]
    fewer = b["resets"] > 0 and 5*gain >= b["resets"]
    return dict(baseline=baseline, wins=differences.count(1), losses=differences.count(-1),
                delta_pp=round(100*gain/n, 4),
                ci95_pp=np.percentile(100*draws/n, [2.5, 97.5]).round(4).tolist(),
                reset_reduction_pct=round(100*gain/b["resets"], 4) if b["resets"] else None,
                jobs_h_delta=round(3600*(a["completed"]/a["seconds"]-b["completed"]/b["seconds"]), 4),
                passes=10*gain >= n and fewer and faster)


def report(stream):
    trials = read_trials(stream)
    engines = {}
    for e in ENGINES:
        def scores(ids):
            return {m: totals([trials[e, i, m] for i in ids]) for m in METHODS}

        pooled = scores(range(N))
        def rank(m):
            s = pooled[m]
            return (-s["completed"], -s["completed"]/s["seconds"], m)

        baseline = min(BASELINES, key=rank)
        result = engines[e] = {"baseline": baseline}
        # Use the same layout resamples across engines. Never pool the engines.
        rng = np.random.Generator(np.random.PCG64(SEED))
        all_diff, all_draws = [], np.zeros(DRAWS, dtype=int)
        for g, label in enumerate(GROUPS):
            ids = [i for i in range(N) if (i // 2) % 2 == g]
            stats = scores(ids)
            diff = [sum(trials[e, i, "adaptive"][:2])-sum(trials[e, i, baseline][:2]) for i in ids]
            draws = rng.choice(diff, (DRAWS, len(ids)), replace=True).sum(axis=1)
            result[label] = dict(methods=stats, comparison=compare(stats, baseline, diff, draws))
            all_diff.extend(diff)
            all_draws += draws
        result["all"] = dict(methods=pooled, comparison=compare(pooled, baseline, all_diff, all_draws))
    return dict(engines=engines, passes_both=all(e["all"]["comparison"]["passes"] for e in engines.values()),
                notes=[
                    "Simulation only. Times include modeled overhead. Recovery percentage is conditional on a first miss.",
                    "Highest pooled completions among five baselines per engine, then jobs per hour, then alphabetical name.",
                    f"Descriptive 95% paired bootstrap intervals, {DRAWS} resamples within dimension group, PCG64 seed {SEED}.",
                    "The selected baseline stays fixed across subgroups and resamples. Intervals omit selection and training uncertainty.",
                    "Only pooled comparisons count toward the gate. Require at least 10 percentage points, at least 20% fewer resets, and higher modeled jobs per hour in both engines."
                ])


if __name__ == "__main__":
    with open(sys.argv[1], newline="", encoding="utf-8") as f:
        print(json.dumps(report(f), indent=2, allow_nan=False))
