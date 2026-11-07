from pathlib import Path
from PIL import Image,ImageDraw
out=Path('outputs/focused_reachability_review_2026-10-19');dest=Path('work/focused_contact');dest.mkdir(exist_ok=True)
for group in ['unreachable_tracts','property_validation']:
 files=sorted((out/'maps'/group).glob('*.png'))
 for start in range(0,len(files),4):
  canvas=Image.new('RGB',(1800,1350),'white')
  for i,p in enumerate(files[start:start+4]):
   im=Image.open(p).convert('RGB');im.thumbnail((890,640));x=(i%2)*900;y=(i//2)*675;canvas.paste(im,(x,y+20));ImageDraw.Draw(canvas).text((x+5,y+3),p.stem,fill='black')
  canvas.save(dest/f'{group}_{start//4+1:02}.png')
