"""Check control expectations, pairing, feedback and score consistency."""
import csv
import math
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from protocol import INPUT, OUTPUT, cases


def load(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def total(rows, field='done'):
    return sum(int(r[field]) for r in rows)


if __name__ == '__main__':
    inputs = load(HERE.parent / 'cases.csv')
    runs = load(Path(sys.argv[1]) if len(sys.argv)>1 else HERE / 'out.csv')
    assert len(inputs) == len(runs) == 352
    assert inputs == [dict(zip(INPUT, map(str, row))) for row in cases()]
    assert list(runs[0]) == OUTPUT
    suites = defaultdict(list)
    for c, r in zip(inputs, runs):
        assert c['id'] == r['id'] and all(math.isfinite(float(v)) for v in r.values())
        lift, carry, near, done = (int(r[k]) for k in ('lift','carry','near','done'))
        assert 0 <= near <= carry <= lift <= 1 and 0 <= done <= carry
        if done:
            assert float(r['endZ']) <= 65.001 and math.hypot(float(r['endX']), float(r['endY'])) <= 30.001
        if near:
            assert float(r['preZ']) <= 140.001 and float(r['preTilt']) <= 10.001
        if c['suite']=='control':
            assert lift == carry == int(c['scenario'] in ('wide','blocked'))
            assert done == int(c['scenario']=='wide')
        applied = float(c['fixed'])
        if int(c['feedback']):
            s = float(r['sensed'])
            applied = math.copysign(max(0., min(abs(s), 4.) - float(c['loss'])), s)
        assert abs(applied - float(r['applied'])) <= 1.1e-6
        suites[c['suite']].append({**c, **r})
    for suite, rows in suites.items():
        print(suite, len(rows), 'lift carry near done', *(total(rows, k) for k in ('lift','carry','near','done')),
              'approach passed but missed',sum(r['near']=='1' and r['done']=='0' for r in rows))
    for hz in ('240','480'):
        for lower in ('0','1'):
            group = [r for r in suites['main'] if r['hz']==hz and r['lower']==lower]
            print('main',hz,'lower',lower,'done',total(group),'of',len(group))
    for n in ('0','3'):
        baseline = [r for r in suites['main'] if r['width']=='44' and r['offset']==n and r['lower']=='1']
        print('main 44 mm, lower, offset', n, 'done',total(baseline),'of',len(baseline))
    for value in '123':
        corrected = [r for r in suites['fixed'] if r['fixed']==value]
        pairs = list(zip(baseline, corrected))
        assert len(pairs)==16 and all(all(a[k]==b[k] for k in INPUT[3:11]) for a,b in pairs)
        print('fixed',value,'mm done',total(corrected),'of 16, gain/loss',
              sum(a['done']<b['done'] for a,b in pairs),sum(a['done']>b['done'] for a,b in pairs))
    print('stress scenario, baseline done, feedback done, gained, lost (seven pairs each)')
    for name in dict.fromkeys(r['scenario'] for r in suites['stress']):
        rows = [r for r in suites['stress'] if r['scenario']==name]
        pairs = list(zip(rows[::2],rows[1::2]))
        assert len(pairs)==7
        for a,b in pairs:
            assert a['feedback']=='0' and b['feedback']=='1'
            assert all(a[k]==b[k] for k in INPUT if k not in ('feedback','id'))
            assert a['sensed']==b['sensed'], 'Paired pre-correction readings differed'
        print(name,total(rows[::2]),total(rows[1::2]),
              sum(a['done']<b['done'] for a,b in pairs),sum(a['done']>b['done'] for a,b in pairs))
