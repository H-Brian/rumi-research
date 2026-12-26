"""Exploratory shoulder play with the original simulation and feedback."""
import csv
from pathlib import Path
from unittest.mock import patch

import simulate
import followup

HERE = Path(__file__).resolve().parent
BASE = simulate.target


def with_play(scenario):
    """New per-trial state. Use the initial q at t=0, hold inside the play band."""
    transmitted = None

    def drive(*args):
        nonlocal transmitted
        q, *rest = BASE(*args)
        if transmitted is None:
            transmitted = q
        else:
            transmitted = followup.transmit(q, transmitted, scenario)
        return (transmitted, *rest)
    return drive


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def trial(row):
    with patch.object(simulate, 'target', with_play(row["scenario"])):
        return simulate.trial(row)


def key(row):
    return tuple(float(row[k]) for k in simulate.protocol.INPUT[3:])


def run():
    rows = read(HERE.parent / 'extra.csv')
    assert rows == [dict(zip(simulate.protocol.INPUT, map(str,r))) for r in followup.rows()]
    inputs = read(HERE.parent / 'cases.csv')
    original = read(HERE / 'out.csv')
    assert len(original) == len(inputs)
    known = {key(c): tuple(float(o[k]) for k in simulate.protocol.OUTPUT[1:])
             for c, o in zip(inputs, original)}
    assert [key(r) for r in rows[:8]] == [key(r) for r in inputs[:8]]
    results = []
    verified = 0
    for i, row in enumerate(rows):
        values = trial(row)
        if i < 8:
            assert values[3:5] + [values[6]] == [[1,1,1],[0,0,0],[1,1,0],[0,0,0]][i%4]
        if row["scenario"] == "play0":
            assert key(row) in known
        if row['scenario'] not in ('play25','play50') and key(row) in known:
            assert tuple(values[1:]) == known[key(row)], row['id']
            verified += 1
        results.append(values)
    print('Control checks passed: 8. All output values match the reference for',
          verified, 'unperturbed rows, controls included.')
    return results


if __name__ == '__main__':
    results = run()
    assert results == run(), 'Repeat differed'
    with (HERE / 'extra-out.csv').open('w') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(simulate.protocol.OUTPUT)
        w.writerows(results)
    print('Repeat exactly matched all', len(results), 'rows.')
