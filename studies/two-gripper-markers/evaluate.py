"""Score pixel-only, causal three-state decisions against 120 Hz contact labels."""
import argparse
import csv
import hashlib
import json
import statistics
import time
from pathlib import Path

import numpy as np
from scipy import ndimage

import baseline as old

VIEWS = ('clear', 'hide_A', 'hide_B', 'small', 'combined', 'blind', 'ambiguous', 'missing')
METHODS = ('raw_A', 'raw_AB', 'guard_A', 'guard_AB')
PREVIOUS = (12, 24, 38, 44)
ENGINES = {'jolt': 'Jolt', 'godot': 'GodotPhysics3D'}


def masks(image):
    r, g, b = np.asarray(image, dtype=np.float32).transpose(2, 0, 1)
    orange = (r > 95) & (r > 1.45*g) & (r > 1.65*b)
    cyan = (r < 80) & (g > 140) & (b > 200) & (b > 1.1*g)
    green = (r < 80) & (g > 150) & (b < 100)
    return orange, cyan, green


def height(mask, camera):
    y, x = np.nonzero(mask)
    if len(x) < 12:
        return np.nan
    return old.plane(camera, np.median(x), np.median(y))


def read_pixels(image, camera):
    orange, cyan, green = masks(image)
    raw = height(orange, camera)
    labels, count = ndimage.label(orange, np.ones((3, 3), dtype=bool))
    guarded = raw
    if count > 1:
        area = np.bincount(labels.ravel())[1:]
        order = np.argsort(area)
        guarded = (np.nan if 2*area[order[-2]] >= area[order[-1]]
                   else height(labels == order[-1]+1, camera))
    return raw, guarded, height(cyan, camera), height(green, camera)


def observations(states, p, replay):
    """Build counterfactual images. Reuse identical frames across views."""
    pair = p['pair']
    # The archived renderer chooses its treatment via (pair//4 + pair%4)%4.
    # Use disjoint render seeds whose treatment is clear and preserve camera order.
    k = 800 + pair
    params = p if replay else dict(p, pair=4*k + (-k) % 4)
    frames, camera, treatment = old.render(states, params)
    assert replay or treatment == 0
    rng = np.random.default_rng((10000 if replay else 11000) + pair)
    data = {v: [] for v in (('old',) if replay else VIEWS)}
    for i, (f, state) in enumerate(zip(frames, states[::6], strict=True)):
        gp = np.array(old.point(state['gripper']))
        gp += [-.065, .027 if treatment == 1 else 0., .05]
        x, y, _ = old.project(camera, gp)
        x, y = (np.array([x, y]) + rng.normal(0, .15, size=2)).astype(int)
        image = f.copy()
        patch = image[y-4:y+5, x-4:x+5]
        assert patch.shape == (9, 9, 3)
        # B never overwrites original A or object pixels.
        assert not any(m.any() for m in masks(patch)[:2])
        patch[:] = (20, 220, 55)
        base = read_pixels(image, camera)
        if replay:
            data['old'].append(base)
            continue
        t = i / 20 - p['start']
        short = .02 < t < .12
        long = -.02 < t < .27
        clutter = -.12 < t < .20
        if not (long or clutter):
            for seq in data.values():
                seq.append(base)
            continue
        orange, cyan, green = masks(image)
        yy, xx = np.nonzero(orange)
        u, w = int(np.median(xx)), int(np.median(yy))
        for v in VIEWS:
            cover_a = (short and v in ('hide_A', 'combined')) or (long and v == 'blind')
            cover_b = (short and v == 'hide_B') or (long and v == 'blind')
            small = clutter and v in ('small', 'combined')
            if not (cover_a or cover_b or small or (long and v in ('ambiguous', 'missing'))):
                data[v].append(base)
                continue
            im = image.copy()
            if cover_a:
                im[cyan] = 103
            if cover_b:
                im[green] = 103
            if small:
                assert not np.any((orange | cyan | green)[w-14:w-4, u+18:u+28])
                im[w-14:w-4, u+18:u+28] = (220, 80, 25)
            if v == 'ambiguous':
                # A fixed independent decoy near the left edge, never touching the target.
                assert xx.min() > 40
                im[100:120, 12:32] = (220, 80, 25)
            if v == 'missing':
                im[orange] = 103
            data[v].append(read_pixels(im, camera))
    return data


def decide(features, guard, backup):
    arr = np.asarray(features)
    z, a, b = arr[:, int(guard)], arr[:, 2], arr[:, 3]
    out = []
    for i in range(10, len(arr)):
        window = slice(i-2, i+1)
        g = a if np.isfinite(a[window]).all() else b if backup else a
        if not np.isfinite(z[window]).all() or not np.isfinite(g[window]).all():
            out.append('?')
            continue
        speed = (z[i] - z[i-2]) / .1
        relative = ((z[i] - g[i]) - (z[i-2] - g[i-2])) / .1
        out.append('1' if z[i] > .032 and speed < -.22 and relative < -.18 else '0')
    return ''.join(out)


def evaluate_episode(engine, cohort, episode):
    p, states = episode['params'], episode['states']
    assert [s['step'] for s in states] == list(range(360))
    intervals = [(round(a*120), round(b*120)) for a, b in old.labels(states, p)]
    for view, obs in observations(states, p, cohort == 'replay').items():
        row = dict(engine=engine, cohort=cohort, id=p['id'], pair=p['pair'],
                   motion=p['condition'], view=view,
                   truth=';'.join(f'{a}-{b}' for a, b in intervals))
        for method in METHODS:
            settings = (method.startswith('guard'), method.endswith('AB'))
            row[method] = decide(obs, *settings)
            for cut in (15, 20, 25, 36):
                assert decide(obs[:cut], *settings) == row[method][:cut-10]
        yield row


def score(rows, method):
    hits, missed, false, outside, fully_unknown = [], [], [], [], []
    neg_unknown, pos_unknown = [], []
    delays, unknown_windows, any_unknown = [], 0, 0
    positives = sum(bool(r['truth']) for r in rows)
    for row in rows:
        code, key = row[method], row['id']
        alerts = {6*i for i, c in enumerate(code, 10) if c == '1'}
        unknown = {6*i for i, c in enumerate(code, 10) if c == '?'}
        unknown_windows += len(unknown)
        any_unknown += int(bool(unknown))
        if not alerts and unknown:
            (pos_unknown if row['truth'] else neg_unknown).append(key)
        if not row['truth']:
            if alerts:
                false.append(key)
            continue
        intervals = [list(map(int, token.split('-'))) for token in row['truth'].split(';')]
        actual = {i for a, b in intervals for i in range(a, b) if i % 6 == 0}
        if actual and actual <= unknown:
            fully_unknown.append(key)
        if alerts - actual:
            outside.append(key)
        matching = sorted(alerts & actual)
        if matching:
            hits.append(key)
            t = matching[0]
            delays.append(next(t-a for a, b in intervals if a <= t < b))
        else:
            missed.append(key)
    return dict(positive=positives, negative=len(rows)-positives, hits=len(hits),
                false=len(false), outside=len(outside), fully_unknown=len(fully_unknown),
                unknown_windows=unknown_windows, any_unknown=any_unknown,
                unknown_positive=len(pos_unknown), unknown_negative=len(neg_unknown),
                unknown=len(pos_unknown)+len(neg_unknown),
                all_clear=len(rows)-len(set(hits+outside+false+pos_unknown+neg_unknown)),
                median_delay_ms=round(statistics.median(delays)*1000/120, 2) if delays else None,
                missed_ids=missed, false_ids=false)


def summarize(rows):
    result = {}
    for v in ('old',) + VIEWS:
        sub = [r for r in rows if r['view'] == v]
        assert len(sub) == (48 if v == 'old' else 64)
        s = {m: score(sub, m) for m in METHODS}
        for variant in ('raw', 'guard'):
            a, ab = s[variant+'_A'], s[variant+'_AB']
            s[variant+'_gained'] = sorted(set(a['missed_ids']) - set(ab['missed_ids']))
            s[variant+'_lost'] = sorted(set(ab['missed_ids']) - set(a['missed_ids']))
        result[v] = s
    assert result['old']['raw_A']['missed_ids'] == list(PREVIOUS)
    primary = result['combined']
    a, ab = primary['guard_A'], primary['guard_AB']
    checks = dict(size=min(ab['positive'], ab['negative']) >= 30,
                  recall=ab['hits'] >= .90*ab['positive'],
                  gain=ab['hits'] >= a['hits'] + 3,
                  negatives=ab['false'] <= min(1, a['false']),
                  unknown=ab['unknown'] <= .10*(ab['positive']+ab['negative']))
    for view in ('clear', 'hide_B'):
        s = result[view]
        checks[view] = not s['guard_lost'] and not (
            set(s['guard_AB']['false_ids']) - set(s['guard_A']['false_ids']))
    for view in ('blind', 'ambiguous', 'missing'):
        s = result[view]['guard_AB']
        checks[view] = s['any_unknown'] == s['positive']+s['negative'] and not s['all_clear']
    return dict(views=result, checks=checks, passed=all(checks.values()))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--fresh', type=Path, default=Path('physics/results'))
    parser.add_argument('--replay', type=Path, default=Path('replay'))
    parser.add_argument('--out', type=Path, default=Path('rerun'))
    args = parser.parse_args()
    begin = time.perf_counter()
    rows, inputs = [], {}
    for engine in ENGINES:
        for cohort in ('replay', 'fresh'):
            path = getattr(args, cohort) / (engine + '.jsonl')
            inputs[cohort+'/'+path.name] = digest(path)
            for line in path.read_text().splitlines():
                rows.extend(evaluate_episode(engine, cohort, json.loads(line)))
            print(engine, cohort, 'observations complete', flush=True)
    results = {e: summarize([r for r in rows if r['engine'] == e]) for e in ENGINES}
    args.out.mkdir(parents=True, exist_ok=True)
    csv_path = args.out / 'windows.csv'
    with csv_path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    results['passed_both'] = all(results[e]['passed'] for e in ENGINES)
    results['inputs'] = inputs
    results['windows_sha256'] = digest(csv_path)
    (args.out / 'summary.json').write_text(json.dumps(results, indent=2)+'\n')
    print('passed both:', results['passed_both'], 'seconds:', round(time.perf_counter()-begin, 2))


if __name__ == '__main__':
    main()
