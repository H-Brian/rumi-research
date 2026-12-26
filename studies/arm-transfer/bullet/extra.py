"""Follow-up only: add path-dependent shoulder play to the frozen Bullet model."""
from pathlib import Path
import csv
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

import bullet as sim

HERE = Path(__file__).resolve().parent
PLAY = {'play25': .25, 'play50': .50}


def trial(row):
    h = math.radians(PLAY.get(row[2], 0))
    if not h:
        return sim.trial(row)

    original = sim.step
    transmitted = sim.target(0,0,0,False,0)[0]  # all variants have identical q(0)

    def with_play(arm, command):
        nonlocal transmitted
        q = command[0]
        transmitted = max(q-h, min(q+h, transmitted))
        original(arm, (transmitted, *command[1:]))

    sim.step = with_play
    try:
        return sim.trial(row)
    finally:
        sim.step = original


def read(path, expected):
    with path.open() as f:
        rows = list(csv.reader(f))
    assert rows.pop(0) == expected
    return rows


def validate(rows, results):
    assert len(rows) == len(results)
    old_rows = read(HERE.parent/'cases.csv', sim.protocol.INPUT)
    old_data = read(HERE/'out.csv', sim.protocol.OUTPUT)
    key = lambda r: tuple(map(float,r[3:]))
    reference = {key(a): b[1:] for a,b in zip(old_rows, old_data, strict=True)}
    checked = []
    for r,out in zip(rows,results):
        assert r[0] == out[0] and all(math.isfinite(float(v)) for v in out)
        if r[2] not in PLAY and key(r) in reference:
            assert out[1:] == reference[key(r)], (r,out)
            checked.append(r[0])
    assert len(checked) >= 8
    print(f'{len(rows)} rows checked, including {len(checked)} original matching inputs.')


def main():
    rows = read(HERE.parent/'extra.csv', sim.protocol.INPUT)
    assert rows[:8] == read(HERE.parent/'cases.csv',sim.protocol.INPUT)[:8]
    assert set(PLAY) <= {r[2] for r in rows}
    if len(sys.argv) == 1:
        validate(rows, read(HERE/'extra-out.csv', sim.protocol.OUTPUT))
        return
    sim.connect()
    controls = [trial(row) for row in rows[:8]]
    sim.p.disconnect()
    print('Eight controls passed.', flush=True)
    with ProcessPoolExecutor(max_workers=2, mp_context=get_context('spawn'), initializer=sim.connect) as pool:
        data = controls + list(pool.map(trial,rows[8:]))
    path = Path(sys.argv[1])
    with path.open('x',newline='') as f:
        writer = csv.writer(f,lineterminator='\n')
        writer.writerow(sim.protocol.OUTPUT)
        writer.writerows(data)
    validate(rows,read(path,sim.protocol.OUTPUT))


if __name__=='__main__':
    main()
