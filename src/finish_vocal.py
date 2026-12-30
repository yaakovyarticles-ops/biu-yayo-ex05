"""Restore the written melody and phrase positions to the selected male take.
Run from any directory with the voice requirements installed. With no argument
this writes a comparison WAV, leaving the saved vocal intact.
"""
from pathlib import Path
from io import BytesIO
import sys,json
import numpy as np
import soundfile as sf
import parselmouth as pm
from parselmouth.praat import call
from scipy import signal as ss
from scipy.ndimage import gaussian_filter1d,median_filter
from scipy.interpolate import PchipInterpolator

root=Path(__file__).resolve().parent
sr=22050
score=json.loads((root/'melody.json').read_text())
times=sorted(map(int,score))

def notes(t,tx,phase=0):
 d=score[str(t)]
 k,v,c,b=d['knots'],d['vals'],np.array(d['centers']),d['bounds']
 # retain the scoops and grace notes of the guide
 vals=PchipInterpolator(k,v)(np.clip(tx,k[0],k[-1]))
 age=np.maximum(0,tx-c[np.maximum(0,np.searchsorted(c,tx)-1)])
 vib=np.sin((tx+phase)*2*np.pi*5.21+.32*np.cos(tx*8.3))*.235*np.clip((age-.10)*3.8,0,1)
 return vals+vib+.063*np.sin(tx*17)-.98*np.clip((tx-b[-1]+.22)/.22,0,1)**1.8
def tune(x,t,offset=0):
 sx=pm.Sound(x,sr)
 obj=call(sx,'To Manipulation',.006,71,337)
 pt=call(obj,'Extract pitch tier')
 pp=sx.to_pitch(time_step=.005,pitch_floor=71,pitch_ceiling=337)
 hz=pp.selected_array['frequency'];tx=pp.xs();ok=hz>0
 midi=69+12*np.log2(np.interp(tx,tx[ok],hz[ok])/440)
 midi=median_filter(midi,size=5)
 mel=notes(t,tx)
 drift=midi-gaussian_filter1d(midi,13)
 n=mel+.55*np.tanh(drift*.55)+offset
 call(pt,'Remove points between',0,5)
 for a,b in zip(tx[::2],n[::2]):
  call(pt,'Add point',a,440*2**((b-69)/12))
 call([pt,obj],'Replace pitch tier')
 y=call(obj,'Get resynthesis (overlap-add)').values[0]
 return y

def sing(y,offset):
 out=np.zeros_like(y)
 for t in times:
  j=t*sr+score[str(t)]['lag']
  z=y[j:j+sr*4].copy()
  z[:400]*=np.linspace(0,1,400)
  z[-370:]*=np.linspace(1,0,370)
  u=tune(z,t,offset)
  out[sr*t:sr*(t+4)]=u*.091/np.std(u)
 # The lead and the octave were each bounced to a 16-bit WAV before mixing.
 buf=BytesIO()
 sf.write(buf,out/np.max(abs(out))*.95,sr,format="WAV",subtype="PCM_16")
 buf.seek(0)
 return sf.read(buf)[0]

def eq(s,a,b):
 return ss.sosfilt(ss.butter(2,[a,b],btype='bandpass',fs=sr,output='sos'),s)
def mix(y,upper):
 out=y.copy()
 for k,t in enumerate(times):
  idx=slice(t*sr,t*sr+4*sr)
  a=y[idx]/np.std(y[idx])
  b=upper[idx]/np.std(upper[idx])
  p=t>=28 and t<44
  # Keep the sung lead clear; tuck the octave under it for depth.
  melody=b+(.205 if p else .12)*eq(a,72,1650)
  melody=melody-.16*eq(melody,300,540)+.23*eq(melody,2100,5800)
  out[idx]=melody/np.std(melody)*(.086 if p else .081)
 return out

if __name__=="__main__":
 raw,rate=sf.read(root/'magnific.mp3')
 assert rate==44100 and raw.ndim==1
 track=ss.resample_poly(raw,1,2)
 # Restore the instrumental lead-in and tail omitted from the upload.
 y=np.pad(track,(round(3.7*sr),60*sr))[:60*sr]
 x=mix(sing(y,-12),sing(y,0))
 dest=Path(sys.argv[1]) if len(sys.argv)>1 else root/'vocals-check.wav'
 sf.write(dest,x/np.max(np.abs(x))*.92,sr)
