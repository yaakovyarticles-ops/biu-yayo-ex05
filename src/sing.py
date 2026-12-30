from base import *
import parselmouth as pm
from parselmouth.praat import call

# Each dot divides syllables. Stress marks use the Hebrew Piper convention.
lines=[
(4,'jˈom ʃi.ʃˈi, ha.ʔˈoʁ ˈal, hˈa.kˈiʁ.', '33565321',[2,1,2.5,1,2,1.5,1.5,3.5]),
(8,'ˈod la.kˈo.aχ me.va.kˈeʃ me.χˈiʁ.', '223543212',[2,1,2,1.5,1,1,2.5,1,3.5]),
(12,'ˈat ma.ni.χˈa mu.lˈi kˈos tˈe.', '33566553',[2,1,1.5,2.5,1.5,2,1.5,3.25]),
(16,'a.nˈi ʔo.mˈeʁ lˈaχ ˈod da.kˈa.', '32435321',[1.5,2,1.5,2,2.5,2,1,3]),
(20,'ve.ʔˈad ʃe.ʔa.nˈi, mˈe.ʁˈim ʔˈet ha.ʁˈoʃ.', '1123435323',[1,2,1,1,1.5,1.5,2,1.25,1.25,3]),
(24,'kvˈaʁ ˈen a.dˈim me.ʔˈal, ha.kˈos.', '22343222',[2,2,1,2,1.5,2,1.5,3.25]),
(28,'kˈol ha.ʃa.vˈu.ʔa ba.nˈi.ti χa.lo.nˈot.', '55688765653',[2,1,1,1.5,1,1,1.75,1,1,1,3]),
(32,'ve.ʃa.χˈaχ.ti le.ʔa.bˈit be.ʔe.χˈad.', '3456554322',[1,1,2,1.5,1,1.5,2.5,1,1.25,2.75]),
(36,'kˈol ha.ʃa.vˈu.ʔa sa.fˈaʁ.ti kni.sˈot.', '5568876565',[2,1,1,1.5,1,1,1.75,1.25,1.5,3]),
(40,'ve.ˈat χi.kˈit ʃe.a.vˈo.', '4323433',[1.5,2.5,1.5,3,1.5,1.5,3.5]),
(48,'ˈat mo.zˈe.ɡet lˈi ˈod kˈos.', '3213532',[2,1.5,2,1.5,2,2.5,3.5]),
(52,'ha.pˈa.ʔam, hˈi χa.mˈa.', '323211',[1.5,2.5,2,2.5,1.5,4.75])]
midi=[0,50,52,54,55,57,59,61,62]
def process(row,mode=0):
 t,ph,notes,units=row
 ph=ph[:-1]
 p=ph.replace('.','')+'.'
 chars,data,d,y=prep(p,.53)
 vowels=[i for i,c in enumerate(chars) if c in 'aeiou']
 assert len(vowels)==len(notes)==len(units),(ph,len(vowels),len(notes))
 bounds=np.cumsum([0]+units)*.25+.08
 dd=d.copy()
 # control VITS duration per syllable
 syll=[];ix=2
 for w in ph.split(' '):
  for chunk in w.split('.'):
   syll.append(ix);ix+=2*len(chunk)
  ix+=2
 syll.append(len(chars)-4)
 for j,(a,b) in enumerate(zip(syll,syll[1:])):
  need=round((bounds[j+1]-bounds[j])*sr/256)
  v=vowels[j];st=v-2 if chars[v-2]=='ˈ' else v
  weights=np.zeros_like(d)
  weights[st:v+2]=1
  weights[max(a,st-1)]=.15
  if b-2>v and chars[b-2]==' ':weights[v+1]=.65
  section=dd[a:b];inc=need-sum(section)

  # Keep consonant articulation. Lengthen the vowel in two stages.
  if inc>0:
   z=weights[a:b]*np.sqrt(section)
   dd[a:b]+=np.diff(np.round(np.cumsum(np.r_[0,z/z.sum()*min(inc*(.37 if t in [28,36,40,48] else .56),16)])))
  else:dd[a:b]=np.maximum(1,np.diff(np.round(np.cumsum(np.r_[0,section*need/sum(section)]))))
 dd[:2]=[4,2];dd[-4:]=[2,2,2,3]
 data[dur]=dd[None,None,:].astype(np.float32)
 raw=sing.run(None,data)[0].ravel()
 times=np.cumsum(np.r_[0,dd])*256/sr
 a=pm.Sound(raw,sr)
 obj=call(a,'To Manipulation',.008,88,415)
 pt=call(obj,'Extract pitch tier')
 dt=call(obj,'Extract duration tier')
 call(pt,'Remove points between',0,a.duration)
 grid=np.arange(0,len(raw))/sr
 power=np.convolve(raw**2,np.ones(480)/480,mode='same')
 centers=[]; knots=[];vals=[]
 for j,(u,w) in enumerate(zip(syll,syll[1:])):
  v=vowels[j];st=v-2 if chars[v-2]=='ˈ' else v
  left=times[u];right=times[w]
  center=(times[st]+times[v+2])/2
  # Estimate the voiced nucleus from its energy close to the vowel.
  sigma=max(.022,(times[v+2]-times[st])*.36)
  lo=round(sr*max(left+.02,center-1.4*sigma))
  hi=round(sr*min(right-.02,center+1.4*sigma))
  score=power[lo:hi]*np.exp(-.5*((grid[lo:hi]-center)/sigma)**2)
  center=(np.argmax(score)+lo)/sr
  centers.append(center)
  r=min(.078,center-left-.002,right-center-.002,sigma*1.5)
  extra=(bounds[j+1]-bounds[j])-(right-left)
  if extra>0:
   for off,scale in [(-1,0),(-.55,1),(.55,1),(1,0)]:call(dt,'Add point',center+off*r,1+scale*extra/(1.55*r))
  else:
   for x in (left+.001,right-.001):call(dt,'Add point',x,1+extra/(right-left))
 call([dt,obj],'Replace duration tier')
 res=call(obj,'Get resynthesis (overlap-add)')
 if mode==1:return res.values[0]
 obj=call(res,'To Manipulation',.008,85,415)
 pt=call(obj,'Extract pitch tier')
 call(pt,'Remove points between',0,res.duration)
 # Legato pitches, small scoops on the attacks, expressive endings.
 centers=np.array([bounds[j]+min(.095,max(.02,centers[j]-times[u]-.046)) for j,u in enumerate(syll[:-1])])
 for j,n in enumerate(notes):
  st=centers[j];end=centers[j+1] if j+1<len(notes) else bounds[-1]
  q=midi[int(n)]
  last=midi[int(notes[j-1])] if j else q-1.45
  key=[(st-.058,last-.16),(st+.040,q+.16),(st+.121,q-.05)]
  if j==len(notes)-1 and end-st>.48:
   if t in (4,12,28,40,52): key+=[(st+.22,q+.03),(st+.30,q+1.91),(st+.39,q+1.84),(st+.48,q-.04)]
   key+=[(end-.03,q-.60)]
  else:key+=[(end-.063,q-.12)]
  for x,y in key:
   if not knots or x>knots[-1]:knots.append(x);vals.append(y)
 # Retain the local inflection of the Hebrew vowel without changing the melodic target.
 from scipy.ndimage import gaussian_filter1d
 track=res.to_pitch(time_step=.005,pitch_floor=88,pitch_ceiling=420)
 hz=track.selected_array['frequency'];tx=track.xs();ok=hz>0
 native=np.interp(tx,tx[ok],12*np.log2(hz[ok]/200))
 micro=gaussian_filter1d(native,2)-gaussian_filter1d(native,22)
 for x in np.arange(0,res.duration,.008):
  j=np.searchsorted(centers,x,side='right')-1
  age=max(0,x-centers[max(j,0)])
  v=np.interp(x,knots,vals)+.08*np.sin(x*17)+.255*np.sin(2*np.pi*5.35*x+.22*np.cos(x*9))*min(1,age*3.4)
  v+=.48*np.tanh(np.interp(x,tx,micro)*.68)
  if x>bounds[-1]-.24:v-=1.25*min(1,(x-bounds[-1]+.24)/.24)**1.78
  f=440*2**((v-69)/12)
  call(pt,'Add point',x,f)
 call([pt,obj],'Replace pitch tier')
 return call(obj,'Get resynthesis (overlap-add)').values[0]


if __name__=='__main__':
 out=np.zeros(60*sr)
 for row in lines:
  y=process(row)
  j=row[0]*sr
  print(row[0],round(len(y)/sr,3))
  y=y[:sr*4]
  y[-480:]*=np.linspace(1,0,480)
  y*=.079/(np.mean(y*y)**.5+1e-8)
  out[j:j+len(y)]=y
 sf.write('vocals.wav',out/np.max(abs(out))*.95,sr)
