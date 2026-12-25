"""Create masked front-lamp contact sheets at preselected sample times for visual review."""
import argparse,json,pathlib
from PIL import Image,ImageDraw
def main():
 a=argparse.ArgumentParser();a.add_argument('--root',default='coffee-vision');args=a.parse_args();root=pathlib.Path(args.root)
 rows=json.loads((root/'input/front-decoded.json').read_text())
 held=sorted([r for r in rows if int(r['run'][-2:])>3],key=lambda r:r['clip'])
 # First 4 s at 0.5s cadence plus 59th frame. Include a separate later screen, 4.5s onward, with last frame.
 for kind in ['early','later']:
  for group in range(0,len(held),7):
   batch=held[group:group+7]; samples=[[s for s in r['samples'] if ((s['relative_s']<=4.0001) if kind=='early' else (s['relative_s']>4.0001))] for r in batch]
   # later grid may contain >20 frames; split each row into two if needed.
   cols=12; cellw=112;cellh=88; labelw=55
   linecounts=[max(1,(len(s)+cols-1)//cols) for s in samples]
   im=Image.new('RGB',(labelw+cols*cellw, sum(linecounts)*cellh+35),'white');d=ImageDraw.Draw(im)
   d.text((6,5),f'{kind.upper()} – masked held clips; right machine indicator patch; seconds relative to clip start',fill='black')
   y=30
   for r,ss,lines in zip(batch,samples,linecounts):
    d.text((5,y+5),r['clip'],fill='black')
    for j,s in enumerate(ss):
     x=labelw+(j%cols)*cellw; yy=y+(j//cols)*cellh
     f=Image.open(s['file']).crop((345,22,486,119)).resize((108,70))
     im.paste(f,(x,yy));d.text((x+1,yy+71),f"{s['relative_s']:.3f}",fill='black')
    y+=lines*cellh
   (root/'sheets'/'blind').mkdir(exist_ok=True)
   im.save(root/'sheets'/'blind'/f'{kind}-{group//7+1}.jpg',quality=94)
if __name__=='__main__':main()
