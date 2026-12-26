#!/usr/bin/env python3
"""Replay archived case selection without giving selectors unobserved outcomes."""
import argparse
import csv
import hashlib
import json
import random
import statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENGINES = ("mj", "bullet", "jolt", "physx", "drake")
FACTORS = ("hz", "width", "shift", "mu", "offset", "lower")
METHODS = ("random", "coverage", "risk", "adaptive")
BUDGETS = (20, 32, 50)
SEEDS = range(200)

def read_csv(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))

def load(root):
    # Verify exact pinned source blobs, not just names or a current branch.
    manifest = json.loads((HERE / "input-blobs.json").read_text())
    for entry in manifest:
        p = root / entry["path"].split("studies/arm-transfer/")[1]
        b = p.read_bytes()
        assert hashlib.sha1(f"blob {len(b)}\0".encode() + b).hexdigest() == entry["sha"], p
    planned = read_csv(root / "cases.csv")
    assert len(planned) == 352 and len({x["id"] for x in planned}) == len(planned)
    observations = {}
    for e in ENGINES:
        rows = read_csv(root / e / "out.csv")
        assert [r["id"] for r in rows] == [r["id"] for r in planned]
        assert all(r["done"] in ("0", "1") for r in rows)
        observations[e] = {int(r["id"]): int(r["done"]) for r in rows}
        for c in planned:
            if c["suite"] == "control":
                assert observations[e][int(c["id"])] == (1,0,0,0)[int(c["id"]) % 4]
    main = {int(r["id"]): r for r in planned if r["suite"] == "main"}
    assert len(main) == 128
    return main, observations

def make_pool(main, yaw):
    cases = {k:r for k,r in main.items() if r["yaw"] == str(yaw)}
    assert len(cases) == 64
    assert len({tuple(r[f] for f in FACTORS) for r in cases.values()}) == 64
    assert all(len({r[f] for r in cases.values()}) == 2 for f in FACTORS)
    ids = sorted(cases)
    distance = {i:{j:sum(cases[i][f]!=cases[j][f] for f in FACTORS) for j in ids} for i in ids}
    risk = {i:int(cases[i]["width"] == "44" and cases[i]["offset"] == "3") for i in ids}
    return ids, distance, risk

def order(method, ids, distance, risk, seed, reveal, budget=50):
    """Selectors receive only metadata and a callback for requested observations."""
    shuffled = list(ids)
    random.Random(seed).shuffle(shuffled)
    rank = {i:j for j,i in enumerate(shuffled)}
    selected = []
    seen = {}
    remaining = set(ids)
    mins = {i:len(FACTORS)+1 for i in ids}
    for step in range(budget):
        if method == "random":
            nxt = shuffled[step]
        elif method == "risk":
            nxt = max(remaining, key=lambda i:(risk[i],mins[i],-rank[i]))
        elif method == "adaptive" and step >= 8 and (step-8)%2 == 0:
            def score(i):
                near = sorted(selected, key=lambda j:(distance[i][j],rank[j]))[:5]
                p = (sum(seen[j] for j in near)+1)/(len(near)+2)
                return p, mins[i], -rank[i]
            nxt = max(remaining,key=score)
        else:
            nxt = max(remaining, key=lambda i:(mins[i],-rank[i]))
        assert nxt in remaining
        selected.append(nxt)
        remaining.remove(nxt)
        seen[nxt] = bool(reveal(nxt))
        for i in remaining:
            mins[i] = min(mins[i],distance[i][nxt])
    return selected

def metrics(ids, cases, votes):
    k = len(next(iter(votes.values())))
    vals=[sum(votes[i]) for i in ids]
    # Pairwise coverage: among all 15 pairs of six binary factors, count observed combinations.
    combos = {(a,b,cases[i][a],cases[i][b]) for i in ids for n,a in enumerate(FACTORS) for b in FACTORS[n+1:]}
    return {"disagreement":sum(0<v<k for v in vals),
            "unanimous_failure":sum(v==0 for v in vals),
            "any_failure":sum(v<k for v in vals),
            "factor_pair_coverage":len(combos)}

def analyze(root,out):
    main, observations = load(root)
    summary={}
    all_rows=[]
    first_sequences={}
    for count in (5,4):
        engines=ENGINES[:count]
        for yaw in (0,15):
            key=f"{count}engines_yaw{yaw}"
            ids, dist, risk=make_pool(main,yaw)
            votes={i:tuple(observations[e][i] for e in engines) for i in ids}
            truth={i:0<sum(votes[i])<count for i in ids}
            overall=metrics(ids,main,votes)
            results={method:{b:[] for b in BUDGETS} for method in METHODS}
            for seed in SEEDS:
                seqs={}
                for method in METHODS:
                    ordered=order(method,ids,dist,risk,seed,truth.__getitem__)
                    assert len(set(ordered)) == len(ordered)==50
                    seqs[method]=ordered
                    for b in BUDGETS:
                        result=metrics(ordered[:b],main,votes)
                        results[method][b].append(result)
                        all_rows.append([count,yaw,seed,method,b,*result.values()])
                assert seqs["adaptive"][:8]==seqs["coverage"][:8]
                if seed==0:
                    first_sequences[key]=seqs
            groups={}
            for method in METHODS:
                groups[method]={}
                for b in BUDGETS:
                    vals=results[method][b]
                    group={}
                    for m in vals[0]:
                        samples=[v[m] for v in vals]
                        group[m]={"mean":round(statistics.mean(samples),4),
                                  "median":statistics.median(samples),
                                  "min":min(samples),"max":max(samples)}
                    group["disagreement_recall_mean"]=round(group["disagreement"]["mean"]/overall["disagreement"],4) if overall["disagreement"] else None
                    groups[method][str(b)]=group
            # Break ties by mean, then name; this does not affect choices at selection time.
            best=max(METHODS[:3],key=lambda m:(groups[m]["20"]["disagreement"]["median"],groups[m]["20"]["disagreement"]["mean"],m))
            compare={}
            for b in BUDGETS:
                a=[x["disagreement"] for x in results["adaptive"][b]]
                c=[x["disagreement"] for x in results[best][b]]
                diffs=[x-y for x,y in zip(a,c)]
                compare[str(b)]={"wins":sum(x>0 for x in diffs),"ties":sum(x==0 for x in diffs),"losses":sum(x<0 for x in diffs),"median_delta":statistics.median(diffs)}
            gate=(groups["adaptive"]["20"]["disagreement"]["median"]>=groups[best]["20"]["disagreement"]["median"]+2 and compare["20"]["wins"]>=120 and groups["adaptive"]["32"]["disagreement"]["median"]>=groups[best]["32"]["disagreement"]["median"])
            summary[key]={"pool_size":len(ids),"total":overall,"methods":groups,"best_control_at20":best,"adaptive_vs_best":compare,"advance_gate":gate}
    out.mkdir(parents=True,exist_ok=True)
    (out/"summary.json").write_text(json.dumps(summary,indent=2)+"\n")
    (out/"example-sequences.json").write_text(json.dumps(first_sequences,indent=2)+"\n")
    with (out/"runs.csv").open("w",newline="") as f:
        w=csv.writer(f,lineterminator="\n")
        w.writerow(["engines","yaw","seed","method","budget","disagreement","unanimous_failure","any_failure","factor_pair_coverage"])
        w.writerows(all_rows)
    # Compact checked-in distribution; full run data is reproducible locally.
    seedrows={}
    for engines,yaw,seed,method,b,disagreement,*_ in all_rows:
        seedrows.setdefault((engines,yaw,seed),{})[(method,b)]=disagreement
    cols=[(m,b) for m in METHODS for b in BUDGETS]
    with (out/"seed-counts.csv").open("w",newline="") as f:
        w=csv.writer(f,lineterminator="\n")
        w.writerow(["engines","yaw","seed"]+[f"{m}_{b}" for m,b in cols])
        for key,v in sorted(seedrows.items()):
            w.writerow([*key,*[v[c] for c in cols]])
    for k,v in summary.items():
        print(k,"total",v["total"],"best",v["best_control_at20"],"gate",v["advance_gate"])
        for m in METHODS:
            print(" ",m,[v["methods"][m][str(b)]["disagreement"]["median"] for b in BUDGETS])
        print(" ",v["adaptive_vs_best"]["20"])
    return summary

if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--source",type=Path,default=HERE.parent/"arm-transfer")
    p.add_argument("--out",type=Path,default=HERE)
    a=p.parse_args()
    analyze(a.source,a.out)
