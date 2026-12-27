"""Descriptive follow-up on the primary view, after the locked comparison."""
import csv
import statistics
from pathlib import Path

data = list(csv.DictReader((Path(__file__).parent/'results/windows.csv').open()))
for engine in ('jolt', 'godot'):
    sub = [r for r in data if r['engine'] == engine and r['view'] == 'combined' and r['truth']]
    first, tail, cases, pre, gap = [], [], 0, 0, 0
    for r in sub:
        spans = [tuple(map(int, p.split('-'))) for p in r['truth'].split(';')]
        times = [6*i for i, ch in enumerate(r['guard_AB'], 10) if ch == '1']
        matched = [(t, t-start) for t in times for start, end in spans if start <= t < end]
        if not matched:
            continue
        first.append(min(matched)[1])
        pre += sum(t < spans[0][0] for t in times)
        gap += sum(spans[0][0] <= t < spans[-1][1] and
                   not any(a <= t < b for a, b in spans) for t in times)
        extras = [t-spans[-1][1] for t in times if t >= spans[-1][1]]
        if extras:
            cases += 1
            tail.extend(extras)
    print(engine, 'positive episodes', len(sub), 'in-flight hits', len(first),
          'pre-onset samples', pre, 'gap samples', gap, 'tail episodes', cases,
          'tail samples', len(tail), 'at end boundary', tail.count(0))
    for name, ticks in [('first from onset', first), ('tail from exclusive end', tail)]:
        if ticks:
            print(name, 'ms min/median/max',
                  [round(f(ticks)*1000/120, 2) for f in (min, statistics.median, max)])
