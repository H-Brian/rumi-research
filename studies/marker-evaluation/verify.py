"""Check aggregate arithmetic and reconstruct the marker policy comparison.

Run with Python 3.9+ from any working directory. No network access or packages
are required. The counts cannot independently establish the physical outcomes.
"""
import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent
METHODS = ("one70", "one95", "four70", "four95", "explicit")
BLOCKS = {"R2-b01": 2, "R2-b03": 2, "R3-b01": 3}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def table(filename, *keys):
    result = {}
    with (HERE / filename).open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            key = tuple(row.pop(field) for field in keys)
            check(key not in result, f"Duplicate {filename} row {key}")
            counts = {k: int(v) for k, v in row.items()}
            check(all(v >= 0 for v in counts.values()), f"Negative count in {key}")
            result[key] = counts
    return result


def total(rows, field):
    return sum(row[field] for row in rows)


def main():
    refs = table("references.csv", "block")
    methods = table("methods.csv", "method")
    policies = table("policies.csv", "block", "policy")
    check(set(refs) == {(b,) for b in BLOCKS}, "Unexpected reference blocks")
    check(set(methods) == {(m,) for m in METHODS}, "Unexpected methods")
    check({b for b, _ in policies} == set(BLOCKS), "Unexpected policy blocks")

    for (block,), ref in refs.items():
        group = [r for (b, _), r in policies.items() if b == block]
        check(len(group) == BLOCKS[block] and ref["starts"] == 50, block)
        check(all(r["attempts"] == ref["starts"] for r in group), block)
        for field in ("attempts", "credited"):
            check(total(group, field) == ref[field], f"{block} {field}")
        check(ref["human_entries"] + ref["skipped"] == ref["attempts"], block)
        check(ref["earlier_stops"] <= ref["attempts"], block)
        for row in group:
            check(row["credited"] <= row["attempts"], block)
            check(all(row[m] <= row["credited"] for m in METHODS), block)
            check(row["one95"] <= row["one70"] and row["four95"] <= row["four70"], block)
            check(row["explicit_with_gripper"] <= row["explicit"], block)

    n = total(refs.values(), "attempts")
    successes = total(refs.values(), "credited")
    human = total(refs.values(), "human_entries")
    earlier = total(refs.values(), "earlier_stops")
    check((n, successes, human, earlier) == (350, 151, 303, 297), "Reference totals")
    print(f"{n} attempts on {total(refs.values(), 'starts')} starts, "
          f"{successes} credited, {n - successes} failures")
    print(f"{human} human entries, {n - human} skipped, {earlier} earlier stops")
    print("Method     Correct approvals   False approvals   Unclear   Agreement")
    for method in METHODS:
        r = methods[method,]
        good = r["correct_approvals"]
        bad = r["false_approvals"]
        unclear = r["unclear"]
        check(r["attempts"] == n and bad == 0, method)
        check(good + bad == total(policies.values(), method), method)
        check(good + r["successful_jobs_rejected"] + r["unclear_successes"] == successes, method)
        check(bad + r["failures_rejected"] + r["unclear_failures"] == n - successes, method)
        check(unclear == r["unclear_successes"] + r["unclear_failures"], method)
        check(r["agreement"] == good + r["failures_rejected"], method)
        print(f"{method:<10}{good:>18}{bad:>18}{unclear:>10}{r['agreement']:>12}")

    a, b = "HG-DAgger+Mulligan", "HiL-IDQL+Mulligan"
    first, second = policies["R2-b03", a], policies["R2-b03", b]
    print(f"R2-b03 on 50 matched starts, {a} vs {b}")
    for field in ("credited", *METHODS, "explicit_with_gripper"):
        print(f"{field:<23} {first[field]} vs {second[field]}")
    gap = first["credited"] - second["credited"]
    withheld_a = first["credited"] - first["one95"]
    withheld_b = second["credited"] - second["one95"]
    new_gap = gap - withheld_a + withheld_b
    check((gap, withheld_a, withheld_b, new_gap) == (1, 6, 4, -1), "Ranking change")
    check(first["explicit_with_gripper"] == second["explicit_with_gripper"] == 20, "Tie")
    print(f"Withheld successes at one95: {withheld_a} vs {withheld_b}. "
          f"Lead changed from {gap:+d} to {new_gap:+d}.")
    print("Aggregate checks passed.")


if __name__ == "__main__":
    main()
