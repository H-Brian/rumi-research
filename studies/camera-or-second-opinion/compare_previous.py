"""Compare predictions and endpoint digests to the prior public audit."""
from pathlib import Path
import csv
ROOT=Path(__file__).resolve().parent
def rows(path):
    with (ROOT/path).open() as f: return list(csv.DictReader(f))
def run():
    old={r['episode_index']:r for r in rows('reference.csv')}
    new={r['episode']:r for r in rows('logistic.csv') if r['split']=='reference'}
    images={r['episode']:r for r in rows('integrity.csv')}
    assert len(old)==84 and new.keys()==old.keys()
    for e in new:
        assert images[e]['pair_sha256']==old[e]['final_sha'] and new[e]['y']==old[e]['y']
    print('Matched 84 of 84 published paired thumbnails and labels.')
    for a,b in [('endpoint_front','front_prob'),('endpoint_top','top_prob'),('endpoint','pair_prob')]:
        diff=max(abs(float(new[e][b])-float(old[e][a])) for e in new)
        assert all((float(new[e][b])>=.5)==(float(old[e][a])>=.5) for e in new)
        print(b,'84/84 decisions match, max score difference',diff)
if __name__=='__main__':run()
