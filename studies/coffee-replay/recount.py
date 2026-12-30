"""Recount the fixed checks using the standard library. No installation needed."""

import csv
import math
import re
from collections import Counter
from pathlib import Path

CASES = ("ordinary", "absent", "beside", "shallow", "shift", "late")
METHODS = {"lid": None, "0.50 s": "view_10", "1.20 s": "view_24", "2.00 s": "view_40"}


def lid_call(angle):
    if angle == "":
        return "review"
    a = float(angle)
    if not math.isfinite(a) or not 0 <= a <= 90:
        raise ValueError("invalid tilt")
    if abs(a - 15) <= 0.5:
        return "review"
    return "closed" if a < 15 else "open"


def score(row, view):
    # Classification reads only the camera estimate and the fixed insertion signal.
    lid = lid_call(row["tilt_deg"])
    code = row[view] if view else "S"
    if code not in ("S", "H", "U"):
        raise ValueError("invalid observation")
    if lid == "open" or code == "H":
        return "reject"
    if lid == "review" or code == "U":
        return "review"
    return "approve"


DEFAULT_CSV = Path(__file__).with_name("evidence.csv")


def load_table(path=DEFAULT_CSV):
    with path.open(newline="") as f:
        rows = list(csv.DictReader(f))
    needed = {(str(seed), case) for seed in range(7201000, 7201016) for case in CASES}
    if len(rows) != len(needed) or {(r["seed"], r["case"]) for r in rows} != needed:
        raise ValueError("wrong, missing or duplicated trials")
    digests = {}
    for r in rows:
        if (
            not re.fullmatch("[0-9a-f]{64}", r["actions"])
            or digests.setdefault(r["seed"], r["actions"]) != r["actions"]
        ):
            raise ValueError("commands differ within a layout")
        if any(r[i] not in ("1", "0") for i in ("success", "pod")):
            raise ValueError("invalid labels")
        if not all(math.isfinite(float(r[k])) for k in ["hinge_deg", "hinge_40"]):
            raise ValueError("invalid hinge")
        truth = r["pod"] == "1" and float(r["hinge_deg"]) < 15
        if truth != (r["success"] == "1"):
            raise ValueError("inconsistent simulator label")
        if lid_call(r["tilt_deg"]) != r["lid"]:
            raise ValueError("inconsistent camera call")
        for column in METHODS.values():
            score(r, column)
    if len(set(digests.values())) != 16:
        raise ValueError("reused action stream")
    return rows


def totals(rows, column):
    c = Counter((r["success"], score(r, column)) for r in rows)
    return tuple(c[i, j] for i in ["1", "0"] for j in ("approve", "reject", "review"))


def changes(rows):
    return Counter(
        (r["case"], score(r, "view_24"), score(r, "view_40"))
        for r in rows
        if score(r, "view_24") != score(r, "view_40")
    )


def main():
    rows = load_table()
    print("96 attempts in 16 layouts. Columns give approve, reject, review.")
    for label, view in METHODS.items():
        t = totals(rows, view)
        print(f"{label:8}  actual successes {t[:3]}   actual failures {t[3:]}")
    for (case, old, new), n in sorted(changes(rows).items()):
        print(f"1.20 to 2.00 s • {case} • {old} to {new} on {n} attempts")


if __name__ == "__main__":
    main()
