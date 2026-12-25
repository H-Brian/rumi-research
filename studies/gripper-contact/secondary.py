"""Separate calculation of the simple rules and descriptive checks of event sensitivity."""

import json
from collections import Counter
from pathlib import Path
from statistics import median

import numpy as np

from study import episodes

study = json.loads(Path("results.json").read_text())


def slice_check():
    counts = Counter()
    stats = Counter()
    records = Counter()
    for ep, f, m, x, u, s, _ in episodes():
        if not ep:
            continue
        v = study["folds"][f]["thresholds"]
        y = []
        p = []
        for i in range(4, len(x)):
            a = min(s[i - 1], s[i]) >= 1
            y.append(a)
            scores = {
                "actual": -median(x[i - 2 : i + 1]),
                "request": -median(u[i - 3 : i]),
                "gap": median(x[j] - u[j - 1] for j in range(i - 2, i + 1)),
            }
            for key, value in scores.items():
                pred = value >= v[key]
                counts[
                    f, key, ("t" if pred == a else "f") + ("p" if pred else "n")
                ] += 1
                if key == "actual":
                    p.append(pred)
        y = np.array(y)
        p = np.array(p)
        far = np.convolve(y.astype(int), np.ones(13, dtype=int), "same") == 0
        close = (u[3:-1] <= 5) & ~y
        stats["closed_episodes"] += int(close.any())
        stats["closed_frames"] += int(close.sum())
        stats["closed_fp"] += int((close & p).sum())
        stats["far_frames"] += int(far.sum())
        stats["far_fp"] += int((far & p).sum())
        stats["far_fp_episodes"] += int((far & p).any())
        stats["closed_far_frames"] += int((far & close).sum())
        stats["closed_far_fp"] += int((far & close & p).sum())
        start = np.where(np.diff(y.astype(int)) == 1)[0] + 1
        end = np.where(np.diff(y.astype(int)) == -1)[0] + 1
        start_pred = np.where(np.diff(p.astype(int)) == 1)[0] + 1
        end_pred = np.where(np.diff(p.astype(int)) == -1)[0] + 1
        spans = []
        for i in start:
            after = end[end > i]
            if after.size:
                spans.append((int(i), int(after[0])))
        stats["one_row_intervals"] += sum((b - a) == 1 for a, b in spans)
        stats["complete_intervals"] += len(spans)
        records[f] += 1
        if spans:
            a, b = max(spans, key=lambda ab: ab[1] - ab[0])
            if b - a >= 15:
                stats["longest_eligible"] += 1
                on = bool((abs(start_pred - a) <= 6).any())
                off = bool((abs(end_pred - b) <= 6).any())
                stats["on"] += int(on)
                stats["off"] += int(off)
                stats["both"] += int(on and off)
    for f, n in records.items():
        fold = study["folds"][f]
        assert n == fold["episodes"]
        for method in ("actual", "request", "gap"):
            for k in ("tp", "fp", "tn", "fn"):
                assert counts[f, method, k] == fold["results"][method][k]
    print(stats)
    Path("secondary.json").write_text(
        json.dumps(stats, sort_keys=True, indent=2) + "\n"
    )


if __name__ == "__main__":
    slice_check()
