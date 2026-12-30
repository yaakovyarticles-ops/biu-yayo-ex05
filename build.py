"""Compose the timeline. Dissolves read live overlap from both sources without shortening the song."""
import json,os,sys,subprocess as sp
from pathlib import Path
from PIL import Image
os.chdir(Path(__file__).resolve().parent)
if '--edit' not in sys.argv:
 for script in ('music.py','draw.py'):sp.run([sys.executable,script],check=True)
from effects import finish,ease
plan=json.load(open('timeline.json'))
fps=plan['fps'];slots=plan['slots'];duration=slots[-1]['end']
size=tuple(map(int,plan['size'].split('x')))
def writer(filename):
 return sp.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',plan['size'],'-r',str(fps),'-i','-','-i',plan['song'],'-af','volume=-2.4dB','-c:a','aac','-b:a','192k','-ar','44100','-c:v','libx264','-threads','4','-preset','veryfast','-crf','17' if filename=='final.mp4' else '22','-pix_fmt','yuv420p','-movflags','+faststart','-t',str(duration),filename],stdin=sp.PIPE)
def get_frame(reader,slot):
 raw=reader.stdout.read(size[0]*size[1]*3)
 if len(raw)!=size[0]*size[1]*3:raise RuntimeError('Insufficient frames for '+slot['clip'])
 return raw
rough=writer('rough.mp4');out=writer('final.mp4');tail=[]
for k,slot in enumerate(slots):
 count=round((slot['end']-slot['start'])*fps)
 extra=round(.5*fps) if k+1<len(slots) and slots[k+1]['transition']=='dissolve' else 0
 reader=sp.Popen(['ffmpeg','-v','error','-ss',str(slot['clip_in']),'-i',slot['clip'],'-frames:v',str(count+extra),'-f','rawvideo','-pix_fmt','rgb24','-'],stdout=sp.PIPE)
 for j in range(count):
  raw=get_frame(reader,slot)
  rough.stdin.write(raw)
  im=Image.frombytes('RGB',size,raw)
  if slot['transition']=='dissolve' and j<len(tail):im=Image.blend(tail[j],im,ease((j+1)/len(tail)))
  out.stdin.write(finish(im,slot['start']+j/fps).tobytes())
 tail=[Image.frombytes('RGB',size,get_frame(reader,slot)) for _ in range(extra)]
 reader.stdout.close()
 if reader.wait()!=0:raise RuntimeError(slot['clip'])
for p in (rough,out):
 p.stdin.close()
 if p.wait()!=0:raise RuntimeError('Encoding failed')
