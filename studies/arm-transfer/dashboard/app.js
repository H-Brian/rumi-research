'use strict';
const el=id=>document.getElementById(id);
const names={mj:'MuJoCo',bullet:'Bullet',jolt:'Jolt',physx:'PhysX',drake:'Drake'};
const engines=Object.keys(names),headers=raw[0],rows=raw.slice(1).map(row=>Object.fromEntries(headers.map((key,i)=>[key,row[i]])));
const grids={};
for(const r of rows){
 const k=r.grid+r.id;
 if(!grids[k])grids[k]={...r,outputs:{}};
 grids[k].outputs[r.engine]=r;
}
const trials=Object.values(grids);
const main=trials.filter(r=>r.suite==='main');
function passes(r){return engines.filter(e=>r.outputs[e].done).length}
const split=r=>passes(r)>0&&passes(r)<5;
function result(n){return n?'<b class="yes">Placed</b>':'<b class="no">Missed</b>'}
function table(titles,body){
 return '<table><thead><tr>'+titles.map(t=>'<th scope="col">'+t+'</th>').join('')+'</tr></thead><tbody>'+engines.map(e=>'<tr><th scope="row">'+names[e]+'</th>'+body(e).map(c=>'<td>'+c+'</td>').join('')+'</tr>').join('')+'</tbody></table>';
}
let visible=main,choice=0;
const inputs=['width','lower','offset','yaw','hz','mu'];
function display(){
 const subset=visible;
 el('bars').innerHTML=engines.map(e=>{
  const n=subset.filter(r=>r.outputs[e].done).length;
  return '<div class="bar"><span>'+names[e]+'</span><div class="track"><i style="width:'+100*n/subset.length+'%"></i></div><span>'+n+' / '+subset.length+'</span></div>'
 }).join('');
 const different=subset.filter(split).length;
 el('agreement').textContent='Split decisions in '+different+' of '+subset.length+' matched attempts.';
 el('heat').innerHTML=subset.map((r,j)=>{
  const n=passes(r);
  return '<button type="button" class="'+(n===5?'all':n?'some':'none')+'" title="Trial '+r.id+'" aria-label="Trial '+r.id+', '+n+' of 5 placed" data-index="'+j+'">'+n+'</button>'
 }).join('');
 el('split').disabled=!different;
 showCase(choice);
}
function showCase(index){
 choice=(index+visible.length)%visible.length;
 const r=visible[choice];
 el('case-title').textContent='Trial '+r.id+' · '+passes(r)+'/5 placed';
 el('case-label').textContent=r.width+' mm opening, '+(r.lower?'lowered':'high')+' release, '+r.offset+' mm aim offset, '+r.yaw+'° initial yaw, '+r.shift+' mm pickup shift, friction '+r.mu+', '+r.hz+' Hz.';
 el('detail').innerHTML=table(['Engine','Approach','Pre-release height','Final height','Final distance','Result'],e=>{
  const x=r.outputs[e];
  return [x.near?'Pass':'No',x.preZ.toFixed(2)+' mm',x.endZ.toFixed(2)+' mm',Math.hypot(x.endX,x.endY).toFixed(2)+' mm',result(x.done)]
 });
 Array.from(el('heat').children).forEach((b,i)=>b.setAttribute('aria-pressed',String(i===choice)));
}
el('heat').onclick=e=>{if(e.target.dataset.index!=null)showCase(+e.target.dataset.index)};
el('next').onclick=()=>showCase(choice+1);
el('prev').onclick=()=>showCase(choice-1);
el('split').onclick=()=>{for(let i=1;i<=visible.length;i++)if(split(visible[(choice+i)%visible.length])){showCase(choice+i);break}};
function filter(){
 visible=main.filter(r=>inputs.every(k=>!el(k).value||+el(k).value===r[k]));
 choice=visible.findIndex(r=>r.id===11);
 if(choice<0)choice=Math.max(0,visible.findIndex(split));
 display()
}
inputs.forEach(k=>el(k).onchange=filter);
function preset(options){inputs.forEach(k=>el(k).value=options[k]??'');filter()}
el('reset').onclick=()=>preset({});
el('tight').onclick=()=>preset({width:44,lower:1,offset:3});
el('wide').onclick=()=>preset({width:60});
function comparePairs(target,pairs,before,after){
 el(target).innerHTML=table(['Engine',before,after,'Rescues','New misses'],e=>{
  const votes=pairs.map(([a,b])=>[a.outputs[e].done,b.outputs[e].done]);
  const n=votes.length;
  return [votes.filter(v=>v[0]).length+' / '+n,votes.filter(v=>v[1]).length+' / '+n,
   '<span class="yes">'+votes.filter(v=>v[1]>v[0]).length+'</span>',
   '<span class="no">'+votes.filter(v=>v[1]<v[0]).length+'</span>']
 })
}
function fixed(){
 const c=+el('fixed').value,y=el('fixedYaw').value;
 const pairs=trials.filter(r=>r.suite==='fixed'&&r.fixed===c&&(y===''||+y===r.yaw)).map(r=>[main.find(b=>b.width===44&&b.offset===3&&b.lower&&b.yaw===r.yaw&&b.hz===r.hz&&b.mu===r.mu&&b.shift===r.shift),r]);
 comparePairs('fixedTable',pairs,'No shift','Shift '+c+' mm')
}
el('fixed').onchange=el('fixedYaw').onchange=fixed;
const notes={
 clean:'One reading at 3.90 seconds, with no added error.',
 friction35:'The nominal friction coefficient falls from 0.80 to 0.35. The physical contact models differ by engine.',
 friction15:'The nominal friction coefficient falls to 0.15. The same number does not guarantee equal grip across engines.',
 delay500:'The controller uses the reading from 3.40 s, half a second before the decision.',
 delay1000:'The reading is one second old. The arm is still carrying the cube when the controller samples it.',
 bias1:'The sensor reports the cube 1 mm to the right of its true position.',
 bias3:'The sensor reports the cube 3 mm to the right of its true position. That bias exceeds the 2 mm clearance on each side of a straight cube.',
 noise1:'One fixed Gaussian error per aim offset, with a standard deviation of 1 mm. Each engine gets the same error.',
 noise3:'The same seven draws as the 1 mm test, scaled to a standard deviation of 3 mm.',
 loss1:'The first millimeter of a corrective move does not reach the target command.',
 loss3:'Up to 3 mm of the correction disappears. The command can move at most 1 mm after this loss.',
 mixed:'Friction 0.35, a 500 ms delay, +1 mm bias, 1 mm noise standard deviation and 1 mm of lost corrective travel.',
 yaw0:'Start with a straight cube. The target is 3 mm off center. We vary the physics rate, friction and pickup shift.',
 yaw15:'Rotate the cube 15° before pickup. The controller can correct its sideways position but cannot command a twist.',
 play0:'Control for the shoulder experiment. The shoulder follows the requested setpoint with no extra play.',
 play25:'The commanded shoulder angle can move within a ±0.25° band before the transmitted setpoint changes. Direction history matters.',
 play50:'The band widens to ±0.50°. This model approximates mechanical play throughout the full movement.'
};
let current=[];
function pair(){
 const [a,b]=current[+el('pair').value];
 el('pairs').innerHTML=table(['Engine','Reading','Correction','Without','With feedback'],e=>{const r=b.outputs[e];return [r.sensed.toFixed(2)+' mm',r.applied.toFixed(2)+' mm',result(a.outputs[e].done),result(r.done)]});
}
function feedback(){
 const sel=el('condition'),key=sel.value,isYaw=key.startsWith('yaw');
 const entries=trials.filter(r=>isYaw?r.suite==='angle'&&r.yaw===+key.slice(3):r.scenario===key);
 current=entries.filter(r=>!r.feedback).map(a=>[a,grids[a.grid+(a.id+1)]]);
 el('condition-title').textContent=sel.selectedOptions[0].textContent;
 el('explain').textContent=notes[key];
 el('condition-note').textContent=isYaw?'Exploratory comparison of eight starting conditions, each with and without feedback.':'Seven offsets from −4 mm to +4 mm, each with and without feedback. The cube starts straight at 240 Hz.'+(key.startsWith('play')?' Exploratory shoulder test.':'');
 el('pair').innerHTML=current.map(([a],i)=>'<option value="'+i+'">'+(isYaw?a.hz+' Hz, friction '+a.mu+', '+a.shift+' mm pickup shift':a.offset+' mm aim offset')+'</option>').join('');
 document.querySelectorAll('[data-key]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.key===key)));
 comparePairs('stressTable',current,'No feedback','Feedback');
 pair();
}
document.querySelectorAll('[data-key]').forEach(b=>b.onclick=()=>{el('condition').value=b.dataset.key;feedback()});
el('condition').onchange=feedback;el('pair').onchange=pair;
function save(data,name){
 const file=new Blob([data.map(r=>r.join(',')).join('\n')+'\n'],{type:'text/csv'});
 const a=document.createElement('a');a.href=URL.createObjectURL(file);a.download=name+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1500)
}
el('save').onclick=()=>{const ids=new Set(visible.map(r=>r.id));save([headers,...raw.slice(1).filter(r=>r[1]==='plan'&&ids.has(+r[2]))],'rumi-selected-trials')};
el('download').onclick=()=>save(raw,'rumi-matched-grids');
filter();fixed();feedback();

document.querySelectorAll('.matrix a[href="#feedback"]').forEach((a,i)=>{
 a.addEventListener('click',()=>{el('condition').value=['clean','yaw15','play50'][i];feedback()})
});
