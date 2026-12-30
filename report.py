from PIL import Image,ImageDraw,ImageFont
import numpy as np,soundfile as sf,json,subprocess as sp
from pathlib import Path
def canvas(h):
 global im,d
 im=Image.new('RGB',(1280,h),'#11172b');d=ImageDraw.Draw(im)
def title(x,y,txt,size=22,c='#fff4db'):
 d.text((x,y),txt,font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf',size),fill=c)
def save(name):im.save('artifacts/'+name+'.png')
canvas(385)
for i,line in enumerate(Path('artifacts/environment.txt').read_text().splitlines()):title(42,24+i*32,line,21,'#8de7cd' if 'READY' in line else '#eee8e0')
save('ready')
wave,s=sf.read('song.mp3');wave=wave.mean(axis=1)
for k in ('beats','timeline'):
 canvas(320);title(40,25,'OD REGA    /    '+('WAVEFORM     +     120 BPM' if k=='beats' else 'PICTURE EDIT     /     18 SHOTS'),29)
 for j,b in enumerate(json.load(open('beats.json'))['beats']):
  x=40+20*b;d.line((x,90,x,251),'#765453' if j%4==0 else '#273750',2 if j%4==0 else 1)
  if j%8==0:title(x-4,265,f'{b:.2f}s',16)
 if k=='beats':
  for j,chunk in enumerate(np.array_split(wave,round(len(wave)*20/s))):
   d.line((40+j,170-87*float(chunk.max()),40+j,170-87*float(chunk.min())),'#88dbc9')
 else:
  for j,r in enumerate(json.load(open('timeline.json'))['slots']):
   x=40+20*r['start'];y=40+20*r['end'];d.rounded_rectangle((x,126,y-3,215),5,['#416794','#9e6156','#3d7f81'][j%3]);title(x+5,157,r['clip'][6:8],17)
   if r['transition']!='cut':title(x-4,88,'D',18,'#ffca82')
 save(k)
for t,name in [(0,'start'),(.25,'enter'),(1.25,'hold'),(13.5,'layers')]:
 sp.run(['ffmpeg','-loglevel','error','-y','-ss',str(t),'-i','final.mp4','-frames:v','1','artifacts/'+name+'.png'],check=True)
canvas(240)
for j,n in enumerate(('start','enter','hold')):im.paste(Image.open('artifacts/'+n+'.png').resize((426,240)),(426*j,0))
save('title')
