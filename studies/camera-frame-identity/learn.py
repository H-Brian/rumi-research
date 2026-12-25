"""Deterministic paired offline imitation probes. Exports only per-recording statistics."""

import json
from pathlib import Path

import numpy as np

w = Path("work")
routes = ("saved", "stream", "scoped")
horizon = 6


def examples(path):
    with np.load(path / "data.npz", allow_pickle=False) as a:
        lengths = a["sizes"].tolist()
        n = sum(lengths)
        assert a["state"].shape == a["action"].shape == (n, 54)
        assert a["video"].shape == a["raw"].shape == (n, 192)
        i = np.concatenate(
            [
                np.arange(end - length, end - horizon)
                for end, length in zip(np.cumsum(lengths), lengths, strict=True)
            ]
        )
        state = a["state"][i].astype(float)
        target = a["action"][i + horizon].astype(float) - state
        data = dict(state=state, target=target, rows=n, lengths=lengths)
        for mode in ["raw", "video"]:
            data[mode] = np.column_stack([state, a[mode][i].astype(float) / 255.0])
        assert np.isfinite(state).all() and np.isfinite(target).all()
        return data


def stats(x, y):
    return (len(x), x.sum(0), y.sum(0), x.T @ x, x.T @ y)


def fit(s):
    n, u, v, xx, xy = s
    A = xx - np.outer(u, u) / n
    B = xy - np.outer(u, v) / n
    weights = np.linalg.solve(A + np.eye(len(u)), B)
    return weights, (v - u @ weights) / n


def combine(summaries):
    return tuple(sum(items) for items in zip(*summaries, strict=True))


def predict(train, x):
    b, c = fit(combine(train))
    return x @ b + c


def mae(d):
    return float(np.abs(d).mean())


def assess(bgs, cases, mode, single):
    store = {
        key: {f: stats(v[f], v["target"]) for f in [mode, "state"]}
        for key, v in (bgs | cases).items()
    }
    rows = {}
    for key, rec in bgs.items():
        training = [] if single else [z for z in bgs if z != key]
        assert key not in training
        y = rec["target"]
        s = [store[z][mode] for z in training]
        pred = {r: predict(s + [store[r][mode]], rec[mode]) for r in routes}
        only = predict([store[z]["state"] for z in training + ["scoped"]], rec["state"])
        row = dict(examples=len(y), hold=mae(y), state=mae(y - only))
        for r in routes:
            row[r] = mae(y - pred[r])
            if r != "scoped":
                delta = pred[r] - pred["scoped"]
                row[r + "_prediction_change"] = mae(delta)
                row[r + "_max_abs_change"] = float(np.abs(delta).max())
        rows[key] = row
    av = {
        k: float(np.mean([r[k] for r in rows.values()]))
        for k in ["hold", "state", *routes]
    }
    paired = {}
    for r in (label for label in routes if label != "scoped"):
        gains = np.array([row[r] - row["scoped"] for row in rows.values()])
        change = 100 * (av[r] - av["scoped"]) / av[r]
        wins = int(np.count_nonzero(gains > 1e-12))
        paired[r] = dict(
            error_reduction_rad=av[r] - av["scoped"],
            error_reduction_percent=change,
            improved=wins,
            tied=int(np.count_nonzero(abs(gains) <= 1e-12)),
            worse=int(np.count_nonzero(gains < -1e-12)),
            mean_abs_prediction_change_rad=float(
                np.mean([row[r + "_prediction_change"] for row in rows.values()])
            ),
            max_abs_prediction_change_rad=max(
                row[r + "_max_abs_change"] for row in rows.values()
            ),
            smallest_error_reduction_rad=float(min(gains)),
            largest_error_reduction_rad=float(max(gains)),
            threshold=bool(
                len(rows) >= 10 and wins >= 0.75 * len(rows) and change >= 1.0
            ),
        )
    return dict(error_rad=av, comparisons=paired, folds=rows)


def main():
    allnames = json.loads((w / "training_selection.json").read_text())[
        "accepted_episodes"
    ]
    bgs = {k: examples(w / "background" / k) for k in allnames if k != "episode_007"}
    assert len(bgs) == 19
    cases = {k: examples(w / k) for k in routes}
    for case in cases.values():
        for k in ["state", "target"]:
            assert np.array_equal(cases["scoped"][k], case[k])
    out = dict(
        heldout_episodes=len(bgs),
        heldout_rows=sum(v["rows"] for v in bgs.values()),
        heldout_pairs=sum(len(v["target"]) for v in bgs.values()),
        case_pairs=len(cases["scoped"]["target"]),
        horizon=horizon,
        train_sizes={},
        measurements={},
    )
    for k, v in bgs.items():
        out["train_sizes"][k] = (
            out["heldout_pairs"] - len(v["target"]) + out["case_pairs"]
        )
    for mode in ("video", "raw"):
        for single in (False, True):
            k = mode + ("_only007" if single else "_pooled")
            r = assess(bgs, cases, mode, single)
            print(k, r["error_rad"], r["comparisons"])
            out["measurements"][k] = r
    Path("results/learning.json").write_text(
        json.dumps(out, indent=2, allow_nan=False) + "\n"
    )


if __name__ == "__main__":
    main()
