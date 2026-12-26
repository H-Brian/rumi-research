import csv,json,pathlib,math,itertools,argparse,collections
ROOT=pathlib.Path(__file__).parent
a=argparse.ArgumentParser();a.add_argument('--dev',action='store_true');a.add_argument('--allow-partial',action='store_true');args=a.parse_args()
cases=json.loads((ROOT/('dev_cases.json' if args.dev else 'cases.json')).read_text())
folder=ROOT/('dev' if args.dev else 'results')
rows=[]
for e,hz in itertools.product(['Bullet','MuJoCo','Jolt'],[240,480]):
 p=folder/f'{e}-{hz}.csv'
 if not p.exists():
  if args.allow_partial: continue
  raise SystemExit(f'Missing {p}')
 r=collections.defaultdict(list)
 for v in csv.DictReader(p.open()):
  r[int(v['id'])].append({k:float(w) for k,w in v.items() if k!='id'})
 assert len(r)==len(cases),(p,len(r),len(cases))
 for c in cases:
  rr=r[c['id']]
  assert len(rr)==151 and all(abs(v['t']-i*.05)<1e-6 for i,v in enumerate(rr)),(p,c['id'],len(rr))
  assert all(math.isfinite(n) for v in rr for n in v.values())
  assert all(abs(v['x'])<.48 and abs(v['y'])<.48 for v in rr),(p,c['id'],'escaped cell')
  def select(a,b):return [v for v in rr if a<=v['t']<=b]
  lift_interval=select(2.55,2.85);carry_interval=select(4.05,4.25);end=rr[-6:];pre=select(5.1,5.2)
  lift=all(v['z']>.12 and math.hypot(v['x'],v['y']+.16)<.05 for v in lift_interval)
  carry=all(v['z']>.16 and math.hypot(v['x'],v['y']-.16)<.05 for v in carry_interval)
  placed=all(v['z']<.075 and math.hypot(v['x'],v['y']-.16)<.07 and v['speed']<.03 and not(v['left'] or v['right']) for v in end)
  entry=all(v['z']<.14 and math.hypot(v['x'],v['y']-.16)<.03 and v['tilt_deg']<10 for v in pre)
  full=lift and carry and placed
  out=dict(engine=e,hz=hz,**c,lift=lift,carry=carry,placed=placed,full=full,entry_proxy=entry,bilateral_lift_samples=sum(bool(v['left'] and v['right']) for v in lift_interval),bilateral_carry_samples=sum(bool(v['left'] and v['right']) for v in carry_interval),pre_release_z_mm=round(pre[-1]['z']*1000,3),final_z_mm=round(end[-1]['z']*1000,3),final_dist_mm=round(math.hypot(end[-1]['x'],end[-1]['y']-.16)*1000,3),max_height_mm=round(max(v['z'] for v in rr)*1000,3),max_force_N=max(v['force_max'] for v in rr))
  rows.append(out)
 if args.dev:
  group=rows[-len(cases):]
  print(e,hz,[(v['name'],v['lift'],v['carry'],v['placed'],v['full']) for v in group])
  assert group[0]['full'] and not group[1]['lift'] and group[2]['lift'] and group[2]['carry'] and not group[2]['placed'] and not group[3]['lift'],(e,hz,'control failed')
if args.dev: print('All available dev controls passed');raise SystemExit
out=folder/'outcomes.csv'
with out.open('w') as f:
 w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
(folder/'outcomes.json').write_text(json.dumps(rows,separators=(',',':'))+'\n')
by={(r['engine'],r['hz'],r['id']):r for r in rows}
for e,hz in itertools.product(['Bullet','MuJoCo','Jolt'],[240,480]):
 subset=[v for v in rows if v['engine']==e and v['hz']==hz]
 if not subset:continue
 print(e,hz)
 for mode in ['high','lower']:
  rr=[v for v in subset if v['mode']==mode]
  print(' ',mode,'n',len(rr),'lift',sum(v['lift'] for v in rr),'carry',sum(v['carry'] for v in rr),'placed',sum(v['placed'] for v in rr),'full',sum(v['full'] for v in rr),'entry proxy',sum(v['entry_proxy'] for v in rr))
 pairs=[(by[e,hz,i],by[e,hz,i+1]) for i in range(0,len(cases),2)]
 print('  paired lower gains/losses',sum(not x['full'] and y['full'] for x,y in pairs),sum(x['full'] and not y['full'] for x,y in pairs))
for hz in [240,480]:
 for e1,e2 in itertools.combinations(['Bullet','MuJoCo','Jolt'],2):
  if not all((e,hz,0) in by for e in [e1,e2]):continue
  print('engine disagreement',hz,e1,e2,sum(by[e1,hz,i]['full']!=by[e2,hz,i]['full'] for i in range(len(cases))))
for e in ['Bullet','MuJoCo','Jolt']:
 if not all((e,h,0) in by for h in [240,480]):continue
 print('time-step disagreement',e,sum(by[e,240,i]['full']!=by[e,480,i]['full'] for i in range(len(cases))))
