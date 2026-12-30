import ctypes as c,espeakng_loader as e,numpy as np,parselmouth as pm
from parselmouth.praat import call
lib=c.CDLL(e.get_library_path())
sr=lib.espeak_Initialize(2,0,e.get_data_path().encode(),0)
assert lib.espeak_SetVoiceByName(b'tr')==0
lib.espeak_SetParameter(1,148,0)
buf=[]
@c.CFUNCTYPE(c.c_int,c.POINTER(c.c_short),c.c_int,c.c_void_p)
def cb(p,n,ev):
 if n:buf.append(np.ctypeslib.as_array(p,shape=(n,)).copy())
 return 0
lib.espeak_SetSynthCallback(cb)
def speak(s):
 buf.clear()
 w=("[['"+s+"]] ").encode()
 lib.espeak_Synth(w,len(w)+1,0,1,0,257,None,None)
 x=np.concatenate(buf)/32768.
 idx=np.where(abs(x)>.002)[0]
 return x[max(0,idx[0]-200):idx[-1]+201]
def note(s,m,d):
 a=pm.Sound(speak(s),sr)
 f=440*2**((m-69)/12)
 obj=call(a,'To Manipulation',.008,72,400)
 pt=call(obj,'Extract pitch tier')
 call(pt,'Remove points between',0,a.duration)
 for t in np.linspace(0,a.duration,22):
  v=t*d/a.duration
  call(pt,'Add point',t,f*(1-.047*np.exp(-v/.035)+.009*np.sin(33*v)*min(1,v*4)))
 call([pt,obj],'Replace pitch tier')
 dt=call(obj,'Extract duration tier')
 call(dt,'Add point',a.duration/2,d/a.duration)
 call([dt,obj],'Replace duration tier')
 y=call(obj,'Get resynthesis (overlap-add)').values[0]
 y=y[:int(sr*d)].copy()
 y[:110]*=np.linspace(0,1,110);y[-240:]*=np.linspace(1,0,240)
 return y/(np.mean(y*y)**.5+.003)
import soundfile as sf
from scipy.signal import butter,sosfilt
score="""jom Si Si ha or al ha kir
od la ko ax me va keS me xir
Sel od ti kun Sel od Su ra
Sel ko te ret Se za za ti pa
at ma ni xa mu li kos te
a ni o mer lax od da ka
ve ad Se a ni me rim et ha roS
kvar en a dim me al ha kos
kol ha Sa vu a ba ni ti xa lo not
ve Sa xax ti le ha bit be e xad
kol ha Sa vu a sa far ti kni sot
ve at xi kit Se a vo
al ha Sul xan Ste le ha vot
Ste tsa la xot kro vot kro vot
at So e let ex a var ha jom
ve jeS li zman lax Sov pit om
kol ha Sa vu a ba ni ti xa lo not
ax Sav ro im mi kan ra xok
at mo ze get li od kos
ha pa am hi xa ma""".splitlines()
mel=['33565321','223543212','11355321','223243212','33566553','32435321','1123435323','22343222','55688765653','3456554322','5568876565','4323433','11355321','22344322','335655432','11234322','55688765653','34565322','3213532','323211']
scale=[0,48,50,52,53,55,57,59,60]
chords={'C':[36,48,52,55,60,64],'G':[31,47,50,55,59,62],'F':[29,45,48,53,57,60],'A':[33,45,48,52,57,60],'D':[38,50,53,57,60,65]}
prog='CG AC GG AF DG AC FG FA GG CF FG CA GC AF DG AC FG CF FG AG FC'.split()
voice=np.zeros(sr*84);music=np.zeros_like(voice)
def put(dst,start,x):
 i=int(sr*start);n=min(len(x),len(dst)-i);dst[i:i+n]+=x[:n]
for j,(line,notes) in enumerate(zip(score,mel),1):
 syl=line.split();assert len(syl)==len(notes),(j,line)
 lengths={6:[2,3,2,2,2,4],7:[2,2,2,2,1,2,4],8:[2,1,2,1,2,2,1,4],9:[2,1,1,2,1,2,2,1,3],10:[1,1,2,1,1,2,1,2,1,3],11:[2,1,1,1,1,1,2,1,1,1,3]}[len(syl)]
 t=j*4+.06
 for s,p,b in zip(syl,notes,lengths):
  put(voice,t,note(s,scale[int(p)]+2,b*.25-.012))
  t+=b*.25
def pluck(m,d,soft=False):
 x=np.arange(int(sr*d))/sr;ph=x*2*np.pi*440*2**((m+2-69)/12)
 env=(1-np.exp(-x*95))*np.exp(-x*(1.1 if soft else 2.6))*np.minimum(1,(d-x)*6)
 return env*sum(v*np.sin(ph*k*(1+.00009*k*k))*np.exp(-x*.55*k) for k,v in enumerate([0,1,.43,.24,.09,.04],0))
for j,pair in enumerate(prog):
 for h,key in enumerate(pair):
  ch=chords[key];t=j*4+h*2
  put(music,t,.113*pluck(ch[0],2.55,True))
  for k,b in enumerate([1,3,2,4,3,5,2,3]):
   if j>=19 and k>3:break
   put(music,t+k*.25,(.062 if k%2==0 else .036)*pluck(ch[b],1.5))
  if j in [0,9,10,11,12,17,18,20]:
   for k in [2,3,4]:
    put(music,t,.029*pluck(ch[k]+12,2.7,True))
  if 4<j<19:
   x=np.arange(int(.32*sr))/sr
   put(music,t,.092*np.sin(2*np.pi*(53*x+2*(1-np.exp(-38*x))))*np.exp(-13*x))
voice=sosfilt(butter(2,[90,7400],fs=sr,btype='band',output='sos'),voice)
voice=.28*np.tanh(.48*voice)
fade=np.minimum(1,np.arange(len(voice))[::-1]/(sr*2))
mix=[]
for dt in [.18,.245]:
 y=voice+music
 for i in range(1,5):put(y,dt*i,(voice*.16+music*.21)*.51**(i-1))
 mix.append(.94*np.tanh(1.85*y)*fade)
sf.write('song.wav',np.array(mix).T,sr)
sf.write('vocals.wav',voice,sr)
sf.write('instrumental.wav',music*fade,sr)
print('done',np.max(abs(voice)))
