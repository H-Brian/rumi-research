"""Select 12 independently sourced VR videos and prepare blinded raster contact sheets."""
import random,pathlib,urllib.request,json,concurrent.futures,subprocess,io,csv,hashlib
from PIL import Image,ImageDraw
ROOT=pathlib.Path(__file__).parent
OUT=ROOT/'external_review';OUT.mkdir(exist_ok=True)
BASE='https://huggingface.co/datasets/ExylosAi/pick_and_place_sample/resolve/c28315b295edc0cc2a61bf1b39b72eed4a88a849/'
a=json.loads((ROOT/'exylos/annotations.json').read_text())['episodes']
r=random.Random(20261225);chosen=[]
for reason in ['none','slip_drop','operator_abort']:
 chosen+=r.sample([i for i in a if i['failure_reason']==reason],4)
r.shuffle(chosen)
mapping=[dict(blind=f'B{i+1:02}',id=x['episode_id'],duration=x['duration_sec'],label=x['success'],reason=x['failure_reason']) for i,x in enumerate(chosen)]
# Key not consulted until the independent visual read is recorded.
(OUT/'key.json').write_text(json.dumps(mapping,indent=2))
def proc(item):
 name=item['blind']; duration=item['duration']; frames=[]
 for cam in ['front','top']:
  uri=f'videos/chunk-000/observation.images.{cam}_cam/{item["id"]}.mp4'
  p=OUT/f'{name}_{cam}.mp4'
  if not p.exists():p.write_bytes(urllib.request.urlopen(BASE+uri,timeout=45).read())
  # use video duration rather than labels for sample positions
  t=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',str(p)]))
  times=[.10*t,.45*t,.70*t,max(0,t-1.5),max(0,t-.2)]
  for sec in times:
   b=subprocess.check_output(['ffmpeg','-v','error','-ss',str(sec),'-i',str(p),'-frames:v','1','-vf','scale=320:-1','-f','image2pipe','-vcodec','png','-threads','1','pipe:1'])
   im=Image.open(io.BytesIO(b)).convert('RGB');frames.append((cam,sec,im))
 sheet=Image.new('RGB',(1600,525),'white');dr=ImageDraw.Draw(sheet);dr.text((5,3),name+' • sampled video frames only',fill='black')
 for i,(cam,sec,im) in enumerate(frames):
  x=(i%5)*320;y=22+(i//5)*251
  sheet.paste(im,(x,y));dr.text((x+4,y+im.height),f'{cam} {sec:.1f}s',fill='black')
 sheet.save(OUT/f'{name}.jpg',quality=89)
 return name
with concurrent.futures.ThreadPoolExecutor(4) as pool:
 for name in pool.map(proc,mapping):print(name,'contact sheet ready',flush=True)
