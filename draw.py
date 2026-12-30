"""Prepare only the approved, silent shots. Keep all stock outside version control."""
import json,os,subprocess as sp
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
root=Path(__file__).resolve().parent
os.chdir(root)
local=root.parents[1]/'work/v2/raw'
cache=Path(os.getenv('OD_REGA_MEDIA',local if local.is_dir() else root/'.cache'))
cache.mkdir(exist_ok=True,parents=True)
Path('clips').mkdir(exist_ok=True)
shots=json.load(open('shotlist.json'))
stock=json.load(open('src/stock.json'))
def download(row):
 i,page,url,license_url=row
 src=cache/f'{i}.mp4'
 if not src.is_file():
  if not url.startswith('https://assets.mixkit.co/') or not license_url.endswith('#videoFree'):
   raise ValueError(page)
  tmp=src.with_suffix('.partial')
  sp.run(['curl','-fLsS','--max-time','150','-o',str(tmp),url],check=True)
  tmp.replace(src)
def render(row):
 i=row['source'];src=cache/f'{i}.mp4'
 out=Path(row['clip']);tmp=out.with_suffix('.tmp.mp4')
 if out.is_file() and out.stat().st_mtime>max(Path(k).stat().st_mtime for k in ['draw.py','shotlist.json',src]):return
 width=2*round(640*row['zoom'])
 # A physical crop keeps tall footage upright. The second cup shot runs in slow motion.
 grade=('eq=contrast=1.13:saturation=0.78:brightness=-0.04,colorbalance=rs=-.04:bs=.06:rm=-.025:bh=.03' if i in (1732,1735) else
        'eq=contrast=1.04:saturation=1.09,colorbalance=rs=-.025:bs=.035:rh=.075:gh=.012:bh=-.05' if i in (4377,4409) else
        'eq=contrast=1.055:saturation=.92:brightness=-.014,colorbalance=bs=.024:rh=.046:gh=.016:bh=-.043' if i in (100252,41864) else
        'eq=contrast=.976:saturation=.89:brightness=.012,colorbalance=bs=.034')
 if row['clip']=='clips/07.mp4':grade='eq=contrast=1.04:brightness=-.072:saturation=.55,colorbalance=rs=-.035:bs=.08:bh=.03'
 f=(f"setpts=(PTS-STARTPTS)/{row['speed']},fps=24,scale={width}:-2:flags=lanczos,"
    f"crop=1280:720:(iw-ow)*{row['x']}:(ih-oh)*{row['y']},setsar=1,{grade},vignette=PI/6")
 n=round(24*(row['duration']+row['tail']))
 sp.run(['ffmpeg','-v','error','-y','-ss',str(row['source_in']),'-i',str(src),'-an','-vf',f,'-frames:v',str(n),'-c:v','libx264','-preset','veryfast','-threads','3','-crf','15','-pix_fmt','yuv420p',str(tmp)],check=True)
 count=sp.check_output(['ffprobe','-v','error','-select_streams','v','-show_entries','stream=nb_frames','-of','csv=p=0',str(tmp)],text=True)
 if int(count)!=n:raise ValueError((out,count,n))
 tmp.replace(out)
with ThreadPoolExecutor(3) as pool:
 list(pool.map(download,stock))
 list(pool.map(render,shots))
print('Ready:',len(shots),'edits from',len(stock),'Mixkit sources.')
