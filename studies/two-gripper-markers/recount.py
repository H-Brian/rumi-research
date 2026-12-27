#!/usr/bin/env python3
"""Recount episode decisions from windows.csv with the Python standard library.

Each 50-character sequence covers video frames 10 through 59. Their physical
timestamps are ticks 60, 66, ..., 354. All reference intervals are half open.
This checks completeness and scoring, not the renderer or the physics labels.
"""
import argparse
import csv
import json
import io
import re
import statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENGINES = {"jolt": "Jolt", "godot": "GodotPhysics3D"}
VIEWS = {"replay": ("old",), "fresh": ("clear", "hide_A", "hide_B", "small",
                                       "combined", "blind", "ambiguous", "missing")}
METHODS = ("raw_A", "raw_AB", "guard_A", "guard_AB")
PAIRS = {"replay": 24, "fresh": 32}
HEADER = ["engine", "cohort", "id", "pair", "motion", "view", "truth", *METHODS]
TICKS = range(60, 360, 6)


def check(test, message):
    if not test:
        raise ValueError(message)


def intervals(text):
    """Parse all intervals without inferring outcomes from episode IDs."""
    spans = []
    for pair in text.split(";") if text else ():
        check(re.fullmatch(r"[0-9]+-[0-9]+", pair), f"bad reference {text!r}")
        a, b = map(int, pair.split("-"))
        check(60 <= a < b <= 360 and b-a >= 3 and (not spans or spans[-1][1] < a),
              f"invalid, overlapping or nonmaximal reference {text!r}")
        spans.append((a, b))
    return tuple(spans)


def read_csv(source, pairs):
    data = {(engine, cohort, view): {} for engine in ENGINES
            for cohort in VIEWS for view in VIEWS[cohort]}
    truth = {}
    reader = csv.DictReader(source)
    check(reader.fieldnames == HEADER, f"expected CSV header {HEADER}")
    for row in reader:
        msg = f"line {reader.line_num}"
        check(None not in row and None not in row.values(), msg + " malformed CSV")
        e, c, v = row["engine"], row["cohort"], row["view"]
        check((e, c, v) in data, msg + " unexpected engine, cohort or view")
        i, p, m = (int(row[k]) for k in ("id", "pair", "motion"))
        check(p == i//2 and m == p%4, msg + " mismatched pair or motion")
        group = data[e, c, v]
        check(i not in group, msg + " duplicate episode within view")
        spans = intervals(row["truth"])
        check(truth.setdefault((e, c, i), spans) == spans, msg + " truth changed by view")
        for name in METHODS:
            check(re.fullmatch(r"[01?]{50}", row[name]), msg + " invalid sequence " + name)
        for left in ("raw_A", "guard_A"):
            check(all(a == "?" or a == b for a, b in zip(row[left], row[left+"B"])),
                  msg + " B changed a valid A decision for " + left)
        group[i] = (spans, {name: row[name] for name in METHODS})
    for (e, c, v), group in data.items():
        expected = set(range(2 * pairs[c]))
        check(set(group) == expected,
              f"{e}/{c}/{v} missing {sorted(expected-set(group))}, extra {sorted(set(group)-expected)}")
    return data


def verify_replay(data, previous):
    """Sprint 6 stored booleans, so compare every alert tick and all labels."""
    for e, full_name in ENGINES.items():
        group = data[e, "replay", "old"]
        items = previous[full_name]["details"]
        check(sorted(r["id"] for r in items) == sorted(group), e + " old roster differs")
        for row in items:
            i = row["id"]
            msg = f"{e} replay {i}"
            spans, methods = group[i]
            check((row["pair"], row["motion"]) == (i//2, (i//2)%4), msg + " old pair differs")
            check(tuple((round(a*120), round(b*120)) for a, b in row["truth"]) == spans,
                  msg + " old truth differs")
            old = {frame*6 for a, b in row["predictions"]["causal_relative"]
                   for frame in range(round(a*20), round(b*20)) if frame >= 10}
            new = {t for t, flag in zip(TICKS, methods["raw_A"]) if flag == "1"}
            check(old == new, msg + f" old alert ticks differ at {sorted(old ^ new)}")


def measure(spans, sequence):
    state = dict(zip(TICKS, sequence))
    flight = {t: a for a, b in spans for t in TICKS if a <= t < b}
    alerts = {t for t in TICKS if state[t] == "1"}
    unknown = {t for t in TICKS if state[t] == "?"}
    hits = alerts.intersection(flight)
    first = min(hits) if hits else None
    return dict(
        positive=bool(spans), hit=bool(hits), false=bool(not spans and alerts),
        unknown=bool(not alerts and unknown), any_unknown=bool(unknown),
        all_clear=not alerts and not unknown,
        all_flight_unknown=bool(flight) and set(flight) <= unknown,
        unsampled=bool(spans and not flight), outside=bool(spans and alerts.difference(flight)),
        delay_ticks=None if first is None else first - flight[first],
        unknown_ticks=len(unknown), flight_ticks=len(flight),
        unknown_flight_ticks=len(unknown.intersection(flight)),
    )


def tally(by_id):
    rows = list(by_id.values())
    counts = {key: sum(row[key] for row in rows) for key in rows[0] if key != "delay_ticks"}
    times = [r["delay_ticks"] for r in rows if r["hit"]]
    pos, hits, fa = counts["positive"], counts["hit"], counts["false"]
    missed = sorted(i for i, r in by_id.items() if r["positive"] and not r["hit"])
    unknown_pos = sum(r["unknown"] and r["positive"] for r in rows)
    return dict(**counts, negative=len(rows)-pos, misses=missed,
                unknown_positive=unknown_pos, unknown_negative=counts["unknown"]-unknown_pos,
                false_ids=sorted(i for i, r in by_id.items() if r["false"]),
                episode_f1=2*hits/(pos+hits+fa) if pos+hits+fa else None,
                median_delay_s=statistics.median(times)/120 if times else None)


def compare(a, b):
    return {name: sorted(i for i in a if a[i][what] == before and b[i][what] != before)
            for name, what, before in (("gains", "hit", False), ("losses", "hit", True),
                                       ("new_false", "false", False), ("removed_false", "false", True))}


def recount(group):
    scores = {m: {i: measure(s, d[m]) for i, (s, d) in group.items()} for m in METHODS}
    result = {m: tally(scores[m]) for m in METHODS}
    for left, right in (("raw_A", "raw_AB"), ("guard_A", "guard_AB"),
                        ("raw_A", "guard_A"), ("raw_AB", "guard_AB")):
        result[left + "_to_" + right] = compare(scores[left], scores[right])
    return result

def gate(views):
    primary = views["combined"]
    a, ab = primary["guard_A"], primary["guard_AB"]
    criteria = {
        "support": min(ab["positive"], ab["negative"]) >= 30,
        "recall": 10*ab["hit"] >= 9*ab["positive"],
        "gain": ab["hit"] - a["hit"] >= 3,
        "false": ab["false"] <= min(1, a["false"]),
        "unknown": 10*ab["unknown"] <= ab["positive"] + ab["negative"],
    }
    for view in ("clear", "hide_B"):
        changes = views[view]["guard_A_to_guard_AB"]
        criteria[view] = not changes["losses"] and not changes["new_false"]
    for view in ("blind", "ambiguous", "missing"):
        r = views[view]["guard_AB"]
        criteria[view] = r["any_unknown"] == r["positive"] + r["negative"] and not r["all_clear"]
    return dict(criteria, passed=all(criteria.values()))


def audit(data):
    output = {}
    for e in ENGINES:
        views = {view: recount(data[e, c, view]) for c in VIEWS for view in VIEWS[c]}
        output[e] = {"views": views, "gate": gate(views)}
    return output


def concise(output):
    print("Engine view method hits/pos false/neg unknown-episodes any-unknown "
          "unknown-windows all-flight-unknown outside median-delay-ms gains/losses")
    for e, result in output.items():
        for v, stats in result["views"].items():
            for m in METHODS:
                row = stats[m]
                delay = row["median_delay_s"]
                delta = "-"
                if m.endswith("AB"):
                    both = stats[m[:-1] + "_to_" + m]
                    delta = f"{len(both['gains'])}/{len(both['losses'])}"
                print(e, v, m, f"{row['hit']}/{row['positive']}", f"{row['false']}/{row['negative']}",
                      row["unknown"], row["any_unknown"], row["unknown_ticks"],
                      row["all_flight_unknown"], row["outside"],
                      "-" if delay is None else f"{delay*1000:.2f}", delta)
        replay = result["views"]["old"]
        print(e, "old raw_A missed IDs", replay["raw_A"]["misses"],
              "recovered with raw_AB", replay["raw_A_to_raw_AB"]["gains"])
        print(e, "gate", result["gate"])


def self_test():
    """Exercise the CSV validation and time-edge cases without experiment data."""
    spans = intervals("60-66;71-75")
    check(measure(spans, "001".ljust(50, "0"))["delay_ticks"] == 1, "second onset")
    end = measure(spans, "01".ljust(50, "0"))
    check(end["outside"] and not end["hit"], "right endpoint incorrectly included")
    late = measure(((60, 66),), "?1".ljust(50, "0"))
    check(late["all_flight_unknown"] and not late["unknown"] and late["outside"],
          "late alert must not erase unknown flight")
    masked = measure((), "?".ljust(50, "0"))
    check(masked["unknown"] and not masked["all_flight_unknown"], "unknown negative")
    false = measure((), "?1".ljust(50, "0"))
    check(false["false"] and not false["unknown"] and false["any_unknown"], "alert precedence")
    unsampled = measure(((61, 64),), "?"*50)
    check(unsampled["unsampled"] and not unsampled["all_flight_unknown"], "unsampled flight")
    template = [",".join(HEADER)]
    for e in ENGINES:
        for c, views in VIEWS.items():
            for v in views:
                for i in (0, 1):
                    entry = [e, c, str(i), "0", "0", v, "" if i else "60-66"]
                    template.append(",".join(entry + ["?"*50, str(1-i)*50]*2))
    def read(lines):
        return read_csv(io.StringIO("\n".join(lines)), {"fresh": 1, "replay": 1})
    result = audit(read(template))
    for solver in result.values():
        old = solver["views"]["old"]
        check(old["guard_A_to_guard_AB"]["gains"] == [0], "wrong paired gains")
        check(old["guard_A"]["misses"] == [0], "unknown positive removed")
        check(not solver["gate"]["passed"], "inadequate cohort passed")
    for broken in (template[:-1], template+[template[-1]],
                   template[:-1]+[template[-1][:-1]], template[:-1]+[template[-1].replace(",,", ",60-66,")]):
        try:
            read(broken)
        except ValueError:
            continue
        raise ValueError("broken roster, sequence or label was accepted")
    print("Recount self-test passed.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_path", nargs="?", type=Path, default=HERE/"results/windows.csv")
    parser.add_argument("--prior", type=Path, help="Sprint 6 results/summary.json")
    parser.add_argument("--json", action="store_true", help="full counts and paired ID lists")
    parser.add_argument("--self-test", action="store_true", help="only run synthetic checks")
    args = parser.parse_args()
    if args.self_test:
        self_test()
        return
    with args.csv_path.open(newline="", encoding="utf-8-sig") as f:
        data = read_csv(f, PAIRS)
    prior = args.prior or HERE.parent/"sprint6/results/summary.json"
    checked = args.prior is not None or prior.is_file()
    if checked:
        verify_replay(data, json.loads(prior.read_text(encoding="utf-8")))
    output = audit(data)
    if args.json:
        print(json.dumps(dict(output, replay_verified=checked), indent=2))
    else:
        print("Replay labels and original alert ticks match Sprint 6." if checked else
              "Sprint 6 cross-check unavailable. Supply --prior PATH to verify replay.")
        concise(output)


if __name__ == "__main__":
    main()
