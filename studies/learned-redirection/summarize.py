"""Convert run logs to compact evidence. Standard library only."""

import csv
import json
from itertools import product
from pathlib import Path

ROOT = Path("work")
KINDS = ("random", "closer")
SEEDS = (17, 29, 43)
BRANCHES = ("before", "after", "same")


def helpful(row):
    return min(row["start"], row["old8"]) - row["new8"] >= 5


def hit(row, limit):
    return row["reach_tick"] is not None and row["reach_tick"] <= limit


def totals(rows):
    out = {"pairs": len(rows)}
    for b in BRANCHES:
        block = [r[b] for r in rows]
        info = {f"reach_{t}": sum(hit(m, t) for m in block) for t in (24, 32, 48)}
        info["off_task_range"] = [
            fun(m["off_task"] for m in block) for fun in (min, max)
        ]
        if b != "same":
            help_rows = [m for m in block if helpful(m)]
            away = [m for m in help_rows if m["first"] - m["start"] > 0.1]
            info["helpful"] = len(help_rows)
            info["helpful_and_first_away"] = len(away)
            info["of_those_toward_from_rest"] = sum(
                m["start"] - m["rest"] > 0.1 for m in away
            )
        out[b] = info
    both = [r for r in rows if helpful(r["before"]) and helpful(r["after"])]
    out["helpful_both"] = len(both)
    for t in (32, 48):
        wins = [r for r in rows if hit(r["before"], t) and not hit(r["after"], t)]
        losses = [r for r in rows if hit(r["after"], t) and not hit(r["before"], t)]
        out[f"paired_{t}"] = {
            "only_before": len(wins),
            "only_after": len(losses),
            "both": sum(hit(r["before"], t) and hit(r["after"], t) for r in rows),
            "neither": sum(
                not hit(r["before"], t) and not hit(r["after"], t) for r in rows
            ),
            "only_before_when_both_helpful": sum(r in both for r in wins),
        }
    return out


def main():
    all_rows = []
    result = {}
    for kind in KINDS:
        groups = {}
        family = []
        for seed in SEEDS:
            rows = json.loads((ROOT / f"{kind}-{seed}.json").read_text())
            assert [
                (r["kind"], r["seed"], r["scene"], r["initial"]) for r in rows
            ] == list(product([kind], [seed], range(32), range(2)))
            groups[str(seed)] = totals(rows)
            family.extend(rows)
        result[kind] = {"pooled": totals(family), "by_seed": groups}
        all_rows.extend(family)
    timing = []
    coverage = []
    for seed in SEEDS:
        a, b = [result[k]["by_seed"][str(seed)] for k in KINDS]
        n = a["pairs"]
        timing.append(
            a["same"]["reach_48"] >= 0.8 * n
            and a["helpful_both"] >= 0.8 * n
            and a["before"]["off_task_range"] == [0, 0]
            and a["after"]["off_task_range"][0] >= 3
            and a["before"]["reach_32"] - a["after"]["reach_32"] >= 0.15 * n
        )
        coverage.append(a["before"]["helpful"] - b["before"]["helpful"] >= 0.2 * n)
    result["advance"] = {"timing": all(timing), "training_coverage": all(coverage)}
    print(
        json.dumps(
            {**{k: result[k]["pooled"] for k in KINDS}, "advance": result["advance"]},
            indent=2,
        )
    )
    Path("results.json").write_text(json.dumps(result, indent=2) + "\n")
    with open("pairs.csv", "w", newline="") as f:
        keys = ("kind", "seed", "scene", "initial")
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            [*keys, *[b + "_" + k for b in BRANCHES for k in all_rows[0][b]]]
        )
        for r in all_rows:
            writer.writerow(
                [*[r[k] for k in keys], *[v for b in BRANCHES for v in r[b].values()]]
            )
    example = json.loads((ROOT / "example.json").read_text())

    def compact(item):
        if type(item) == float:
            return round(item, 9)
        if isinstance(item, list):
            return [compact(a) for a in item]
        if isinstance(item, dict):
            return {k: compact(v) for k, v in item.items()}
        return item

    Path("example.json").write_text(
        json.dumps(compact(example), separators=(",", ":")) + "\n"
    )


if __name__ == "__main__":
    main()
