"""Recompute recorded results without the policy, event filter or scoring functions."""
import argparse
from bisect import bisect_left, bisect_right
import csv
import json
from functools import lru_cache
from statistics import median
from pathlib import Path

import numpy as np
from prepare import AID, SOURCE, prepare
from motor import GRID, simulate

SIZES = [.1, -.15, .3, -.45]
PAIR = {"10+15": (0,1), "10+30": (0,2), "10+45": (0,3),
        "15+30": (1,2), "15+45": (1,3), "30+45": (2,3)}


@lru_cache(maxsize=64)
def read(file):
    with file.open() as f:
        rows = list(csv.DictReader(f))
    return {k: [float(r[k]) for r in rows] for k in rows[0] if
            k == "t" or k.startswith(("angle_", "command_"))}


def steps(file, joint):
    data = read(file)
    t = data["t"]
    q = data["angle_"+joint]
    u = data["command_"+joint]
    for i in range(1, len(t)):
        clock, d = t[i], u[i]-u[i-1]
        if abs(d) < .08 or clock-t[0] < .1 or t[-1]-clock < .26:
            continue
        before = u[bisect_left(t, clock-.1):i]
        after = u[i:bisect_right(t, clock+.26)]
        if max(before)-min(before) >= .002 or max(after)-min(after) >= .002:
            continue
        if t[bisect_left(t, clock+.25)] > clock+.26:
            continue
        origin = median(q[bisect_left(t, clock-.05):i])
        out = []
        for tick in range(1, 26):
            at = clock + .01*tick
            k = bisect_left(t, at)
            f = (at-t[k-1])/(t[k]-t[k-1])
            value = q[k-1]*(1-f) + q[k]*f
            out.append((value-origin)*(1 if d>0 else -1))
        yield d, out


def find(condition, pose, task):
    if condition == "leader0":
        tag = {"steps":"bigsteps", "small":"smallsteps", "random1":"bigrandom1"}[task]
        return AID / "hardware/logs_leader2" / f"so101leader_{pose}_{tag}.csv"
    return AID / "hardware/logs_2026_12_15/manual" / (condition[:-3]+"_logs") / f"{pose}_{task}.csv"


def audit(folder):
    prepare()
    # Use direct squared residuals instead of the matrix-product distance identity.
    traces = [np.vstack([simulate(abs(a), f, GRID) for f in (False, True)]) for a in SIZES]
    all_paths = {AID/f["path"] for f in SOURCE["files"] if f["path"].endswith(".csv")}
    seen = set()
    for dataset in ("recordings", "additional"):
        with (folder / (dataset+".csv")).open() as f:
            rows = list(csv.DictReader(f))
        n = 0
        for r in rows:
            condition, pose, joint = r["case"].split("-")
            src = [find(condition, pose, t) for t in ["small", "steps"]]
            seen.update(src)
            cal = [e for path in src for e in steps(path, joint)]
            first = [next(v for d,v in cal if abs(d-a) <= .002) for a in SIZES]
            if dataset == "recordings":
                test = [find(condition, pose, "random1")]
            else:
                test = sorted(p for p in all_paths if p.parent.name == condition[:-3]+"_heldout_a"
                              and p.name.startswith(pose+"_"))
                assert len(test) == 2
            assert set(test).isdisjoint(src)
            seen.update(test)
            events = [e for p in test for e in steps(p, joint)]
            assert len(events) == int(r["target_steps"])
            n += len(events)
            size = np.abs([v for v,_ in events])
            truth = np.array([a for _,a in events])
            residual = [((a-b)**2).sum(axis=1) for a,b in zip(traces, first, strict=True)]
            for name, (i,j) in PAIR.items():
                error = residual[i]+residual[j]
                idx = int(r["fit_"+name])
                assert error[idx]-error.min() < 1e-10
                par = GRID[idx % len(GRID)]
                pred = simulate(size, idx >= len(GRID), np.tile(par, (len(events),1)))
                score = 1000*np.linalg.norm(pred-truth)/np.sqrt(truth.size)
                assert abs(score-float(r["mrad_"+name])) < 1e-6
        print(dataset, n, "steps", len(rows)*6, "pair fits and errors verified")
    assert seen == all_paths


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("folder", type=Path, nargs="?", default="results")
    audit(args.parse_args().folder)
