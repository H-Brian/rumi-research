"""Independent integer-tick recount of the published episode alert metrics."""
import json,sys
from pathlib import Path
data=json.loads(Path(sys.argv[1] if len(sys.argv)>1 else 'results/summary.json').read_text())
for solver in ('Jolt','GodotPhysics3D'):
    rows=data[solver]['details']
    assert len(rows)==48 and sorted(r['id'] for r in rows)==list(range(48))
    for method,reported in data[solver]['all'].items():
        hits=false=0
        missed=[]
        for row in rows:
            if row['truth']:
                actual={i for i in range(60) if any(round(a*120)<=6*i<round(b*120) for a,b in row['truth'])}
                alerts={i for a,b in row['predictions'][method] for i in range(round(a*20),round(b*20))}
                yes=bool(actual&alerts);hits+=yes
                if not yes:missed.append(row['id'])
            else:false+=bool(row['predictions'][method])
        assert hits==reported['in_flight_alerts'] and false==reported['false_alert_episodes'],(solver,method)
        print(solver,method,'hits',hits,'false alerts',false,'missed id',missed)
print('All eight method/engine counts agree.')
