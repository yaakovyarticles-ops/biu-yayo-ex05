import subprocess as sp,json,os,sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from bidi.algorithm import get_display
from functools import lru_cache
os.chdir(Path(__file__).parent)
if '--edit' not in sys.argv:
 for script in ('music.py','draw.py'):sp.run([sys.executable,script],check=True)
plan=json.load(open('timeline.json'))
fps=plan['fps']
size=(1280,720)
subs={}
for item in Path('lyrics.srt').read_text().strip().split('\n\n'):
 i,span,txt=item.splitlines()
 subs[int(span[6:8])]=txt
@lru_cache(None)
def font(n):
 return ImageFont.truetype(os.getenv('FONT','/System/Library/Fonts/Supplemental/Arial Bold.ttf'),n,layout_engine=ImageFont.Layout.BASIC)
def label(d,x,y,text,n,alpha=1,color=(255,244,213)):
 d.text((x,y),get_display(text),anchor='mm',font=font(n),fill=(*color,round(255*alpha)))
def writer(filename):
 return sp.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r',str(fps),'-i','-','-i',plan['song'],'-c:a','aac','-b:a','192k','-ar','44100','-c:v','libx264','-preset','veryfast','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',filename],stdin=sp.PIPE)
rough=writer('rough.mp4');out=writer('final.mp4')
for slot in plan['slots']:
 reader=sp.Popen(['ffmpeg','-loglevel','error','-ss',str(slot['clip_in']),'-i',slot['clip'],'-f','rawvideo','-pix_fmt','rgb24','-'],stdout=sp.PIPE)
 for j in range(round((slot['end']-slot['start'])*fps)):
  raw=reader.stdout.read(1280*720*3)
  rough.stdin.write(raw)
  im=Image.frombytes('RGB',size,raw)
  t=slot['start']+j/fps
  if slot['transition']=='dissolve' and j<12:im=Image.blend(prev,im,(j+1)/12)
  if j==round((slot['end']-slot['start'])*fps)-1:prev=im.copy()
  d=ImageDraw.Draw(im,'RGBA')
  u=t%4;alpha=min(1,u*8,(4-u)*8)
  if t<4 or t>=56:
   a=min(1,2*u,2*(4-u))
   d.rectangle((0,0,1280,720),(8,11,30,int(185*a)))
   label(d,640,323+round(48*(1-a)**2),'עוד רגע' if t<4 else subs[56],104 if t<4 else 70,a)
   label(d,640,421,'בין שישי לשבת' if t<4 else 'יעקב גפרט  |  יואב הרמתי',35,a,(250,184,123))
  elif int(t//4)*4 in subs:
   line=subs[int(t//4)*4];w=int(font(46).getlength(get_display(line))/2)+36
   d.rounded_rectangle((640-w,590,640+w,676),22,(9,13,29,int(216*alpha)))
   label(d,640,631,line,46,alpha)
  if 16<=t<28:
   a=min(1,(t-16)*2,(28-t)*2)
   d.rounded_rectangle((54,50,306,120),18,(9,17,34,int(230*a)))
   label(d,195,83,'עוד דקה',30,a)
   d.ellipse((78,69,106,97),outline=(249,185,115,int(255*a)),width=2)
   d.arc((73,64,111,102),-90,-90+360*(t-16)/12,fill=(255,184,113,int(255*a)),width=4)
  out.stdin.write(im.tobytes())
 assert reader.wait()==0
for p in (rough,out):p.stdin.close();assert p.wait()==0
