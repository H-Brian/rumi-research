"""Recount published derived observation counts. No model/weights/network needed."""
from collections import defaultdict
from pathlib import Path
import csv,json
ROOT=Path(__file__).resolve().parent
data=json.loads((ROOT/'summary.json').read_text())
groups=defaultdict(list)
for row in csv.DictReader((ROOT/'query_counts.csv').open()):
    groups[row['condition'],row['decoder'],row['tiou']].append(row)
for (mode,decoder,threshold),rows in groups.items():
    assert len(rows)==len({r['sample_id'] for r in rows})==48
    assert sum(int(r['reference_intervals']) for r in rows)==26
    assert sum(not int(r['reference_intervals']) for r in rows)==22
    fields=['tp','fp','fn','absent_alert']; sums={k:sum(int(r[k]) for r in rows) for k in fields}
    target=(data['rgb'] if mode=='rgb' else data['modes'][mode]['methods'][decoder])['tiou_'+threshold]
    assert sums['tp']+sums['fn']==26
    for k in ['tp','fp','fn']:assert sums[k]==target[k]
    assert sums['absent_alert']==target['negative_queries_with_false_prediction']
    f1=2*sums['tp']/(2*sums['tp']+sums['fp']+sums['fn'])
    assert abs(f1-target['f1'])<1e-12
    if threshold=='0.3' and decoder in ('rgb','sprint2_fixed_seconds'):
        print(mode,sums,'F1',round(f1,4))
assert len(groups)==26
assert all(not v for v in data['gate'].values())
print('Verified',len(groups),'condition/decoder/threshold tables (recount, not inference).')
