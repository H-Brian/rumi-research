"""Audit the published trial logs. Requires only NumPy and Python."""

import csv
import json
from itertools import chain
from pathlib import Path

import numpy as np

METHODS = ("before", "random", "even", "gap", "failure", "even8")
MOTIONS = dict(zip(METHODS, (0, 4, 4, 4, 8, 8)))


def compare(a, b):
    """Bootstrap complete matched starter blocks, never individual attempts."""
    delta = a.astype(int) - b.astype(int)
    differences = delta.mean(axis=1) * 100
    rng = np.random.default_rng(54213)
    draws = rng.choice(differences, size=(20000, len(differences))).mean(axis=1)
    return {
        "pp": round(float(differences.mean()), 3),
        "ci95": np.round(np.quantile(draws, [0.025, 0.975]), 3).tolist(),
        "starter_wins": int(sum(differences > 0)),
        "starter_ties": int(sum(differences == 0)),
        "starter_losses": int(sum(differences < 0)),
        "gains": int((delta > 0).sum()),
        "losses": int((delta < 0).sum()),
    }


def audit():
    with open("trials.csv") as file:
        rows = list(csv.DictReader(file))
    sets = json.loads(Path("collection.json").read_text())
    assert len(sets) == 24 and len(rows) == 960
    failures = repeats = unchanged = teachers = misses = 0
    for b, rec in enumerate(sets):
        start, additions, probes = rec["before"], rec["additions"], rec["probes"]
        assert rec["starter"] == b + 1 and len(start) == 8
        assert len(probes) == 4 and [s for s, value in probes] == additions["even"]
        failed = [s for s, value in probes if value == 0]
        chosen = failed[:2]
        assert additions["failure"][: len(chosen)] == chosen
        if not failed:
            assert additions["failure"] == additions["gap"]
        if additions["failure"] == additions["gap"]:
            unchanged += 1
        assert set(map(int, rec["teacher"])) == set(
            start + list(chain.from_iterable(additions.values()))
        )
        assert all(210000 + 600 * b <= int(s) < 210600 + 600 * b for s in rec["teacher"])
        for method, ids in additions.items():
            assert len(ids) == (4 if method == "failure" else MOTIONS[method])
            assert len(set(start + ids)) == len(start + ids)
        failures += len(failed)
        repeats += len(chosen)
        teachers += len(rec["teacher"])
        misses += sum(n == 0 for n in rec["teacher"].values())
    for i, row in enumerate(rows):
        assert int(row["starter"]) == i // 40 + 1 and int(row["seed"]) == 330000 + i
        assert all(0 <= int(row[m]) <= 226 for m in METHODS)
        if not row["error_mm"]:
            assert all(int(row[m]) == 0 for m in METHODS)
        if sets[i // 40]["additions"]["failure"] == sets[i // 40]["additions"]["gap"]:
            assert row["failure"] == row["gap"]
    errors = [float(row["error_mm"]) for row in rows if row["error_mm"]]
    result = {
        "held_out_placements": len(rows),
        "starter_sets": len(sets),
        "unique_teaching_attempts": teachers,
        "teaching_misses": misses,
        "probes": 4 * len(sets),
        "probe_misses": failures,
        "promoted": repeats,
        "same_order_as_gap": unchanged,
        "missing_test_images": len(rows) - len(errors),
        "median_p95_max_position_error_mm": np.round(
            np.quantile(errors, [0.5, 0.95, 1]), 3
        ).tolist(),
        "extra_motion_seconds": {m: round(n * 226 * 0.02, 2) for m, n in MOTIONS.items()},
    }
    for threshold in (1, 10):
        hit = {
            m: np.array([int(r[m]) >= threshold for r in rows]).reshape(24, 40) for m in METHODS
        }
        result[f"min_steps_{threshold}"] = {
            "successes": {m: int(a.sum()) for m, a in hit.items()},
            "failure_minus": {
                m: compare(hit["failure"], hit[m]) for m in METHODS if m != "failure"
            },
            "even_minus_random": compare(hit["even"], hit["random"]),
        }
    if Path("stress.csv").is_file():
        with open("stress.csv") as file:
            control = list(csv.DictReader(file))
        assert len(control) == 192
        for i, row in enumerate(control):
            main = rows[(i // 8) * 40 + i % 8]
            assert row["seed"] == main["seed"] and row["starter"] == main["starter"]
            assert row["normal"] == main["even"]
            assert 0 <= int(row["shifted"]) <= 226
        normal, shifted = [
            np.array([int(r[k]) > 0 for r in control]).reshape(24, 8)
            for k in ("normal", "shifted")
        ]
        result["stress"] = {
            "paired": len(control),
            "normal": int(normal.sum()),
            "shifted": int(shifted.sum()),
            "shifted_minus_normal": compare(shifted, normal),
        }
    return result


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2))
