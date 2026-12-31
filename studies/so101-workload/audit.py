"""Recount RoboColosseum SO-101 results with Python 3.10+ (standard library)."""
import argparse
import csv
from fractions import Fraction as F
from hashlib import sha256
from io import StringIO
from itertools import combinations, product
from pathlib import Path
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
REV = "92ce78c1e34068547a8a7759736671081373316b"
URL = ("https://huggingface.co/datasets/RoboColosseum/RoboColosseum-25K/resolve/"
       + REV + "/fine-tune/so101-finetuning-rollouts/results.csv")
DIGEST = "c2599abc47527996b2d4f0d9c58d72d82edd1408c5c54908d81c4f4f5782e6b5"
TASKS = ("stack_white_bowls", "screwdriver_box_to_table", "upright_bottle",
         "stack_cubes", "cube_drawer")
POLICIES = ("groot", "pi05", "molmoact2", "g05", "lingbot")
ALL = "all_five"
N = 25


def verified(raw):
    if sha256(raw).hexdigest() != DIGEST:
        raise ValueError("Unexpected source bytes. Use the exact pinned CSV.")
    return parse(csv.DictReader(StringIO(raw.decode("utf-8"))))


def parse(rows):
    cells = {key: {} for key in product(TASKS, POLICIES)}
    for r in rows:
        key = r["task"], r["policy"]
        run, score = int(r["run"]), int(r["score"])
        if key not in cells or run not in range(1, N + 1) or score not in range(5):
            raise ValueError("Unexpected task, policy, run or score")
        if run in cells[key]:
            raise ValueError("Repeated trial key")
        cells[key][run] = score
    if any(len(runs) != N for runs in cells.values()):
        raise ValueError("Missing trials")
    return {k: tuple(v.values()) for k, v in cells.items()}


def totals(cells):
    scores = dict(cells)
    for policy in POLICIES:
        scores[ALL, policy] = tuple(x for task in TASKS for x in cells[task, policy])
    return {k: (s.count(4), sum(s), len(s)) for k, s in scores.items()}


def standings(table):
    for task, policy in product((*TASKS, ALL), POLICIES):
        done, points, n = table[task, policy]
        ranks = [1 + sum(table[task, q][i] > table[task, policy][i] for q in POLICIES)
                 for i in (0, 1)]
        yield (task, policy, n, done, f"{100*done/n:.1f}", ranks[0],
               points, f"{100*points/(4*n):.1f}", ranks[1])


def compare(left, right):
    if not (left and right):
        return "tie"
    return "agree" if left * right > 0 else "reverse"


def pairs(table):
    for task in TASKS:
        for a, b in combinations(POLICIES, 2):
            delta = table[task, a][0] - table[task, b][0]
            points = table[task, a][1] - table[task, b][1]
            full = table[ALL, a][0] - table[ALL, b][0]
            yield (task, a, b, delta, full, full - delta, points, compare(delta, full),
                   compare(delta, full - delta), compare(delta, points))


def mix(stacking, drawer, x):
    """Success fraction when x of all attempts are stacking."""
    if not 0 <= x <= 1:
        raise ValueError("Task share must be in [0, 1]")
    return (stacking * x + drawer * (1 - x)) / N


def crossover(stack_gap, drawer_gap):
    """Solve x*stack_gap + (1-x)*drawer_gap = 0 for an interior tie."""
    if stack_gap * drawer_gap >= 0:
        return None
    return F(drawer_gap, drawer_gap - stack_gap)


def scenarios(table):
    """Model time and cost premiums at which completions per unit are equal."""
    for pct in range(101):
        x = F(pct, 100)
        g, p = (mix(table["stack_cubes", policy][0], table["cube_drawer", policy][0], x)
                for policy in POLICIES[:2])
        yield (pct, 100-pct, f"{float(100*g):.2f}", f"{float(100*p):.2f}",
               f"{float(g/p):.6f}")


def report(table):
    a, b = POLICIES[:2]
    stack, drawer = [table[t, a][0] - table[t, b][0] for t in TASKS[-2:]]
    tie = crossover(stack, drawer)
    shifted = [crossover(stack+i, drawer+j) for i,j in ((-1,0),(1,0),(0,-1),(0,1))]
    ratio = F(table[ALL, a][0], table[ALL, b][0])
    return tie, min(shifted), max(shifted), ratio


def write_csv(name, fields, rows):
    with (HERE / name).open("w", newline="", encoding="utf-8") as stream:
        out = csv.writer(stream, lineterminator="\n")
        out.writerow(fields.split())
        out.writerows(rows)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("csv", nargs="?", type=Path, help="local copy of pinned results.csv")
    path = cli.parse_args().csv
    if path:
        raw = path.read_bytes()
    else:
        with urlopen(URL, timeout=45) as source:
            raw = source.read()
    table = totals(verified(raw))
    write_csv("standings.csv", "task policy n completed success_pct success_rank "
              "points progress_pct progress_rank", standings(table))
    cases = list(pairs(table))
    write_csv("comparisons.csv", "task a b task_completions_a_minus_b all_completions_a_minus_b "
              "other4_completions_a_minus_b task_points_a_minus_b vs_all vs_other4 vs_progress", cases)
    write_csv("mix.csv", "stack_pct drawer_pct groot_success_pct pi05_success_pct "
              "break_even_groot_to_pi05_ratio", scenarios(table))
    for i, base in enumerate(("All five", "Other four", "Progress"), 7):
        counts = [sum(r[i] == v for r in cases) for v in ("agree", "reverse", "tie")]
        print(base, dict(zip(("agree", "reverse", "tie"), counts)))
    signs = [{r[3] > 0 for r in cases if r[1:3] == pair and r[3]}
             for pair in combinations(POLICIES, 2)]
    print("Pairs with both directions across tasks:", sum(len(s) == 2 for s in signs))
    tie, lo, hi, ratio = report(table)
    print(f"Stack share at tie: {float(tie):.1%}. Single-outcome sensitivity: "
          f"{float(lo):.1%} to {float(hi):.1%}.")
    print(f"All five jobs, GR00T / pi0.5 break-even time or cost ratio: {float(ratio):.6f}")


if __name__ == "__main__":
    main()
