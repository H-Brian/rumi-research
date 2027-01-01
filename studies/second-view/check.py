"""Recount the published simulation totals with Python 3. No simulator required.

Each engine sees the same starts. The two causes form a balanced challenge.
The check verifies aggregate arithmetic and the reported point estimates.
It cannot validate the simulator or predict the frequency of real camera errors.
"""
import csv
from pathlib import Path

ENGINES = ("Jolt", "Godot Physics", "MuJoCo", "PyBullet")
CAUSES = ("object_moved", "camera_shifted")
METHODS = ("baseline", "independent", "shared", "always")
FIELDS = ("engine", "cause", "starts", "requests", *METHODS,
          "independent_won", "independent_lost", "shared_won", "shared_lost")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read_counts():
    rows = {}
    with Path(__file__).with_name("counts.csv").open(newline="", encoding="utf-8") as f:
        reader = csv.reader(f)
        require(tuple(next(reader)) == FIELDS, "Unexpected CSV header")
        for engine, cause, *values in reader:
            key = engine, cause
            require(key not in rows, f"Duplicate row {key}")
            require(len(values) == len(FIELDS) - 2, f"Wrong field count for {key}")
            row = dict(zip(FIELDS[2:], map(int, values)))
            rows[key] = row
            n, asks, base = row["starts"], row["requests"], row["baseline"]
            require(n == 192 and all(0 <= v <= n for v in row.values()), f"Bad count for {key}")
            for method in ("independent", "shared"):
                won, lost = row[method + "_won"], row[method + "_lost"]
                require(won <= n - base and lost <= base and won + lost <= asks,
                        f"Impossible matched counts for {key} {method}")
                require(base + won - lost == row[method], f"Net change failed for {key} {method}")
            require(abs(row["always"] - row["independent"]) <= n - asks,
                    f"Too many differences from always requesting an image for {key}")
    require(set(rows) == {(e, c) for e in ENGINES for c in CAUSES}, "Missing or unexpected rows")
    return rows


def main():
    rows = read_counts()
    for cause, asked in zip(CAUSES, (189, 190)):
        require(all(rows[e, cause]["requests"] == asked for e in ENGINES),
                f"Unexpected request count for {cause}")
    print("Second images requested on 379 of 384 starts per engine.")
    for label, causes, expected in [
        ("Object moved", CAUSES[:1], (627, 737, 738, 749)),
        ("Camera coordinates shifted", CAUSES[1:], (103, 684, 15, 685)),
        ("Equal mix", CAUSES, (730, 1421, 753, 1434)),
    ]:
        subset = [row for (_, cause), row in rows.items() if cause in causes]
        total = {k: sum(row[k] for row in subset) for k in FIELDS[2:]}
        require(tuple(total[m] for m in METHODS) == expected, f"Published totals differ for {label}")
        n = total["starts"]
        print(f"\n{label} | {n} simulated outcomes per method across four engines")
        for method in METHODS:
            count = total[method]
            gain = 100 * (count - total["baseline"]) / n
            print(f"  {method:12} {count:4}/{n}  {100 * count / n:6.2f}%  {gain:+6.2f} points vs baseline")


if __name__ == "__main__":
    main()
