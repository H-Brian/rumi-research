"""Audit fixed SO-101 family margins. Standard library only. No robot control."""
from collections import Counter
import csv
from functools import lru_cache
from itertools import combinations, product
import json
from math import comb, sqrt
from pathlib import Path
from statistics import NormalDist

import libero

ROOT = Path(__file__).resolve().parent
POLICIES = ["agent", "galaxea", "groot", "pi05", "molmo"]
ALPHA = .05
Z = NormalDist().inv_cdf(1 - ALPHA)


def load(name):
    with (ROOT / name).open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


@lru_cache(None)
def q_upper(tasks, size):
    """Maximize size * Q using exact integer arithmetic, truncated by totals."""
    dp = {(0, 0): 0}
    for _ in range(tasks):
        nxt = {}
        for (x, y), prev in dp.items():
            for a, b in product(range(size + 1), repeat=2):
                discordant = min(a + b, 2 * size - a - b)
                score = prev + size * discordant - (b - a)**2
                k = x + a, y + b
                nxt[k] = max(nxt.get(k, -1), score)
        dp = nxt
    return dp


@lru_cache(None)
def thresholds(a, tasks, size):
    """Necessary and sufficient improvement by Jiang et al.'s binary rule."""
    n = tasks * size
    qmax = q_upper(tasks, size)
    needed, enough = None, 1
    # A sufficient cutoff must work for every feasible improvement above it.
    for gain in range(1, n - a + 1):
        rem = gain % size
        if needed is None and gain > Z * sqrt(rem * (size - rem) / (size - 1)):
            needed = gain
        if gain <= Z * sqrt(qmax[a, a + gain] / (size - 1)):
            enough = gain + 1
    return needed, (enough if enough <= n - a else None)


def jiang(a, b, tasks=3, size=3):
    """Direction is baseline a to candidate b. No ranking is implied."""
    if not 0 <= a <= tasks * size or not 0 <= b <= tasks * size or size < 2:
        raise ValueError("Invalid margins")
    if b <= a:
        return "no_improvement"
    needed, enough = thresholds(a, tasks, size)
    if needed is None or b - a < needed:
        return "provably_not_significant"
    if enough is not None and b - a >= enough:
        return "provably_significant"
    return "indeterminate"


def two_sided(n, a, b):
    """Exact conditional McNemar p range over all pairings for these margins."""
    if not (0 <= a <= n and 0 <= b <= n):
        raise ValueError("Invalid margins")
    values = []
    for both in range(max(0, a + b - n), min(a, b) + 1):
        m = a + b - 2 * both
        tail = sum(comb(m, i) for i in range(min(a, b) - both + 1))
        values.append(min(1., 2 * tail / 2**m))
    return min(values), max(values)


def exact_status(low, high):
    if high < ALPHA:
        return "all_pairings"
    return "some_pairings" if low < ALPHA else "no_pairing"


def pair_rows(src):
    for record in src:
        n = int(record["n"])
        if n != 9:
            raise ValueError("This design requires 3 object splits × 3 layouts")
        for a, b in combinations(POLICIES, 2):
            row = dict(family=record["family"], first=a, second=b)
            gaps = []
            for domain in ("sim", "arm"):
                x, y = (int(record[f"{k}_{domain}"]) for k in (a, b))
                gaps.append(x - y)
                row[f"{domain}_gap"] = x - y
                row[f"{domain}_jiang"] = jiang(y, x)
                low, high = two_sided(n, x, y)
                row[f"{domain}_p_min"] = low
                row[f"{domain}_p_max"] = high
                row[f"{domain}_exact"] = exact_status(low, high)
            signed = gaps[0] * gaps[1]
            row["order"] = ("tie" if signed == 0 else
                            "reversal" if signed < 0 else "agreement")
            row["min_outcomes_to_tie"] = min(map(abs, gaps))
            yield row


def sizes(rows, key):
    return dict(sorted(Counter(r[key] for r in rows).items()))


def summarize(src, rows):
    totals = {k: [sum(int(r[f"{k}_{domain}"]) for r in src)
                  for domain in ("sim", "arm")] for k in POLICIES}
    orders = [sorted(POLICIES, key=lambda k: -totals[k][i]) for i in (0, 1)]
    rev = [r for r in rows if r["order"] == "reversal"]
    lib = load("libero.csv")
    libcounts = {k: sum(int(r[k]) for r in lib) for k in libero.FIELDS}
    n = sum(libcounts.values())
    return {
        "alpha": ALPHA, "layouts_per_family": 9,
        "overall_successes_sim_then_arm": totals,
        "overall_order_sim_then_arm": orders,
        "family_pairs": sizes(rows, "order"),
        "by_family": {r["family"]: sizes(
            [x for x in rows if x["family"] == r["family"]], "order") for r in src},
        "reversals_one_changed_outcome_from_tie":
            sum(x["min_outcomes_to_tie"] == 1 for x in rev),
        "reversals_with_arm_p_min_below_alpha":
            sum(x["arm_p_min"] < ALPHA for x in rev),
        "by_domain": {d: {"jiang_first_vs_second": sizes(rows, d + "_jiang"),
                          "two_sided_exact": sizes(rows, d + "_exact"),
                          "exact_bonferroni_possible":
                          sum(x[d + "_p_min"] < ALPHA / len(rows) for x in rows)}
                      for d in ("sim", "arm")},
        "libero": dict(libcounts, total=n, significant_percent=round(
            100 * libcounts["provably_significant"] / n, 1))
    }


def main():
    src = load("so101.csv")
    rows = list(pair_rows(src))
    with (ROOT / "pairs.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    output = json.dumps(summarize(src, rows), indent=2) + "\n"
    (ROOT / "summary.json").write_text(output, encoding="utf-8")
    print(output, end="")


if __name__ == "__main__":
    main()
