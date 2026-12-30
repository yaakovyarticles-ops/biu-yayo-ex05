import numpy as np, soundfile as sf, subprocess,json
from pathlib import Path
from scipy.signal import butter,sosfilt,correlate
v,s=sf.read('src/vocals.wav')
m,_=sf.read('src/instrumental.wav')
order=[0,1,2,5,6,7,8,9,10,11,12,13,19,20,20]
def edit(x,voice=False):
 chunks=[]
 for j,i in enumerate(order):
  y=x[i*s*4:(i+1)*s*4].copy()
  if voice and j in (11,14):y*=0
  n=int(.014*s)
  y[:n]*=np.linspace(0,1,n);y[-n:]*=np.linspace(1,0,n)
  chunks.append(y)
 return np.concatenate(chunks)
voice=edit(v,True)
music=edit(m)
x=np.arange(int(.16*s))/s
kick=.13*np.sin(2*np.pi*(59*x+1.7*(1-np.exp(-48*x))))*np.exp(-24*x)
for j in range(120):
 i=j*s//2
 music[i:i+len(x)]+=kick*(1 if j%4==0 else .56)
def mix(gain):
 out=[]
 for dt in (.092,.132):
  dry=voice*gain+music
  y=dry+.115*np.roll(dry,int(dt*s))
  y[:int(dt*s)]=dry[:int(dt*s)]
  out.append(.91*np.tanh(y*1.85)*np.minimum(1,np.arange(len(y))[::-1]/s))
 return np.stack(out,axis=1)
for name,g in [('A',.86),('song',1.12)]:
 y=mix(g)
 subprocess.run(['ffmpeg','-loglevel','error','-y','-f','f32le','-ar',str(s),'-ac','2','-i','-','-b:a','192k',name+'.mp3'],input=y.astype('<f4').tobytes(),check=True)
wave,_=sf.read('song.mp3')
# Match the actual kick transient in the encoded mix.
from scipy.signal import find_peaks
corr=correlate(wave.mean(axis=1),kick,mode="valid",method="fft")
hits=find_peaks(abs(corr),distance=int(.30*s),height=np.max(abs(corr))*.14)[0]
period=np.median(np.diff(hits))/s
print(len(hits),period)
bpm=round(60/period)
print(bpm,'BPM')
assert bpm==120
json.dump(dict(bpm=bpm,beats=[i*60/bpm for i in range(121)]),open('beats.json','w'))
lines=Path('src/song.txt').read_text().splitlines()
def stamp(t):return f'00:00:{t:02d},000' if t<60 else '00:01:00,000'
lyrics=[(j*4,lines[i]) for j,i in enumerate(order) if j not in (0,11,14)]
lyrics.append((56,'סלמאתק לכולם יא חביבי'))
Path('lyrics.srt').write_text(''.join(f'{n}\n{stamp(t)} --> {stamp(t+4)}\n{line}\n\n' for n,(t,line) in enumerate(lyrics,1)))
Path('lyrics.txt').write_text('\n'.join({4:'[בית]\n',28:'[פזמון]\n',48:'[סיום]\n',56:'[חתימה על המסך]\n'}.get(t,'')+line for t,line in lyrics))
