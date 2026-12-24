"""Fit on two selected moves and measure transfer to unseen movements."""
import csv
import json
import platform
from time import perf_counter
import numpy as np
import sklearn

from prepare import CACHE, RESULT, prepare, digest
from planner import (NAMES, PAIRS, FAST, SEED, actions, fit_all,
                     population, score_sim, check_lock, train)
import recorded


def interval(err, control, cluster_size):
    # Both are per-motor losses, paired within whole-arm parameter draw.
    pairs = np.column_stack([err, control]).reshape(-1, cluster_size, 2).mean(1)
    rng = np.random.default_rng(24122505)
    blocks = rng.integers(len(pairs), size=(2000, len(pairs)))
    a, b = pairs[blocks].mean(1).T
    return np.percentile(100*(1-a/b), [2.5, 97.5]).tolist()


def report(key, ids, fast, fits, errors, counts, learned, info, locked, cluster=0):
    n = len(ids)
    assert fits.shape == errors.shape == (n, 6)
    assert len(set(ids)) == n and np.isfinite(errors).all()
    assert np.all((0 <= fits) & (fits < len(FAST)))
    correct = FAST[fits] == fast[:, None]
    pick = dict(learned=learned, information=info, fixed=np.full(n, locked["fixed_index"]),
                largest=np.full(n, 5), widest=np.full(n, 2),
                same_opening=np.full(n, locked["same_opening_index"]),
                hindsight=errors.argmin(1))
    rows = np.arange(n)
    loss, acc = {}, {}
    for method, choices in pick.items():
        loss[method] = errors[rows, choices]
        acc[method] = correct[rows, choices].mean()
    loss["random"] = errors.mean(1)
    acc["random"] = correct.mean()
    means = {k: float(v.mean()) for k, v in loss.items()}
    methods = ["fixed", "information", "largest", "widest", "same_opening", "random"]
    ref = min(methods, key=means.get)
    outcome = dict(n=n, targets=int(sum(counts)), methods_mrad=means,
                   correct_rate={m: float(a) for m, a in acc.items()},
                   fixed_mrad=errors.mean(0).tolist(),
                   pair_counts={m: np.bincount(pick[m], minlength=6).tolist()
                                for m in ("learned", "information")},
                   best_control=ref, gain_pct=100*(1-means["learned"]/means[ref]))
    delta = loss["learned"] - loss["fixed"]
    outcome["versus_fixed"] = [int(np.sum(x)) for x in (delta < 0, delta == 0, delta > 0)]
    if cluster:
        ci = interval(loss["learned"], loss[ref], cluster)
        outcome.update(interval_pct=ci, passes=bool(outcome["gain_pct"] >= 10 and ci[0] > 0
                          and acc["learned"] + .02 >= acc[ref]))
    else:
        outcome["passes"] = means["learned"] <= means["fixed"]
    with (RESULT / (key+".csv")).open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["case", "fast", "target_steps", "learned", "information",
                    *["fit_"+p for p in NAMES], *["mrad_"+p for p in NAMES]])
        for k in range(n):
            w.writerow([ids[k], int(fast[k]), counts[k], learned[k], info[k],
                        *fits[k], *[f"{v:.9f}" for v in errors[k]]])
    print(key, json.dumps(outcome), flush=True)
    return outcome


def main():
    start = perf_counter()
    prepare()
    tree, info, bank, lock, times = train()
    check_lock(lock)
    print("Policy and control choices reproduced", flush=True)
    def decide(x):
        # Policies make their decisions before fitting the six alternatives for scoring.
        learned = actions(tree, x)
        engineering = actions(info, x)
        fits = fit_all(x, bank)
        return learned, engineering, fits
    results = {}
    x, y, truth = population(2048, SEED+2)
    learned, physics, fits = decide(x)
    errors = score_sim(fits, y)
    results["motors"] = report("motors", list(range(2048)), truth, fits, errors,
                                [4]*2048, learned, physics, lock, 1)
    arms = np.loadtxt(CACHE/"arms.csv", delimiter=",")
    assert arms.shape == (576, 203) and np.isfinite(arms).all()
    np.testing.assert_array_equal(arms[:, 0], np.repeat(np.arange(1, 97), 6))
    np.testing.assert_array_equal(arms[:, 1], np.tile(np.arange(1, 7), 96))
    assert np.all(arms[:, 2].reshape(6, 16, 6).sum(1) == 8)
    vals = arms[:, 3:].reshape(576, 8, 25)
    learned, physics, fits = decide(vals[:, :4])
    ids = [f"{int(a)}-{int(j)}" for a,j in arms[:, :2]]
    results["arms"] = report("arms", ids, arms[:, 2].astype(bool), fits,
                             score_sim(fits, vals[:, 4:]), [4]*576, learned, physics, lock, 6)
    ids, x, truth, prior, extra = recorded.calibration()
    learned, physics, fits = decide(x)
    for name, targets, i in [("recordings", prior, 0), ("additional", extra, 18)]:
        values, counts = recorded.score(fits[i:], targets)
        results[name] = report(name, ids[i:], truth[i:], fits[i:], values, counts,
                               learned[i:], physics[i:], lock)
    times["python_total_s"] = perf_counter()-start
    data = dict(advance=all(s["passes"] for s in results.values()), results=results,
                plan_sha256=lock["plan"], choice_sha256=digest(RESULT/"locked.json"),
                timing=times, python=platform.python_version(), numpy=np.__version__,
                sklearn=sklearn.__version__)
    (RESULT/"summary.json").write_text(json.dumps(data, indent=2, allow_nan=False)+"\n")
    print("Advance", data["advance"])


if __name__ == "__main__":
    main()
