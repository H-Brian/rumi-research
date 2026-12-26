"""Recount the saved PyBullet cases without installing the engine."""
import csv
import math
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
with (here.parent / 'cases.csv').open() as f:
    cases = list(csv.DictReader(f))
with (Path(sys.argv[1]) if len(sys.argv) > 1 else here/'out.csv').open() as f:
    outcomes = list(csv.DictReader(f))
assert len(outcomes) == len(cases) == 352
rows = []
for idx,(case,outcome) in enumerate(zip(cases,outcomes)):
    assert idx == int(case['id']) == int(outcome['id'])
    assert all(math.isfinite(float(v)) for v in outcome.values())
    r = {k: float(v) if k not in ('suite','scenario') else v for k,v in (case|outcome).items()}
    rows.append(r)
    for k in ('carry','lift','near','done'):
        assert r[k] in (0,1)
    assert r['lift'] >= r['carry'] >= max(r['done'],r['near'])
    if r['near']:
        assert r['preZ'] <= 140.001 and r['preTilt'] <= 10.001
        assert math.hypot(r['preX'],r['preY']) <= 30.001
    if r['done']:
        assert r['endZ'] <= 65.001 and math.hypot(r['endX'],r['endY']) <= 30.001
    expected = r['fixed']
    if r['feedback']:
        expected = math.copysign(max(0, min(4,abs(r['sensed'])) - r['loss']),r['sensed'])
    assert abs(expected-r['applied']) < 2e-6
for r in rows[:8]:
    assert bool(r['done']) == (r['scenario']=='wide')
    assert bool(r['carry']) == bool(r['lift']) == (r['scenario'] in ('wide','blocked'))

def count(suite, **attrs):
    selected = [r for r in rows if r['suite']==suite and all(r[k]==v for k,v in attrs.items())]
    print(suite, attrs, len(selected),*[int(sum(r[k] for r in selected)) for k in ('lift','carry','near','done')])
print('suite, filter, total, lift, carry, near, done')
count('main')
for lower in (0,1):
    for off in (0,3): count('main',lower=lower,width=44,offset=off)
for c in (1,2,3): count('fixed',fixed=c)
print('scenario, off successes, on successes, gains, losses')
for scenario in dict.fromkeys(r['scenario'] for r in rows if r['suite']=='stress'):
    group = [r for r in rows if r['scenario']==scenario]
    assert len(group)==14
    for a,b in zip(group[::2],group[1::2]):
        assert a['feedback']==0 and b['feedback']==1 and a['sensed']==b['sensed']
        assert all(a[k]==b[k] for k in cases[0] if k not in ('id','feedback'))
    off = [int(r['done']) for r in group[::2]]
    on = [int(r['done']) for r in group[1::2]]
    print(scenario,sum(off),sum(on),sum(a<b for a,b in zip(off,on)),sum(a>b for a,b in zip(off,on)))
