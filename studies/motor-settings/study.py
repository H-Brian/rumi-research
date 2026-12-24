"""Run the frozen simulation-to-recording pilot. Writes summaries, never source rows."""
import csv
import json
import time
import platform
from statistics import mean

import numpy as np
import sklearn

from inputs import ROOT, CONDITIONS, POSES, JOINTS, prepare
from motor import GRID, simulate, fit, identify, train, synthetic, TICKS, bank
from responses import windows

SELECTORS = ("standard", "midpoint", "direct", "trees")
CONTROLS = ("standard", "midpoint", "direct", "delay", "curve")
ALL = (*SELECTORS, "register", "delay", "curve")
OUT = ROOT / "out"
LOCAL = ROOT / "cache" / "predictions"


def expected(setting, joint):
    # Label and diagnostic only. Excluded from fit and classifier features.
    return setting == "leader0" and joint != "shoulder_lift"


def calibrate(model, size, motion):
    start = time.perf_counter()
    prob, mid = identify(model, size, motion)
    classified = time.perf_counter()
    indices, chosen = fit(size, motion)
    fitted = time.perf_counter()
    candidates = TICKS[None, :] > (np.arange(26)/100)[:, None]
    mse = ((size[None, :, None]*candidates[:, None, :] - motion)**2).mean((1, 2))
    delay = candidates[int(mse.argmin())]
    curve = (motion / size[:, None]).mean(0)
    rules = dict(standard=False, midpoint=mid, direct=chosen, trees=prob > 0.5)
    times = [(classified-start)*1000, (fitted-classified)*1000]
    return prob, rules, indices, delay, curve, times


def predict(sizes, indices, delay, curve):
    """No future angles, file name or register setting are arguments."""
    params = np.repeat(GRID[indices], len(sizes), axis=0)
    profiles = np.repeat([False, True], len(sizes))
    predicted = simulate(np.tile(sizes, 2), profiles, params)
    normal, fast = np.split(predicted, 2)
    return normal, fast, sizes[:, None]*delay, sizes[:, None]*curve


def evaluate(model, task, setting, pose):
    calibration = windows(setting, pose, task)
    fits = [calibrate(model, *events) for events in calibration]
    # Finish every fit on this file before opening its separate transfer recording.
    targets = windows(setting, pose, "random1")
    for joint, cal, model_fit, target in zip(JOINTS, calibration, fits, targets, strict=True):
        sizes, truth = target
        prob, rules, indices, delay, curve, times = model_fit
        normal, fast, lagged, average = predict(sizes, indices, delay, curve)
        label = expected(setting, joint)
        output = {m: (fast if mode else normal)
                  for m, mode in {**rules, "register": label}.items()}
        output.update(delay=lagged, curve=average)
        assert all(pred.shape == truth.shape and np.isfinite(pred).all()
                   for pred in output.values())
        np.savez(LOCAL / f"{task}_{setting}_{pose}_{joint}.npz", **output)
        row = dict(calibration=task, condition=setting, pose=pose, joint=joint,
                   calibration_steps=len(cal[0]), test_steps=len(sizes),
                   fast_expected=int(label), fast_probability=prob,
                   **{"fast_"+m: int(v) for m, v in rules.items()},
                   grid_standard=indices[0], grid_fast=indices[1],
                   identify_ms=times[0], fit_both_ms=times[1])
        for name in ALL:
            row[name+"_mrad"] = float(1000*np.sqrt(np.mean((output[name]-truth)**2)))
        yield row


def recognition(rows, method):
    hits = [sum(r["fast_expected"] == r["fast_"+method] == k for r in rows)
            for k in (0, 1)]
    rates = [hits[k]/sum(r["fast_expected"] == k for r in rows) for k in (0, 1)]
    exact = sum(all(r["fast_expected"] == r["fast_"+method] for r in rows
                    if r["condition"] == s and r["pose"] == p) for s in CONDITIONS for p in POSES)
    switches, stable, exact_changes = 0, 0, 0
    for p in POSES:
        flags = {(r["condition"], r["joint"]): r["fast_"+method] for r in rows if r["pose"] == p}
        down = sum(flags["leader0", j] == 1 and flags["leader254", j] == 0
                   for j in JOINTS if j != "shoulder_lift")
        same = flags["leader0", "shoulder_lift"] == flags["leader254", "shoulder_lift"] == 0
        switches += down
        stable += int(same)
        exact_changes += int(down == 5 and same)
    return dict(standard_correct=hits[0], fast_correct=hits[1], correct=sum(hits),
                balanced_accuracy=mean(rates), exact_maps=exact,
                fast_to_standard=switches, unchanged_standard=stable, exact_pairs=exact_changes)


def summary(rows):
    assert len(rows) == 54 and sum(r["fast_expected"] for r in rows) == 15
    accuracy = {m: recognition(rows, m) for m in SELECTORS}
    errors = {m: {s: mean(r[m+"_mrad"] for r in rows if s in ("overall", r["condition"]))
                  for s in ("overall", *CONDITIONS)} for m in ALL}
    best = min(CONTROLS, key=lambda m: errors[m]["overall"])
    a = accuracy["trees"]
    gate = dict(standard=a["standard_correct"]/39 >= 0.9, fast=a["fast_correct"]/15 >= 0.9,
                better_balance=all(a["balanced_accuracy"] > accuracy[m]["balanced_accuracy"]
                                   for m in ("midpoint", "direct")),
                transfer_gain=errors["trees"]["overall"] <= 0.9*errors[best]["overall"],
                no_regression=all(errors["trees"][s] <= errors[best][s] for s in CONDITIONS))
    return dict(accuracy=accuracy, transfer_mrad=errors, best_control=best, gates=gate,
                calibration_steps=sum(r["calibration_steps"] for r in rows),
                test_steps=sum(r["test_steps"] for r in rows),
                mean_identify_ms_per_log=sum(r["identify_ms"] for r in rows)/9,
                mean_grid_fit_ms_per_log=sum(r["fit_both_ms"] for r in rows)/9)


def main():
    assert __debug__, "Run without -O"
    plan = prepare()
    OUT.mkdir(exist_ok=True)
    LOCAL.mkdir(parents=True, exist_ok=True)
    start = time.perf_counter()
    model = train()
    trained = time.perf_counter()
    x, y = synthetic(1000, 24122027)
    pred = model.predict(x)
    info = dict(plan_sha256=plan, python=platform.python_version(), numpy=np.__version__,
                sklearn=sklearn.__version__, training_seconds=trained-start,
                simulation_correct=int((y == pred).sum()), simulation_n=len(y),
                synthetic_by_class=[int(((pred == y) & (y == kind)).sum()) for kind in [0, 1]])
    print("Simulation check", info, flush=True)
    rows = []
    for task in ("steps", "small"):
        bank.cache_clear()
        block = []
        for s in CONDITIONS:
            for p in POSES:
                block.extend(evaluate(model, task, s, p))
        rows.extend(block)
        info[task] = summary(block)
    info["advance"] = all(info["steps"]["gates"].values())
    info["elapsed_seconds"] = time.perf_counter() - start
    with (OUT / "scores.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    (OUT / "summary.json").write_text(json.dumps(info, indent=2, allow_nan=False) + "\n")
    print("Advance", info["advance"])


if __name__ == "__main__":
    main()
