import json,subprocess,hashlib
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
rows=json.loads(Path('requests.json').read_text())
def one(r):
 p=Path('frames')/r['job'];p.mkdir(parents=True)
 ids=r['frames'];expr='+'.join('eq(n\\,%d)'%i for i in ids)
 subprocess.run(['ffmpeg','-v','error','-threads','1','-i',r['video'],'-vf','select='+expr,'-vsync','0',str(p/'%03d.png')],check=True)
 files=sorted(p.glob('*.png'))
 if len(files)!=len(ids):raise RuntimeError('Frame count mismatch')
 for f,index in zip(files,ids):f.rename(p/('frame_'+str(index)+'.png'))
 print(r['job']+': '+str(len(ids)),flush=True)
with ThreadPoolExecutor(max_workers=4) as pool:list(pool.map(one,rows))
