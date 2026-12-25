"""Unblind the saved picture-only judgments and join them to published annotations."""
import csv,json,pathlib
root=pathlib.Path(__file__).parent
rv=root/'external_review';results=root/'results'
judgments={x['blind']:x for x in csv.DictReader((rv/'blind_judgments.csv').open())}
key=json.loads((rv/'key.json').read_text())
state={x['id']:x for x in json.loads((results/'external_state.json').read_text())['records']}
rows=[]
for x in key:
 j=judgments[x['blind']];r=state[x['id']]
 rows.append({**x,**j,'state_open':r['state_open'],'state_wait8':r['state_wait8'],'frame_terminal_success':r['end_success'],'place_phases':r['publisher_place_phases']})
p=results/'external_visual.json'
new=json.dumps(rows,indent=2)+'\n'
assert json.loads(new)==json.loads(p.read_text())
p.write_text(new)
print('12 saved judgments merged')
