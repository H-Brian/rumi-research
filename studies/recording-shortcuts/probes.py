"""SO-101 judge stress tests over two frozen sets of public recordings."""
import argparse
from collections import defaultdict
from csv import DictReader, writer
from gzip import decompress
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
from random import Random
from statistics import median
from typing import NamedTuple

ROOT = Path(__file__).resolve().parent
PIN = "253eaa9dc8a7a0debbf31aa7ce3e4b6f76d85118"
FILES = [
    ("robot-judge-audit/meta_all_predictions.csv.gz",
     "87b1b56629c927e018008a9a8afe75262e58da7923d1131b6a0b89efce549ac4"),
    ("coffee-outcome-review/results/episodes.csv",
     "1ba76caa49af884be20d296b7831152b6a03893092d4453b590d4de3d85870bf")]
DRAWS = 200
SESSIONS = 5000
SEED = 20261231
N_CLASS = 24


class Row(NamedTuple):
    id: int
    fold: str
    cell: str
    session: str
    ticks: int  # 60 ticks/s exactly represents both 20 and 30 Hz frame counts.
    y: int


def inputs(folder, online):
    out = []
    for i, (name, expected) in enumerate(FILES):
        if online:
            from urllib.request import urlopen
            url = f"https://raw.githubusercontent.com/H-Brian/rumi-research/{PIN}/studies/{name}"
            with urlopen(url, timeout=30) as response:
                data = response.read()
        else:
            data = (folder / name).read_bytes()
        if sha256(data).hexdigest() != expected:
            raise ValueError(f"Unexpected source bytes at {name}. Check pin and line endings.")
        if i == 0:
            data = decompress(data)
        records = list(DictReader(StringIO(data.decode())))
        if i == 0:
            rows = [Row(int(r["episode_index"]), r["policy_type"],
                        r["task_id"] + "/" + r["policy_type"], r["group"],
                        round(float(r["seconds"]) * 60), int(r["success_class"] == "successful"))
                    for r in records]
            assert all(r["success_class"] in ("successful", "failure") and
                       abs(float(r["seconds"]) * 60 - a.ticks) < 1e-6
                       for r, a in zip(records, rows))
            assert len(rows) == 2047 and sum(r.y for r in rows) == 515
        else:
            assert len(records) == 184 and sum(r["outcome"] == "unstable" for r in records) == 4
            rows = [Row(int(r["episode_index"]), r["run"], "routine", r["run"],
                        2 * int(r["frames"]), int(r["outcome"] == "success"))
                    for r in records if r["outcome"] in ("success", "fail")]
            assert len(rows) == 180 and sum(r.y for r in rows) == 149
        assert len(rows) == len(set(r.id for r in rows))
        out.append(rows)
    return out


def buckets(rows):
    return [[r.ticks for r in rows if r.y == k] for k in (0, 1)]


def cutoff(pools):
    return (median(pools[0]) + median(pools[1])) / 2


def score(conf):
    tn, fp, fn, tp = conf
    return round(50 * (tn / (tn + fp) + tp / (tp + fn)), 3)


def interval(values):
    s = sorted(values)
    return [s[len(s) * q // 100] for q in [5, 50, 95]]


def replay(rows, predictions, rng):
    # Sum complete confusion matrices for intact recording sessions.
    groups = defaultdict(lambda: defaultdict(lambda: [0, 0, 0, 0]))
    for r in rows:
        groups[r.cell][r.session][2 * r.y + predictions[r.id]] += 1
    choices = [list(g.values()) for g in groups.values()]
    scores = []
    for _ in range(SESSIONS):
        sample = [rng.choice(v) for v in choices for _ in v]
        counts = list(map(sum, zip(*sample)))
        if min(sum(counts[:2]), sum(counts[2:])) > 0:
            scores.append(score(counts))
    return {"cells": len(groups), "sessions": sum(map(len, choices)),
            "cells_with_one_session": sum(len(v) == 1 for v in choices),
            "valid": len(scores), "balanced_accuracy_5_50_95": interval(scores)}


def audit(rows, other, rng):
    core = [0] * 4
    local, foreign = [[0] * 4 for _ in range(2)]
    local_draws, foreign_draws = [[[0] * 4 for _ in range(DRAWS)] for _ in range(2)]
    fixed = {}
    predictions = []
    thresholds = {}
    foreign_pool = buckets(other)
    for fold in sorted(set(r.fold for r in rows)):
        train = [r for r in rows if r.fold != fold]
        test = [r for r in rows if r.fold == fold]
        assert {r.session for r in test}.isdisjoint(r.session for r in train)
        local_pool = buckets(train)
        threshold = cutoff(local_pool)
        thresholds[fold] = round(threshold / 60, 4)
        cuts = [[cutoff([rng.sample(pool, N_CLASS) for pool in source])
                 for _ in range(DRAWS)] for source in (local_pool, foreign_pool)]
        for r in test:
            fixed[r.id] = int(r.ticks <= threshold)
            core[2 * r.y + fixed[r.id]] += 1
            row = [r.id, r.y, fixed[r.id]]
            for source, sums, per_draw in zip(cuts, (local, foreign), (local_draws, foreign_draws)):
                positives = 0
                for i, t in enumerate(source):
                    pred = int(r.ticks <= t)
                    per_draw[i][2 * r.y + pred] += 1
                    sums[2 * r.y + pred] += 1
                    positives += pred
                row.append(positives)
            predictions.append(row)
    assert len(fixed) == len(rows)
    return {"n": len(rows), "cutoff_seconds_by_holdout": thresholds,
            "confusion_tn_fp_fn_tp": core, "balanced_accuracy": score(core),
            "session_resampling": replay(rows, fixed, rng),
            "source_sensitivity": {
                kind: {"pooled_balanced_accuracy": score(conf),
                       "balanced_accuracy_5_50_95": interval(list(map(score, draws)))}
                for kind, conf, draws in [("same", local, local_draws),
                                          ("other", foreign, foreign_draws)]}}, sorted(predictions)


def run(sources, dest):
    report = dict(seed=SEED, draws=DRAWS, class_size=N_CLASS, replays=SESSIONS)
    for i, name in enumerate(("armnet", "coffee")):
        report[name], rows = audit(sources[i], sources[1-i], Random(SEED + i))
        with (dest / (name + ".csv")).open("w", newline="") as f:
            out = writer(f, lineterminator="\n")
            out.writerow(["episode_index", "label", "held_prediction",
                          "same_source_positive_votes", "other_source_positive_votes"])
            out.writerows(rows)
    (dest / "results.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--online", action="store_true", help="read pinned GitHub blobs")
    parser.add_argument("--studies", type=Path, default=ROOT.parent)
    args = parser.parse_args()
    print(json.dumps(run(inputs(args.studies, args.online), ROOT), indent=2))
