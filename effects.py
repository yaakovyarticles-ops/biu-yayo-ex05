"""Timed typography, steam, clock, and a cursor-to-candle transition for Od Rega."""
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageChops
from bidi.algorithm import get_display
from functools import lru_cache
from pathlib import Path
import numpy as np, json,os,math
from math import sin,cos,pi
W,H=1280,720
ivory=(255,249,235);gold=(255,202,126);black=(4,11,21)
subs={};ends={}
for item in Path('lyrics.srt').read_text().strip().split('\n\n'):
 i,span,txt=item.splitlines()
 subs[int(span[6:8])]=txt
 ends[int(span[6:8])]=float(span.split(' --> ')[1].split(':')[-1].replace(',','.'))
timing={int(t):z for t,z in json.load(open('src/words.json')).items()}
def sat(r):return max(0,min(1,r))
def ease(x):x=sat(x);return x*x*(3-2*x)
def alpha(c,a):return (*c,round(255*sat(a)))
def lerp(a,b,t):return tuple(round(x*(1-t)+y*t) for x,y in zip(a,b))
@lru_cache(None)
def font(n,weight=600,display=False):
 prefix='/System/Library/Fonts/'
 path=prefix+('Supplemental/Raanana.ttc' if display else 'SFHebrew.ttf')
 if not Path(path).exists():path=os.getenv('FONT','DejaVuSans-Bold.ttf')
 f=ImageFont.truetype(path,n,index=int(display and path.endswith('ttc')),layout_engine=ImageFont.Layout.BASIC)
 if path.endswith('SFHebrew.ttf'):f.set_variation_by_axes([weight,26])
 return f
def overlay(im,xy,txt,f,col,a,anchor='la',stroke=2):
 if a<=.002:return
 l,t,r,b=f.getbbox(txt,anchor=anchor)
 x0=round(xy[0])+l-7; y0=round(xy[1])+t-7
 # The alpha of an RGB draw context is not respected for glyph masks by all Pillow versions.
 box=Image.new("RGBA",(r-l+16,b-t+19));ink=ImageDraw.Draw(box)
 ink.text((8-l,10-t),txt,anchor=anchor,font=f,fill=alpha((0,0,0),.66*a),stroke_width=stroke)
 box=box.filter(ImageFilter.GaussianBlur(2.4))
 lum=Image.new("RGBA",box.size)
 ImageDraw.Draw(lum).text((7-l,7-t),txt,anchor=anchor,font=f,fill=alpha(col,a))
 box.alpha_composite(lum)
 im.paste(box,(x0,y0),box)
@lru_cache(None)
def punct(size):
 path='/System/Library/Fonts/Supplemental/Arial Bold.ttf'
 return ImageFont.truetype(path if Path(path).exists() else os.getenv('FONT','DejaVuSans-Bold.ttf'),size,layout_engine=ImageFont.Layout.BASIC)
def label(im,x,y,text,size,a=1,col=ivory,weight=600,head=False):
 f=punct(size) if '?' in text else font(size,weight,head)
 s=get_display(text)
 l,b,r,k=f.getbbox(s)
 xy=(round(x-(r+l)/2),round(y-(k+b)/2))
 overlay(im,xy,s,f,col,a)
@lru_cache(1)
def gradient():
 y=np.linspace(0,1,255)
 return Image.fromarray(np.uint8((.78*(y*y*(3-2*y)))[:,None]*255)).resize((1280,255))
def lyrics(im,t,st):
 u=t-st; a=min(1,(u+.07)/.16,(ends[st]-t)/.16)
 # Vertical shading avoids opaque caption boxes on the shots.
 im.paste((3,8,17),(0,465,W,H),gradient().point(lambda v:round(v*sat(a))))
 d=ImageDraw.Draw(im,'RGBA');f=font(51,640)
 words=subs[st].split();w=[f.getlength(get_display(word.strip(',')))+(13 if ',' in word else 0) for word in words]
 assert len(w)==len(timing[st])
 gap=14; pos=640+(sum(w)+(len(words)-1)*gap)/2
 for i,(word,length) in enumerate(zip(words,w)):
  on=timing[st][i];off=timing[st][i+1] if i+1<len(w) else ends[st]-st
  active=ease((u-on+.09)/.14)*ease((off-u+.05)/.14)
  x=round(pos-length/2)
  # Common baseline for vowels, punctuation and ascenders.
  s=get_display(word.strip(','));xy=(x+(7 if ',' in word else 0),654+round(6*(1-a)))
  col=lerp(ivory,gold,active)
  overlay(im,xy,s,f,col,a,'ms',3)
  if ',' in word:
   overlay(im,(round(pos-length)+5,xy[1]),',',punct(50),col,a,'ms')
  pos-=length+gap
def titles(im,t):
 last=t>=52.25; u=t-52.25 if last else t; length=1375/24-52.25 if last else 2.25
 d=ImageDraw.Draw(im,'RGBA')
 d.rectangle((0,0,W,H),alpha((4,9,18),.54*ease(u/.5) if last else .42*ease((length-u)/.5)))
 a=ease(u/.5)*ease((length-u)/.5)
 b=ease((u-.15)/.35)*ease((length-u)/.48)
 y=(327 if last else 312)+round(34*(1-a))
 title=subs[52] if last else 'עוד רגע'
 label(im,640,y,title,92 if last else 161,a,ivory,700,True)
 dist=int(157*ease((u-.08)/.42))
 for side in (-1,1):
  d.line((640+side*16,412,640+side*(16+dist),412),alpha(gold,a*.88),2)
 d.polygon([(640,405),(646,412),(640,419),(634,412)],fill=alpha(gold,a))
 ty=465+round(13*(1-b))
 if last:
  label(im,754,ty,'יעקב גפרט',36,b,gold,480)
  label(im,526,ty,'יואב הרמתי',36,b,gold,480)
  d.ellipse((637,ty-3,643,ty+3),fill=alpha(gold,b))
 else:label(im,640,ty,'בין שישי לשבת',40,b,gold,480)
 if last and u>length-.75:d.rectangle((0,0,W,H),alpha((0,0,0),ease((u-length+.75)/.70)))
def notification(im,t):
 u=t-4.25
 a=ease((u-.40)/.42)*ease((3.65-u)/.32)
 if a<=0:return
 d=ImageDraw.Draw(im,'RGBA')
 x,y=772+round(75*(1-a)),179
 d.rounded_rectangle((x,y,x+414,y+129),21,alpha((13,22,36),a*.88),outline=alpha((194,204,227),a*.35),width=2)
 d.rounded_rectangle((x+339,y+39,x+389,y+77),7,outline=alpha(gold,a),width=3)
 d.line((x+342,y+43,x+364,y+60,x+386,y+43),alpha(gold,a),3)
 label(im,x+249,y+37,'הודעה חדשה',24,a,gold,490)
 label(im,x+174,y+86,'אפשר הצעת מחיר?',34,a,ivory,620)
def clock(im,t):
 u=t-12.25;a=ease(u/.42)*ease((12-u)/.48)
 d=ImageDraw.Draw(im,'RGBA')
 x,y=102,102
 d.ellipse((x-54,y-54,x+54,y+54),fill=alpha(black,.72*a))
 d.ellipse((x-43,y-43,x+43,y+43),outline=alpha(ivory,.4*a),width=2)
 if u>.01:d.arc((x-44,y-44,x+44,y+44),-90,-90+30*u,fill=alpha(gold,a),width=4)
 for j in range(12):
  angle=j*pi/6
  d.line((x+33*sin(angle),y-33*cos(angle),x+37*sin(angle),y-37*cos(angle)),alpha(ivory,a*.75),2)
 angle=pi*u/6
 d.line((x-11,y-15,x,y,x+28*sin(angle),y-28*cos(angle)),alpha(ivory,a),3)
 d.ellipse((x-3,y-3,x+3,y+3),fill=alpha(gold,a))
# Advection of vapor over the second cup. The wisps expand and lose density with height.
def steam(im,t):
 u=t-44.25;fade=ease(u/.46)*ease((4-u)/.6)
 screen=Image.new('L',(360,175));d=ImageDraw.Draw(screen)
 for i in range(16):
  phase=i*1.58;lo=80+i*12
  for h in range(0,168,2):
   age=h/160; drift=u*1.95-h*.039
   x=lo+age*(25*sin(phase+drift)+15*sin(1.9*drift+phase*.26)+18)+sin(phase+drift)*4
   y=166-h+5*sin(phase+age*1.6)
   radius=3+age*9+1.8*sin(phase+age*7)
   opacity=fade*max(0,1-age)**1.35*min(1,age*15)*(.72+.28*sin(phase+drift*3))
   d.ellipse((x-radius,y-radius,x+radius,y+radius),fill=round(152*opacity))
 mist=screen.filter(ImageFilter.GaussianBlur(6)).resize((720,350),Image.Resampling.BICUBIC)
 im.paste((255,243,219),(236,0,956,350),mist)
@lru_cache(1)
def bloom():
 y,x=np.mgrid[-120:121,-120:121];r=np.sqrt((y*.86)**2+x**2)
 return Image.fromarray(np.uint8(255*np.clip(.52*np.exp(-r/33)+.3*np.exp(-r/9),0,1)))
def spark(im,x,y,a,k,t):
 x,y=round(x),round(y)
 b=bloom().point(lambda p:int(p*a))
 im.paste((255,138,23),(x-120,y-120,x+121,y+121),b)
 d=ImageDraw.Draw(im,'RGBA')
 # Layered hot core with a moving tip. Shapes narrow as the fuel rises.
 r=15*k;h=(50+3.3*sin(14*t)+2.8*cos(19*t))*k
 for m,color in [(1.07,(255,143,35)),(.88,(255,215,92)),(.70,(255,253,218))]:
  left=[];right=[]
  for j in range(27):
   v=j/26
   w=r*m*(sin(pi*v)**.64)*(1.35-v)
   cx=x+v**1.7*(9*sin(t*6.4+v*3.1)+4*sin(t*13+v))*k
   cy=y+.5*h-h*v*m
   left.append((cx-w,cy));right.append((cx+w,cy))
  d.polygon(left+right[::-1],fill=alpha(color,a))
@lru_cache(1)
def mono():
 path='/System/Library/Fonts/Menlo.ttc'
 return ImageFont.truetype(path if Path(path).exists() else os.getenv('FONT_MONO','DejaVuSansMono.ttf'),54)
def split(im,t):
 u=t-23.25;d=ImageDraw.Draw(im,'RGBA')
 disappear=ease((5.5-u)/.43)
 d.rectangle((0,0,W,H),alpha(black,.40*ease(u/.5)*disappear))
 f=mono();typed='window.open()'[:int(max(0,(u-.40)*8.65))]
 a=ease((u-.17)/.28)*ease((2.95-u)/.57)
 x=324; y=328
 if typed:overlay(im,(x,y),typed,f,(245,228,195),a,'ls')
 x+=round(f.getlength(typed))+10
 focus=ease((u-2.11)/.52)
 if u<2.80:
  opacity=ease(u/.18)*ease((2.8-u)/.33)*(.77+.23*cos(4*pi*u))
  d.rounded_rectangle((x-3-5*focus,y-47+16*focus,x+3+5*focus,y+3-15*focus),4,fill=alpha(gold,opacity))
 if u<2.13:return
 s=ease((u-2.42)/2.17)
 for side in (1,-1):
  def pos(q):
   tx,ty=(756,243) if side==1 else (592,358)
   bow=sin(q*pi); z=sin(2*pi*q)
   return (x+(tx-x)*q+side*bow*168+z*20,306+(ty-306)*q+side*bow*98-64*z)
  X,Y=pos(s)
  for j in range(1,40):
   q=max(0,s-j*.004);tx,ty=pos(q)
   r=2.6*(1-j/40)
   d.ellipse((tx-r,ty-r,tx+r,ty+r),fill=alpha(gold,(1-j/40)*.42*sin(s*pi)))
  # Drifting sparks fade as the flames settle into the real footage.
  for j in range(22):
   birth=j*.038
   age=s-birth
   if 0<age<.29:
    tx,ty=pos(birth);tx+=sin(j*23)*age*111;ty-=age*(110+j*4)
    r=1.9*(1-age/.32)
    d.ellipse((tx-r,ty-r,tx+r,ty+r),fill=alpha(gold,sin(age/.29*pi)*.78))
  spark(im,X,Y,ease((u-2.13)/.42)*disappear,.26+.74*ease((s-.24)/.65),t+side*.74)
def finish(im,t):
 st=int(t//4)*4
 if t<2.25 or t>=52.25:titles(im,t)
 if 4.25<t<8.25:notification(im,t)
 if 12.25<=t<24.25:clock(im,t)
 if 23.25<=t<28.75:split(im,t)
 if 44.25<=t<48.25:steam(im,t)
 if st in timing and t<ends[st]:lyrics(im,t,st)
 return im
