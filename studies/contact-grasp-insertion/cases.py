import json,itertools,pathlib
p=pathlib.Path(__file__).parent
cases=[dict(id=i,width=w,yaw=a,start=o,mu=f,target=t,mode=m,open=False) for i,(w,a,o,f,t,m) in enumerate(itertools.product([.044,.060],[0,15],[0,.004],[.35,.8],[0,.003],['high','lower']))]
dev=[dict(id=i,width=w,yaw=0,start=0,mu=f,target=0,mode='lower',open=op,name=name) for i,(w,f,op,name) in enumerate([(.060,.8,False,'wide_grip'),(.060,.8,True,'open_jaws'),(.038,.8,False,'blocked'),(.060,0,False,'frictionless')])]
(p/'cases.json').write_text(json.dumps(cases,indent=2)+'\n')
(p/'dev_cases.json').write_text(json.dumps(dev,indent=2)+'\n')
