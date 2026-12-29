"""Recompute the weight result with Python 3.11+ and no external packages."""
from pathlib import Path
import csv
from statistics import median
from itertools import product

with (Path(__file__).resolve().parent / "weights.csv").open(encoding="utf-8") as f:
    rows=list(csv.DictReader(f))
assert len(rows)==144
pairs={}
for r in rows:
    error, direction, grams, y = int(r["error_pct"]),r["direction"],int(r["g"]),int(r["dy"])
    assert int(r["estimate_g"])*100==grams*(100+error)
    assert r['status']=='ok' and float(r["hold_mm"])<=2 and float(r["hold_deg"])<=1
    pairs.setdefault((error,direction,grams,y),{})[r["mode"]]=r
assert set(pairs)==set(product([-20,0,20],['up','down'],[50,100,150],[-50,-35,35,50]))
print("Estimate error, direction, better paths, median percentage reduction")
for error,direction in product([-20,0,20],['up','down']):
    values=[]
    for key, group in pairs.items():
        if key[:2]!=(error,direction):
            continue
        reference=group['full']
        alternative=group['earlier']
        assert reference['arrival_s']==alternative['arrival_s']
        values.append(100*(1-float(alternative["mid_mm"])/float(reference["mid_mm"])))
    print(f"{error:+3d}% {direction:5s} {sum(v>0 for v in values):2d}/{len(values)} {median(values):+.1f}%")
