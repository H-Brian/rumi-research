"""Re-score identical histories. Set bit i-1 means the task's flag was true on command i."""

import csv
import json
import sys
from pathlib import Path
from statistics import mean

ROOT = Path("work")
TASKS = ("push", "slide", "reach-v3", "push-v3", "pick-place-v3", "drawer-open-v3")
SCALES = (1, 2, 4)


def flags(mask, t, ever):
    return int(bool(mask & ((1 << t) - 1 if ever else 1 << (t - 1))))


def diff(a, b):
    lost = sum(x and not y for x, y in zip(a, b, strict=True))
    gained = sum(y and not x for x, y in zip(a, b, strict=True))
    return {
        "lost": lost,
        "gained": gained,
        "flips": lost + gained,
        "net_pp": round(100 * (gained - lost) / len(a), 3),
    }


def read(k, b):
    return json.loads((ROOT / f"{k}-{b}.json").read_text())


def metrics(k, rows):
    mw = k.endswith("-v3")
    n = 50 if mw else 128
    end = 500 if mw else 50
    times = [end // 2, end * 9 // 10, end - 1, end] + ([] if mw else [51, 55])
    assert [(r[0], r[1]) for r in rows] == [(i, f) for i in range(n) for f in SCALES]
    assert len({r[2] for r in rows}) == n
    assert all(len({x[2] for x in rows[3 * i : 3 * i + 3]}) == 1 for i in range(n))
    outs = {}
    measure = {}
    for factor in SCALES:
        block = [x for x in rows if x[1] == factor]
        masks = [int(x[3], 16) for x in block]
        assert all(m.bit_length() <= max(times) for m in masks)
        histories = {t: [flags(m, t, mw) for m in masks] for t in times}
        measure[factor] = histories[end]
        info = {
            "success_by_cutoff": {str(t): sum(v) for t, v in histories.items()},
            "scoring_time_flips": {
                str(t): diff(histories[end], v)
                for t, v in histories.items()
                if t != end
            },
            "ever": sum(flags(m, end, True) for m in masks),
            "final": sum(flags(m, end, False) for m in masks),
            "last_five_all": sum(
                all(flags(m, t, False) for t in range(end - 4, end + 1)) for m in masks
            ),
        }
        if not mw:
            info.update(
                {
                    "return_50_mean": round(mean(x[5] for x in block), 5),
                    "starting_inside": sum(x[4] < 50 for x in block),
                    "within_one_mm_of_boundary": sum(
                        abs(x[6] - 50) <= 1 for x in block
                    ),
                }
            )
        outs[str(factor)] = info
    changes = {
        f"{a}_to_{b}": diff(measure[a], measure[b]) for a, b in ((1, 2), (1, 4), (2, 4))
    }
    timeshift = outs["1"]["scoring_time_flips"]
    triggers = {
        "physics": all(changes[t]["flips"] * 10 >= n for t in ("1_to_2", "1_to_4")),
        "one_earlier": timeshift[str(end - 1)]["flips"] * 20 >= n,
        "ten_percent_earlier": timeshift[str(end * 9 // 10)]["flips"] * 10 >= n,
    }
    if not mw:
        triggers["one_later"] = timeshift["51"]["flips"] * 20 >= n
    return {
        "n": n,
        "scoring": "any" if mw else "endpoint",
        "end": end,
        "scale": outs,
        "physics": changes,
        "triggers": triggers,
    }


def line(k, b):
    p = metrics(k, read(k, b))
    print(
        k,
        b,
        [v["success_by_cutoff"][str(p["end"])] for v in p["scale"].values()],
        [v["flips"] for v in p["physics"].values()],
        p["triggers"],
        p["scale"]["1"]["success_by_cutoff"],
        "ever/final",
        p["scale"]["1"]["ever"],
        p["scale"]["1"]["final"],
        flush=True,
    )
    return p


def report():
    book = {}
    with open("cases.csv", "w", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(
            [
                "task",
                "batch",
                "case",
                "substep_multiplier",
                "reset_and_first_action_sha256",
                "success_bits_hex",
                "initial_mm",
                "return_50",
                "step_50_mm",
            ]
        )
        for k in TASKS:
            screen = line(k, 0)
            item = {"screen": screen, "confirmed": []}
            if any(screen["triggers"].values()):
                follow = line(k, 1)
                item["confirm"] = follow
                item["confirmed"] = [
                    name
                    for name, yes in screen["triggers"].items()
                    if yes and follow["triggers"][name]
                ]
            for b in range(1 + int("confirm" in item)):
                for row in read(k, b):
                    out.writerow([k, b, *row])
            book[k] = item
    Path("results.json").write_text(json.dumps(book, indent=2) + "\n")


if __name__ == "__main__":
    if len(sys.argv) == 1:
        report()
    elif sys.argv[1] == "follow":
        print(
            " ".join(
                k for k in TASKS if any(metrics(k, read(k, 0))["triggers"].values())
            )
        )
    else:
        for k in TASKS:
            for b in (0, 1):
                if (ROOT / f"{k}-{b}.json").exists():
                    line(k, b)
