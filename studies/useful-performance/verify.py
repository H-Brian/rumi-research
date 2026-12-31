"""Check the report from the raw logs using a full enumeration and integer cutoffs."""
import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def verify(log, report):
    with log.open(newline='') as f:
        rows = list(csv.DictReader(f))
    if len(rows) != 960 or {int(r['seed']) for r in rows} != set(range(330000, 330960)):
        raise ValueError('missing or duplicated trial')
    # Plan order specifies tie priority. Times are hundredths of a simulated second.
    costs = {'before': 0, 'even': 1808, 'gap': 1808, 'random': 1808, 'even8': 3616, 'failure': 3616}
    blocks = {}
    for i in range(1, 25):
        sample = [r for r in rows if int(r['starter']) == i]
        if len(sample) != 40 or any((int(r['seed'])-330000)//40 != i-1 for r in sample):
            raise ValueError('unexpected block membership')
        blocks[i] = {m: 40-sum(int(r[m]) == 0 for r in sample) for m in costs}
    dev = {m: sum(blocks[i][m] for i in range(1, 13)) for m in costs}
    second = {m: [blocks[i][m] for i in range(13, 25)] for m in costs}
    expected = dict(starts_per_half=480, check_sets=12,
                    fixed_even_check_lifts=sum(second['even']), targets=[])
    for target in (90, 95, 98, 99):
        needed = (480 * target + 99) // 100
        passing = [m for m in costs if dev[m] >= needed]
        m = min(passing, key=lambda p: (costs[p], -dev[p])) if passing else None
        inspected = {p: dev[p] for p in costs if not m or costs[p] <= costs[m]}
        hits = sum(second[m]) if m else None
        group_cutoff = (40 * target + 99) // 100
        expected['targets'].append(dict(
            target_percent=target, development_lifts=inspected,
            development_outcomes=len(inspected)*480, choice=m,
            extra_motion_seconds_per_set=costs[m]/100 if m else None,
            check_lifts=hits,
            check_sets_meeting_target=sum(n >= group_cutoff for n in second[m]) if m else None,
            verdict='abstain' if not m else ('met' if hits >= needed else 'missed')))
    if report != expected:
        raise ValueError('the report disagrees with a full recount')


if __name__ == '__main__':
    result = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / 'results.json'
    verify(HERE.parent / 'camera-practice' / 'trials.csv', json.loads(result.read_text()))
    print('Four decisions and all counts verified.')
