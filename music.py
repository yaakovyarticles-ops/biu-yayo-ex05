import numpy as np, soundfile as sf, subprocess,json
from pathlib import Path
from scipy.signal import butter,sosfilt,correlate
v,s=sf.read('src/vocals.wav')
m,_=sf.read('src/instrumental.wav')
order=[0,1,2,5,6,7,8,9,10,11,12,13,19,20,20]
def edit(x):
 chunks=[]
 for j,i in enumerate(order):
  y=x[i*s*4:(i+1)*s*4].copy()
  n=int(.014*s)
  y[:n]*=np.linspace(0,1,n);y[-n:]*=np.linspace(1,0,n)
  chunks.append(y)
 return np.concatenate(chunks)
voice=v.copy()
music=edit(m)
x=np.arange(int(.16*s))/s
kick=.13*np.sin(2*np.pi*(59*x+1.7*(1-np.exp(-48*x))))*np.exp(-24*x)
for j in range(120):
 i=j*s//2
 music[i:i+len(x)]+=kick*(1 if j%4==0 else .56)
from scipy.signal import fftconvolve
from scipy.ndimage import uniform_filter1d
assert len(voice)==len(music)==60*s
def band(x,cutoff,btype):
 return sosfilt(butter(2,cutoff,btype=btype,output='sos',fs=s),x)
# Smooth dynamics over a syllable. Keep the intelligibility band centered and dry.
voice=band(voice,90,'highpass')
voice+=.15*band(voice,[1500,4600],'bandpass')
env=np.sqrt(np.maximum(uniform_filter1d(voice**2,int(.085*s)),0))
voice*=np.clip((.061/(env+.0009))**.48,.50,1.60)
voice*=.060/np.sqrt(np.mean(voice**2))
music-=.15*band(music,[1000,4100],'bandpass')
duck=np.clip(uniform_filter1d(env,int(.24*s))*11,0,1)
music*=1-.12*duck
# Separate left and right early reflections and a short, diffuse room tail.
def room(track,seed):
 rng=np.random.default_rng(seed)
 ts=np.arange(round(.96*s))/s
 ir=band(rng.normal(size=len(ts)),[290,6200],'bandpass')
 ir*=np.exp(-6.6*ts)*np.clip((ts-.034)*85,0,1)
 ir/=np.linalg.norm(ir)
 return fftconvolve(track,ir)[:len(track)]
tail=[room(voice,i)*.23+room(music,i+7)*.15 for i in (1,2)]
def mix(gain):
 out=[]
 for j in range(2):
  dry=music+gain*voice
  mix=dry+tail[j]
  out.append(.91*np.tanh(mix*2.13)*np.minimum(1,np.arange(len(mix))[::-1]/s))
 return np.stack(out,axis=1)
for name,g in [('A',.8),('song',1.14)]:
 y=mix(g)
 subprocess.run(['ffmpeg','-loglevel','error','-y','-f','f32le','-ar',str(s),'-ac','2','-i','-','-ar','44100','-b:a','192k',name+'.mp3'],input=y.astype('<f4').tobytes(),check=True)
wave,rate=sf.read('song.mp3')
# Match the actual kick transient in the encoded mix.
from scipy.signal import find_peaks
assert rate==2*s
corr=correlate(wave[::2].mean(axis=1),kick,mode="valid",method="fft")
hits=find_peaks(abs(corr),distance=int(.30*s),height=np.max(abs(corr))*.14)[0]
period=np.median(np.diff(hits))/s
bpm=round(60/period)
print(f'{bpm} BPM, median interval {period:.6f} s, {len(hits)} candidates')
assert bpm==120
json.dump(dict(bpm=bpm,beats=[i*60/bpm for i in range(121)]),open('beats.json','w'))
lines=Path('src/song.txt').read_text().splitlines()
def stamp(t):return f'00:00:{t:02d},000' if t<60 else '00:01:00,000'
lyrics=[(j*4,lines[i]) for j,i in enumerate(order) if j not in (0,11,14)]
lyrics.append((56,'סלמאתק לכולם יא חביבי'))
Path('lyrics.srt').write_text(''.join(f'{n}\n{stamp(t)} --> {stamp(t+4)}\n{line}\n\n' for n,(t,line) in enumerate(lyrics,1)))
Path('lyrics.txt').write_text('\n'.join({4:'[בית]\n',28:'[פזמון]\n',48:'[סיום]\n',56:'[חתימה על המסך]\n'}.get(t,'')+line for t,line in lyrics))
