"""Choose a practice plan using existing simulated lifts. Python 3.9+, no imports from the simulator."""
import csv
import hashlib
import io
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / 'camera-practice' / 'trials.csv'
DIGEST = '8b04a9153d692765405adc33fc33c7c88da04f4d2dafc44435f2b76fd24fb8ec'
TARGETS = (90, 95, 98, 99)
# Within a batch, earlier names win equal development counts.
BATCHES = ((0, ('before',)), (4, ('even', 'gap', 'random')), (8, ('even8', 'failure')))


def read(path=SOURCE):
    # Normalize line endings for checkouts that convert LF to CRLF.
    raw = path.read_bytes().replace(b'\r\n', b'\n')
    if hashlib.sha256(raw).hexdigest() != DIGEST:
        raise ValueError('trials.csv does not match the study source')
    rows = list(csv.DictReader(io.StringIO(raw.decode())))
    if len(rows) != 960:
        raise ValueError('expected 24 blocks of 40')
    for i, row in enumerate(rows):
        if (int(row['starter']), int(row['seed'])) != (i // 40 + 1, 330000 + i):
            raise ValueError('unexpected block or trial order')
    return rows[:480], rows[480:]


def lift_count(rows, plan):
    return sum(int(r[plan]) >= 1 for r in rows)


def propose(development, target):
    trace = {}
    for motions, plans in BATCHES:
        counts = {plan: lift_count(development, plan) for plan in plans}
        trace.update(counts)
        winner = max(plans, key=counts.get)
        if counts[winner] * 100 >= target * len(development):
            return winner, motions, trace
    return None, None, trace


def replay(path=SOURCE):
    development, check = read(path)
    frozen = {t: propose(development, t) for t in TARGETS}
    results = []
    for target, (choice, motions, trace) in frozen.items():
        row = dict(target_percent=target, development_lifts=trace,
                   development_outcomes=len(development)*len(trace), choice=choice,
                   extra_motion_seconds_per_set=None, check_lifts=None,
                   check_sets_meeting_target=None, verdict='abstain')
        if choice:
            total = lift_count(check, choice)
            blocks = [lift_count(check[i:i+40], choice) for i in range(0, len(check), 40)]
            row.update(extra_motion_seconds_per_set=round(motions*226*0.02, 2),
                       check_lifts=total,
                       check_sets_meeting_target=sum(100*n >= 40*target for n in blocks),
                       verdict='met' if 100*total >= target*len(check) else 'missed')
        results.append(row)
    return dict(starts_per_half=len(check), check_sets=len(check)//40,
                fixed_even_check_lifts=lift_count(check, 'even'), targets=results)


if __name__ == '__main__':
    print(json.dumps(replay(), indent=2))
