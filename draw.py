import json, math, random, subprocess, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from math import sin,cos,pi
W,H=960,540
fps=24
def sky(a,b):
 im=Image.new('RGB',(1,H))
 for y in range(H):im.putpixel((0,y),tuple(int(u+(v-u)*y/H) for u,v in zip(a,b)))
 return im.resize((W,H))
def base(k):
 im=sky(*([((14,27,54),(73,97,130)),((44,41,78),(255,135,88)),((18,31,66),(248,154,117)),((11,23,51),(105,62,88))][k]))
 d=ImageDraw.Draw(im);rng=random.Random(7)
 for i in range(95):
  x,y=rng.randrange(W),rng.randrange(250);d.ellipse((x,y,x+2,y+2),'#edd9bd')
 d.ellipse((590,100+k*32,717,227+k*32),'#ffdb9a')
 for j,c in enumerate(['#645070','#423856','#24233e']):
  d.polygon([(x,244+j*43+30*sin(x/130+j*3)+12*sin(x/57+j)) for x in range(0,970,5)]+[(960,540),(0,540)],c)
 for i in range(40):
  x=rng.randrange(W);y=rng.randrange(280,380)
  d.rectangle((x,y,x+54,410),'#191c35')
  for a in range(3):
   for b in range(3):
    if rng.random()<.43:d.rectangle((x+5+a*15,y+6+b*17,x+12+a*15,y+14+b*17),'#ffc380')
 for x in (0,221,748,940):d.rectangle((x,0,x+20,410),'#121628')
 d.rectangle((0,383,960,540),'#211827' if k>1 else '#111629')
 for y in range(390,540,7):d.line((0,y,960,y),fill='#302334' if k>1 else '#191c30')
 return im
bg=[base(k) for k in range(4)]
def cup(d,x,y,s):
 d.ellipse((x+26,y-17,x+61,y+19),outline='#e4aa79',width=8)
 d.rounded_rectangle((x-40,y-20,x+40,y+31),15,'#d88c60')
 d.ellipse((x-40,y-30,x+40,y-8),'#ffe3b4');d.ellipse((x-34,y-25,x+34,y-10),'#683936')
 for j in (-1,1):
  for i in range(int(s*60)):
   xx=x+j*10+6*sin(i*.105+t*3+j);d.point((xx,y-32-i),'#ffe3c9')
def scene(k,t):
 im=bg[k].copy();d=ImageDraw.Draw(im)
 if k<2:
  d.rounded_rectangle((180,60,686,374),18,'#101424',outline='#817e99',width=3)
  d.rectangle((196,78,670,355),'#162642')
  for i in range(3):d.ellipse((210+i*15,87,218+i*15,95),['#fb846e','#f3cd84','#71d2bd'][i])
  for i in range(10):
   x=220+20*(i%3);y=120+19*i
   for j in range(3):
    w=26+(i*19+j*41)%76
    d.rounded_rectangle((x,y,x+w,y+6),3,['#649cc3','#e79887','#78cec7'][(i+j)%3]);x+=w+12
  d.polygon([(180,374),(686,374),(740,408),(126,408)],'#9692a7')
  d.rectangle((126,408,740,415),'#4d4b65')
  if k==1:cup(d,799,385,max(0,min(1,(32-t)/11)))
 else:
  for x in (414,546):
   d.ellipse((x-37,386,x+37,400),'#b67345')
   d.rectangle((x-6,306,x+6,392),'#d9a064')
   d.rectangle((x-16,219,x+16,324),'#ffe7b3')
   d.ellipse((x-23,313,x+23,332),'#e8ac66')
  if k==3:
   for x in (280,680):
    d.ellipse((x-110,389,x+110,422),'#b18a80');d.ellipse((x-92,393,x+92,416),'#f1dfc9')
    cup(d,x,370,1)
 return im
def overlay(im,t):
 d=ImageDraw.Draw(im,'RGBA')
 if t<35:
  if t%1<.65:d.rectangle((220,316,224,339),'#b6fcee')
  for j in range(6):
   y=int(380-(t*44+64*j)%460);x=715+j%2*28
   d.rounded_rectangle((x,y,x+142,y+35),9,(48,61,94,185))
   d.ellipse((x+10,y+11,x+22,y+23),'#fc866f')
   d.line((x+35,y+17,x+120,y+17),'#afbed7',3)
 elif t<40:
  p=(t-35)/5
  for j in (-1,1):
   x=222+(258+j*66)*p;y=328-132*p-80*sin(pi*p)
   d.rounded_rectangle((x-3,y-12,x+3,y+12),3,'#ffcf77')
 else:
  for x in (414,546):
   for r in range(90,4,-6):d.ellipse((x-r,197-r,x+r,197+r),(255,153,55,10))
   a=6*sin(5*t+x)+2*sin(11*t)
   d.polygon([(x-10,201),(x+a,164+a),(x+10,201)],'#ffae42')
   d.ellipse((x-10,190,x+10,217),'#ffbb46');d.ellipse((x-5,195,x+5,215),'#fffad5')
def clamp(x):return min(1,max(0,x))
def generate():
 global t
 for r in json.load(open('shotlist.json')):
  if os.path.exists(r['clip']):continue
  proc=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r','24','-i','-','-preset','veryfast','-crf','15','-pix_fmt','yuv420p',r['clip']],stdin=subprocess.PIPE)
  for n in range(24*r['duration']):
   a=r['time']+n/24
   t=a if a<12 else a+8 if a<44 else a+12
   k=r['scene'];im=scene(k,t)
   overlay(im,t)
   z=r['zoom']*(1+.055*n/(24*r['duration']))
   if 27<=a<32:z=1
   x,y=r['center'];w,h=W/z,H/z
   l=max(0,min(W-w,x-w/2));u=max(0,min(H-h,y-h/2))
   im=im.resize((1280,720),Image.Resampling.BICUBIC,box=(l,u,min(W,l+w),min(H,u+h)))
   proc.stdin.write(im.tobytes())
  proc.stdin.close();assert proc.wait()==0
if __name__=='__main__':generate()
