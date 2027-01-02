"""Check the geometry and recount the two published tables with Python 3.

These are aggregate checks. They do not rerun the simulation or validate
the assumed workload frequencies and timings against a physical robot.
"""
import csv
import math
from decimal import Decimal
from pathlib import Path


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read_table(filename, header, key_size):
    rows = {}
    with Path(__file__).with_name(filename).open(encoding="utf-8", newline="") as f:
        reader = csv.reader(f)
        require(next(reader, None) == header, f"Unexpected header in {filename}")
        for row in reader:
            key = tuple(row[:key_size])
            require(len(row) == len(header) and key not in rows, f"Bad row in {filename}: {row}")
            rows[key] = row[key_size:]
    return rows


def check_square():
    # Rotating a unit square gives x coordinates 0, cos(t), -sin(t), cos(t)-sin(t).
    for degrees in (0, 15, -25):
        t = math.radians(degrees)
        c, s = math.cos(t), math.sin(t)
        corners = (0, c, -s, c - s)
        span = max(corners) - min(corners)
        require(math.isclose(span, abs(c) + abs(s)), "Square width mismatch")
        require(math.isclose(c * c + s * s, 1), "Rotation changed area")
        if degrees == 15:
            require(math.isclose(span, math.sqrt(3 / 2)), "Expected sqrt(3/2) at 15 degrees")
            print(f"At 15 degrees the ideal square is {100 * (span - 1):.2f}% wider in the image. Area is unchanged.")


def check_rotation():
    rows = read_table("rotation.csv", [
        "condition", "angle", "check", "assigned", "valid", "held_valid",
        "rejected_valid", "good_confirmed", "false_confirmed",
    ], 3)
    expected = {
        ("aligned", "0"): (113, 120),
        ("aligned", "15"): (1, 122),
        ("aligned", "-25"): (0, 119),
        ("lookalike", "15"): (0, 72),
    }
    for case, counts in expected.items():
        for method, count in zip(("width", "area"), counts):
            key = (*case, method)
            assigned, valid, held, rejected, good, false = map(int, rows.pop(key))
            require((assigned, valid) == (256, 159), f"Unexpected denominators: {key}")
            require(0 <= held <= 64 and rejected >= 0 and held + rejected + good == valid,
                    f"Valid placements do not balance: {key}")
            require(good == count and false == 0, f"Confirmations changed: {key}")
        print(f"{case[0]} {case[1]} degrees, good confirmed out of 159: width {counts[0]}, area {counts[1]}")
    require(not rows, "Unexpected rotation rows")


def check_workloads():
    rows = read_table("workloads.csv", ["mix", "check", "assigned", "credited", "seconds", "wrong"], 2)
    # Rates for area and area with marks, relative change, then both wrong
    # approval rates per 100 starts and their absolute difference.
    expected = {
        "main":  (7.95, 8.74, 9.95, 3.98, 3.38, -0.60),
        "rare":  (11.39, 11.32, -0.66, 2.39, 2.52, 0.12),
        "loose": (8.09, 5.70, -29.58, 3.87, 6.05, 2.18),
    }
    for mix, published in expected.items():
        rates = []
        for method in ("area", "area_with_marks"):
            values = list(map(Decimal, rows.pop((mix, method))))
            require(all(v.is_finite() for v in values), f"Nonfinite number: {mix}/{method}")
            assigned, credited, seconds, wrong = values
            require(assigned == 768 and seconds > 0 and 0 < credited <= assigned - wrong <= assigned,
                    f"Invalid totals: {mix}/{method}")
            rates.append((3600 * credited / seconds, 100 * wrong / assigned))
        (base, errors), (marks, marked_errors) = rates
        change = 100 * (marks / base - 1)
        difference = marked_errors - errors
        results = (base, marks, change, errors, marked_errors, difference)
        require(tuple(round(x, 2) for x in results) == tuple(Decimal(str(x)) for x in published),
                f"Rates or changes differ from published values: {mix}")
        print(f"{mix}: {base:.2f} to {marks:.2f} per modeled hour ({change:+.2f}%), "
              f"{errors:.2f} to {marked_errors:.2f} wrong approvals per 100 ({difference:+.2f})")
    require(not rows, "Unexpected workload rows")


if __name__ == "__main__":
    check_square()
    check_rotation()
    check_workloads()
