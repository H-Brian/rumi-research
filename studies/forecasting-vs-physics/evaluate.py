"""Run paired forecasts after the native replication checks. Keep arrays locally."""
import csv
import json
import platform
import time
from statistics import median

import numpy as np
import onnxruntime as ort

from get_inputs import verify
from predict import SIMPLE, NEURAL, methods, session, synthetic
from replay import H, WORK, OUT, NAMES, ARMS, features, latest, recordings, read, replicate, rms, simulated


def measure(func, repeats):
    timings = []
    for _ in range(repeats):
        begin = time.perf_counter_ns()
        pred = func()
        timings.append((time.perf_counter_ns() - begin) / 1e6)
    assert pred.shape == (64, 6) and np.isfinite(pred).all()
    return pred, median(timings)


def once(model, arm, group, path):
    a = read(path)
    u, hist, _, _ = features(a)
    sim_ms, sim = simulated(arm, path, "grid")
    _, native = simulated(arm, path, "prefix")
    assert sim.shape == (256, 6)
    np.testing.assert_array_equal(sim[0], hist[0])
    predictions, ms = {}, {}
    calls = methods(model, hist*1000, u*1000, sim*1000)
    for name, fn in calls.items():
        if name not in NEURAL:
            fn()  # warm simple operations, model warmed on synthetic data
        pred, runtime = measure(fn, 1 if name in NEURAL else 11)
        if name in ("physics", "physics_bias", "hybrid"):
            runtime += sim_ms
        predictions[name], ms[name] = pred, runtime
    # Native timing is a sensitivity check. Its matched row indices are for scoring.
    ridx = latest(a[:, 13])[H:]
    assert np.all(a[ridx, 13] > 3)
    predictions["native"] = 1000 * native[ridx]
    truth = 1000 * a[ridx, 7:13]
    # Local only for independent rescoring. No raw angles in the published outputs.
    np.savez(WORK / f"{arm}_{path.stem}.npz", **predictions)
    for name, pred in predictions.items():
        d = pred - truth
        yield dict(arm=arm, split=group, log=path.stem, method=name,
                   rmse=rms(d), endpoint=rms(d[-1]), ms=ms.get(name, ""),
                   **dict(zip(NAMES, rms(d, 0), strict=True)))


def summarize(rows):
    report = {}
    for arm in ARMS:
        def scores(name, group, metric="rmse"):
            chosen = sorted((r["log"], r[metric]) for r in rows if
                            (r["arm"], r["split"], r["method"]) == (arm, group, name))
            assert len(chosen) == len(set(k for k, _ in chosen)) == 6
            return np.array([v for _, v in chosen])

        ref = min(SIMPLE, key=lambda m: scores(m, "b").mean())
        block = report[arm] = {"baseline": ref, "methods": {}}
        for method in (*SIMPLE, *NEURAL, "native"):
            lines = block["methods"][method] = {}
            for split in "bc":
                errors, base = scores(method, split), scores(ref, split)
                end = scores(method, split, "endpoint")
                lines[split] = dict(mean_mrad=float(errors.mean()), end_mrad=float(end.mean()),
                                    wins=int((errors < base).sum()),
                                    reduction_pct=float(100*(1-errors.mean()/base.mean())),
                                    endpoint_ok=bool(end.mean() <= scores(ref, split, "endpoint").mean()))
            if method in NEURAL:
                b, c = lines["b"], lines["c"]
                lines["passes_arm"] = (b["reduction_pct"] >= 10 and b["wins"] >= 4 and
                                       c["reduction_pct"] > 0 and b["endpoint_ok"] and c["endpoint_ok"])
    report["advance"] = {m: all(report[arm]["methods"][m]["passes_arm"] for arm in ARMS)
                         for m in NEURAL}
    report["median_ms"] = {m: median(r["ms"] for r in rows if r["method"] == m)
                           for m in (*SIMPLE, *NEURAL)}
    return report


def main():
    assert __debug__, "Run Python without -O"
    plan = verify()
    check = json.loads((OUT / "replication.json").read_text())
    assert check["plan_sha256"] == plan and check["native_mrad"] == replicate()
    model = session()
    test = synthetic(model)
    print("Synthetic check", test, flush=True)
    rows = []
    for arm, group, path in sorted(recordings(), key=lambda rec: (rec[1], rec[0], rec[2])):
        rows.extend(once(model, arm, group, path))
        print("Finished", group, arm, path.stem, flush=True)
    assert len(rows) == 24*8
    with (OUT / "scores.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    summary = summarize(rows)
    summary.update(plan_sha256=plan, synthetic=test, python=platform.python_version(),
                   numpy=np.__version__, onnxruntime=ort.__version__, provider=model.get_providers())
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n")
    print(summary["advance"], summary["median_ms"])


if __name__ == "__main__":
    main()
