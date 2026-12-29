"""Compare re-runs to the 16 December source at the precision of its CSV."""
import csv,json
from pathlib import Path
def check(filename):
    source = [r for r in csv.DictReader(open(filename)) if r["arm"]=="rs" and r["controller"].endswith("_ppo")]
    assert len(source)==8
    columns=list(source[0])[3:]
    table=[]
    for file in ("dec16.jsonl","reference.jsonl"):
        results=[json.loads(row) for row in open(file)]
        assert len(results)==8
        for r,obs in zip(source,results):
            assert abs(obs['payload_kg']*1000-float(r['payload_g']))<1e-9
            assert obs['pose_blend']==(r['controller']=="blended_ppo")
            diff=[k for k in columns if float(r[k])!=obs[k]]
            table.append([file,r['payload_g'],r['controller'],len(columns)-len(diff),','.join(diff)])
    for row in table:print(row[:4])
    print("Agreements per version, out of 64:",sum(t[3] for t in table[:8]),sum(t[3] for t in table[8:]))
if __name__=="__main__":
    import sys
    check(sys.argv[1])
