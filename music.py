"""Check the musical pulse of the original Magnific export. No audio is synthesized."""
import soundfile as sf, numpy as np, json
from scipy.signal import correlate
x,s=sf.read('song.mp3')
t=len(x)/s
# Positive spectral changes give guitar attacks, drum hits and voice entrances.
hop=round(.005*s)
n=2048
windows=np.lib.stride_tricks.sliding_window_view(x.mean(axis=1),n)[::hop]
spec=np.abs(np.fft.rfft(windows*np.hanning(n)))[:,2:450]
flux=np.maximum(0,np.diff(np.log(1+spec*6),axis=0)).mean(axis=1)
times=(np.arange(len(flux))*hop+hop+n/2)/s
pulse=flux-np.mean(flux)
score=correlate(pulse,pulse,method="fft")[len(pulse)-1:]
lo,hi=round(.34*s/hop),round(.9*s/hop)
period=(lo+np.argmax(score[lo:hi]))*hop/s
bpm=round(60/period)
print(bpm,period)

phases=np.arange(0,60/bpm,.005)
step=60/bpm
# Score short onset clusters against a grid across the entire song.
def fit(p):
 dt=(times-p+step/2)%step-step/2
 return np.sum(flux*np.exp(-.5*(dt/.034)**2))
phase=float(phases[np.argmax([fit(p) for p in phases])])
print(bpm,phase)
with open('beats.json','w') as target:
 json.dump(dict(bpm=bpm,beats=np.round(np.arange(phase,t,step),4).tolist()),target)
