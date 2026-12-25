"""Score all matched pairs, preserving both the original tests and the replication rules."""

import csv
import json
from itertools import product
from pathlib import Path
from statistics import median

SETTINGS = ("mj_rk4", "dr_rk3", "mj_e10", "dr_e10", "mj_e1", "dr_e1")
KINDS = ("random", "closer")
SEEDS = (17, 29, 43)
KEYS = ("kind", "seed", "scene", "initial")
WORK = Path("work")


def compact(row):
    def value(branch, key):
        return row[branch][key]

    def gain(branch):
        return round(
            min(value(branch, "start"), value(branch, "old8")) - value(branch, "new8"),
            5,
        )

    return {
        **{k: row[k] for k in KEYS},
        **{b: value(b, "reach_tick") or 99 for b in ("before", "after", "same")},
        "old_early": value("before", "off_task"),
        "old_late": value("after", "off_task"),
        "moving_mm": round(value("before", "first") - value("before", "start"), 5),
        "rest_mm": round(value("before", "rest") - value("before", "start"), 5),
        "early_gain_mm": gain("before"),
        "late_gain_mm": gain("after"),
    }


def summarize(rows):
    a = [r["before"] for r in rows]
    b = [r["after"] for r in rows]
    assert all(r["old_early"] == 0 and r["old_late"] == 8 for r in rows)
    return {
        "pairs": len(rows),
        "early_640": sum(t <= 32 for t in a),
        "late_640": sum(t <= 32 for t in b),
        "early_960": sum(t <= 48 for t in a),
        "late_960": sum(t <= 48 for t in b),
        "unchanged_960": sum(r["same"] <= 48 for r in rows),
        "only_early_640": sum(x <= 32 < y for x, y in zip(a, b, strict=True)),
        "only_late_640": sum(y <= 32 < x for x, y in zip(a, b, strict=True)),
        "median_delay_ms": median(
            [20 * (y - x) for x, y in zip(a, b, strict=True) if max(x, y) <= 48]
        ),
        "helpful_early": sum(r["early_gain_mm"] >= 5 for r in rows),
        "helpful_both": sum(
            min(r["early_gain_mm"], r["late_gain_mm"]) >= 5 for r in rows
        ),
        "away": sum(r["moving_mm"] > 0.1 for r in rows),
        "toward": sum(r["moving_mm"] < -0.1 for r in rows),
        "rest_toward": sum(r["rest_mm"] < -0.1 for r in rows),
        "reversal": sum(
            r["moving_mm"] > 0.1 and r["rest_mm"] < -0.1 and r["early_gain_mm"] >= 5
            for r in rows
        ),
        "median_moving_mm": round(median(r["moving_mm"] for r in rows), 4),
        "median_rest_mm": round(median(r["rest_mm"] for r in rows), 4),
    }


def compare(rows, ref):
    both = list(zip(rows, ref, strict=True))
    assert all(all(x[k] == y[k] for k in KEYS) for x, y in both)
    return {
        "changed_early_640": sum(
            (x["before"] <= 32) != (y["before"] <= 32) for x, y in both
        ),
        "changed_late_640": sum(
            (x["after"] <= 32) != (y["after"] <= 32) for x, y in both
        ),
        "changed_any_reach_tick": sum(
            any(x[b] != y[b] for b in ("before", "after", "same")) for x, y in both
        ),
        "changed_away": sum(
            (x["moving_mm"] > 0.1) != (y["moving_mm"] > 0.1) for x, y in both
        ),
        "max_abs_change_in_first_step_mm": round(
            max(abs(x["moving_mm"] - y["moving_mm"]) for x, y in both), 5
        ),
    }


def verdicts(seeds):
    a = [d["random"] for d in seeds.values()]
    return {
        "timing": all(
            x["unchanged_960"] >= 52
            and x["helpful_both"] >= 52
            and x["early_640"] - x["late_640"] >= 10
            for x in a
        ),
        "training_coverage": all(
            d["random"]["helpful_early"] - d["closer"]["helpful_early"] >= 13
            for d in seeds.values()
        ),
        "motion": all(x["reversal"] >= 61 for x in a),
    }


def main():
    table = []
    settings = {}
    raw = {}
    networks = {}
    expected = list(product(range(32), range(2)))
    for setting in SETTINGS:
        raw[setting] = {k: [] for k in KINDS}
        by_seed = {s: {} for s in SEEDS}
        peak = 0.0
        for k, s in product(KINDS, SEEDS):
            log = json.loads((WORK / f"{k}-{s}-{setting}.json").read_text())
            peak = max(peak, log["max_abs_elbow"])
            assert peak < 3
            assert networks.setdefault(f"{k}_{s}", log["network"]) == log["network"]
            rows = [compact(r) for r in log["rows"]]
            assert [(r["scene"], r["initial"]) for r in rows] == expected
            assert all(r["kind"] == k and r["seed"] == s for r in rows)
            by_seed[s][k] = summarize(rows)
            table.extend({"setting": setting, **r} for r in rows)
            raw[setting][k].extend(rows)
        paired = SETTINGS[SETTINGS.index(setting) // 2 * 2]
        settings[setting] = {
            "pooled": {k: summarize(raw[setting][k]) for k in KINDS},
            "main_seeds": {s: by_seed[s]["random"] for s in SEEDS},
            "decisions": verdicts(by_seed),
            "vs_parent": {
                k: compare(raw[setting][k], raw[SETTINGS[0]][k]) for k in KINDS
            },
            "vs_mujoco_in_pair": {
                k: compare(raw[setting][k], raw[paired][k]) for k in KINDS
            },
            "max_abs_elbow_rad_at_samples": round(peak, 6),
        }
        print(
            setting,
            settings[setting]["pooled"]["random"],
            settings[setting]["decisions"],
            flush=True,
        )

    def net(x):
        return x["early_640"] - x["late_640"]

    base, dr = [settings[k] for k in SETTINGS[:2]]
    stable = all(
        dr["decisions"][k] == base["decisions"][k]
        for k in ("timing", "training_coverage")
    )
    stable &= all(
        abs(net(base["main_seeds"][s]) - net(dr["main_seeds"][s])) <= 0.05 * 64
        for s in SEEDS
    )
    result = {
        "primary_motion_repeated": dr["decisions"]["motion"],
        "primary_timing_stable": stable,
        "networks_sha256": networks,
        "calibration": json.loads((WORK / "calibration.json").read_text()),
        "settings": settings,
    }
    Path("results.json").write_text(json.dumps(result, indent=2) + "\n")
    with open("pairs.csv", "w", newline="") as f:
        out = csv.DictWriter(f, fieldnames=list(table[0]), lineterminator="\n")
        out.writeheader()
        out.writerows(table)


if __name__ == "__main__":
    main()
