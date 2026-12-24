"""Recount the public results independently. --local also rescores private cache arrays."""
import argparse
import bisect
import csv
import hashlib
import json
import math
import statistics as stats
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SIMPLE = ["hold", "command", "lag", "physics", "physics_bias"]
AI = ["t0", "hybrid"]
ALL = SIMPLE + AI + ["native"]
ARMS = ["follower", "leader"]


def near(a, b):
    assert math.isclose(float(a), float(b), rel_tol=1e-10, abs_tol=1e-9), (a, b)


def rms(xs):
    return math.sqrt(stats.mean(x*x for x in xs))


def check_arrays(rows, files):
    import numpy as np
    cache = ROOT / "cache"
    for path in files:
        arm, _, group = path.parent.name.split("_")
        with (cache / "actuatorid" / path).open() as f:
            data = list(csv.DictReader(f))
        times = [float(d["t_read"]) for d in data]
        positions = [[float(v)*1000 for k, v in d.items() if k.startswith("angle_")]
                     for d in data]
        grid_y = [positions[bisect.bisect_right(times, k/64)-1] for k in range(1, 257)]
        truth = grid_y[192:]
        issued = [float(d["t"]) for d in data]
        commands = [[float(v)*1000 for k, v in d.items() if k.startswith("command_")]
                    for d in data]
        u = [commands[bisect.bisect_right(issued, k/64)-1] for k in range(1, 257)]
        assert all(any(u[t][j] != u[t-1][j] for t in range(192, 256)) for j in range(6))
        lags = [min(range(17), key=lambda k: sum((grid_y[t][j]-u[t-k][j])**2
                                                for t in range(16, 192))) for j in range(6)]
        lag = [[u[t-lags[j]][j] for j in range(6)] for t in range(192, 256)]
        with np.load(cache / "work" / f"{arm}_{path.stem}.npz") as arrays:
            assert sorted(arrays.files) == sorted(ALL)
            np.testing.assert_array_equal(arrays["hold"], [grid_y[191]] * 64)
            np.testing.assert_array_equal(arrays["command"], u[192:])
            np.testing.assert_array_equal(arrays["lag"], lag)
            for method in ALL:
                rec = rows[arm, group, path.stem, method]
                forecast = arrays[method].tolist()
                errors = [[p-y for p, y in zip(pose, goal, strict=True)]
                          for pose, goal in zip(forecast, truth, strict=True)]
                near(rec["rmse"], rms(x for row in errors for x in row))
                near(rec["endpoint"], rms(errors[-1]))
                for name, col in zip(list(rec)[7:], zip(*errors), strict=True):
                    near(rec[name], rms(col))


def run(folder, local):
    inputs = json.loads((ROOT / "inputs.json").read_text())
    summary = json.loads((folder / "summary.json").read_text())
    repl = json.loads((folder / "replication.json").read_text())
    plan = hashlib.sha256((ROOT / "PLAN.md").read_bytes()).hexdigest()
    assert plan == summary["plan_sha256"] == repl["plan_sha256"]
    assert plan == (ROOT / "PLAN.sha256").read_text().split()[0]
    for key, ref in repl["expected_rounded_mrad"].items():
        assert [round(x, 1) for x in repl["native_mrad"][key]] == ref
    files = [Path(e["path"]) for e in inputs["files"] if e["path"].endswith(".csv")]
    with (folder / "scores.csv").open() as f:
        raw = list(csv.DictReader(f))
    rows = {(r["arm"], r["split"], r["log"], r["method"]): r for r in raw}
    assert len(raw) == len(rows) == 192 and len(files) == 24
    for path in files:
        arm, _, group = path.parent.name.split("_")
        for m in ALL:
            row = rows[arm, group, path.stem, m]
            assert list(row)[7:] == repl["columns"][1:]
            near(row["rmse"], rms(float(row[k]) for k in repl["columns"][1:]))
            assert 0 <= float(row["endpoint"]) <= 8*float(row["rmse"])
    for m, ms in summary["median_ms"].items():
        near(ms, stats.median(float(r["ms"]) for r in raw if r["method"] == m))
    passed = {m: True for m in AI}
    for arm in ARMS:
        def values(group, m, k="rmse"):
            s = {log: float(r[k]) for (a, g, log, method), r in rows.items()
                 if (a, g, method) == (arm, group, m)}
            assert len(s) == 6
            return s

        ref = min(SIMPLE, key=lambda m: sum(values("b", m).values()))
        assert ref == summary[arm]["baseline"]
        for m in ALL:
            passes = True
            for group in "bc":
                score, base = values(group, m), values(group, ref)
                endpoint = stats.mean(values(group, m, "endpoint").values())
                endpoint_ok = endpoint <= stats.mean(values(group, ref, "endpoint").values())
                wins = sum(score[k] < base[k] for k in score)
                gain = 100 * (sum(base.values())-sum(score.values())) / sum(base.values())
                result = summary[arm]["methods"][m][group]
                near(result["mean_mrad"], stats.mean(score.values()))
                near(result["end_mrad"], endpoint)
                near(result["reduction_pct"], gain)
                assert result["wins"] == wins and result["endpoint_ok"] == endpoint_ok
                passes &= endpoint_ok and ((wins >= 4 and gain >= 10) if group == "b" else gain > 0)
            if m in AI:
                assert passes == summary[arm]["methods"][m]["passes_arm"]
                passed[m] &= passes
    assert passed == summary["advance"]
    for method, other in [("t0", "lag"), ("hybrid", "physics_bias")]:
        for split in "bc":
            margins = [float(r["rmse"]) - float(rows[a, g, name, other]["rmse"])
                       for (a, g, name, m), r in rows.items() if g == split and m == method]
            assert len(margins) == 12
            print(method, "vs", other, split, "wins", sum(x < 0 for x in margins),
                  "ties", margins.count(0), "out of", len(margins))
    if local:
        check_arrays(rows, files)
    print("Verified all 192 rows, native table, paired comparisons and decisions", passed)
    if local:
        print("Recomputed all errors from cached predictions and raw timestamped positions")


if __name__ == "__main__":
    assert __debug__
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", default="results", nargs="?", type=Path)
    parser.add_argument("--local", action="store_true")
    args = parser.parse_args()
    run(args.folder, args.local)
