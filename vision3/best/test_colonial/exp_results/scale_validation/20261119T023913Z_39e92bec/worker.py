import json,subprocess
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
rows=json.loads(Path('requests.json').read_text());Path('clips').mkdir()
def one(r):
 subprocess.run(['ffmpeg','-v','error','-threads','1','-ss',str(r['start_s']),'-i',r['source_video'],'-t',str(r['end_s']-r['start_s']),'-map','0:v:0','-an','-c:v','libx264','-threads','1','-preset','fast','-crf','18','-movflags','+faststart',str(Path('clips')/(r['clip_id']+'.mp4'))],check=True)
 print(r['clip_id'],flush=True)
with ThreadPoolExecutor(max_workers=4) as pool:list(pool.map(one,rows))

import hashlib
def fingerprint(path):
 h=hashlib.sha256()
 with open(path,'rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
sources={p:fingerprint(p) for p in sorted({r['source_video'] for r in rows})}
hashes={r['clip_id']+'.mp4':fingerprint(Path('clips')/(r['clip_id']+'.mp4')) for r in rows}
Path('_SUCCESS').write_text(json.dumps(dict(source_hashes=sources,hashes=hashes,inference=False)))
