import json,subprocess
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
rows=json.loads(Path('requests.json').read_text());Path('clips').mkdir()
def one(r):
 subprocess.run(['ffmpeg','-v','error','-threads','1','-ss',str(r['start_s']),'-i',r['source_video'],'-t',str(r['end_s']-r['start_s']),'-map','0:v:0','-an','-c:v','libx264','-threads','1','-preset','fast','-crf','18','-movflags','+faststart',str(Path('clips')/(r['clip_id']+'.mp4'))],check=True)
 print(r['clip_id'],flush=True)
with ThreadPoolExecutor(max_workers=4) as pool:list(pool.map(one,rows))
