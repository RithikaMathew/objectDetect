#!/usr/bin/env python3
"""Extract clean encounter-centred clips from saved manual playback offsets; no inference."""
import argparse
from collections import defaultdict
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import shlex
import sys
import time
import uuid
import zipfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from cyclescope.service import hipergator as h
from pipeline.scale_validation.phase_a import write_csv

def windows(observations,manifest,padding=20):
 if padding<0:raise ValueError('Padding must be nonnegative')
 by_key=defaultdict(list)
 for r in observations:
  if r['key'] in manifest:by_key[r['key']].append(r)
 result=[]
 for key,rows in sorted(by_key.items()):
  encounters=defaultdict(list)
  for r in rows:encounters[r['encounter_id']].append(float(r['seconds']))
  intervals=sorted((max(0,min(v)-padding),max(v)+padding,[eid]) for eid,v in encounters.items())
  merged=[]
  for start,end,ids in intervals:
   if merged and start<=merged[-1][1]:merged[-1]=(merged[-1][0],max(end,merged[-1][1]),merged[-1][2]+ids)
   else:merged.append((start,end,ids))
  for i,(start,end,ids) in enumerate(merged):
   result.append(dict(clip_id=key+'_crossing_%02d'%(i+1),source_clip=key,site=manifest[key]['site'],source_video=manifest[key]['review_video_path'],start_s=start,end_s=end,
    encounter_ids=ids,time_basis='saved manual seconds on review playback; camera clock inferred, not verified',
    purpose='Find cyclist crossings of visible candidate timing lines; no known-distance claim',
    expected_observations=[dict(encounter_id=eid,start_s=min(encounters[eid]),end_s=max(encounters[eid])) for eid in ids]))
 return result

WORKER='''import json,subprocess
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
rows=json.loads(Path('requests.json').read_text());Path('clips').mkdir()
def one(r):
 subprocess.run(['ffmpeg','-v','error','-threads','1','-ss',str(r['start_s']),'-i',r['source_video'],'-t',str(r['end_s']-r['start_s']),'-map','0:v:0','-an','-c:v','libx264','-threads','1','-preset','fast','-crf','18','-movflags','+faststart',str(Path('clips')/(r['clip_id']+'.mp4'))],check=True)
 print(r['clip_id'],flush=True)
with ThreadPoolExecutor(max_workers=4) as pool:list(pool.map(one,rows))
'''

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--phase-a-run',type=Path,required=True);p.add_argument('--padding',type=float,default=20);p.add_argument('--remote',action='store_true');a=p.parse_args()
 data=json.loads((a.phase_a_run/'data.json').read_text());manifest={r['clip_key']:r for r in data['tables']['Manifest']}
 observations_path=Path('manual/analysis/normalized_observations.json');observations=json.loads(observations_path.read_text())['observations'];rows=windows(observations,manifest,a.padding)
 stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'_'+uuid.uuid4().hex[:8];out=a.phase_a_run.parent/stamp;out.mkdir()
 (out/'requests.json').write_text(json.dumps(rows,indent=2));write_csv(out/'cyclist_clip_index.csv',rows)
 (out/'provenance.json').write_text(json.dumps(dict(observations_sha256=hashlib.sha256(observations_path.read_bytes()).hexdigest(),phase_a=str(a.phase_a_run),padding=a.padding,code_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),inference=False),indent=2))
 if not a.remote:print(out);return
 cfg=h.settings();remote='/orange/xiangyan/rithika/vision/vision3/best/test_colonial/exp_results/scale_validation/'+stamp+'_cyclist_clips'
 try:
  h.ssh(cfg,'mkdir '+shlex.quote(remote));(out/'worker.py').write_text(WORKER)
  script='\n'.join(['#!/bin/bash','#SBATCH --job-name=cyclist-crossings','#SBATCH --account='+cfg['account'],'#SBATCH --qos='+cfg['qos'],'#SBATCH --partition='+cfg['partition'],'#SBATCH --cpus-per-task=4','#SBATCH --mem=8G','#SBATCH --time=00:20:00','#SBATCH --output='+remote+'/slurm.log','set -euo pipefail','module load ffmpeg','cd '+shlex.quote(remote),'/usr/bin/python3 worker.py','/usr/bin/python3 -m zipfile -c clips.zip clips',''])
  (out/'job.slurm').write_text(script)
  for name in ('worker.py','requests.json','job.slurm'):h.copy(cfg,str(out/name),remote+'/'+name)
  job=h.submit(cfg,remote);(out/'remote.json').write_text(json.dumps(dict(job_id=job,directory=remote)));print('CPU clip extraction '+job,flush=True)
  while True:
   status=h.scheduler_state(cfg,job);print(status,flush=True)
   if status=='COMPLETED':break
   if status in ('FAILED','CANCELLED','TIMEOUT','OUT_OF_MEMORY','NODE_FAIL'):raise RuntimeError(status)
   time.sleep(20)
  h.copy(cfg,remote+'/clips.zip',str(out/'clips.zip'),download=True);h.copy(cfg,remote+'/slurm.log',str(out/'slurm.log'),download=True)
  dest=out/'clips';dest.mkdir();hashes={}
  with zipfile.ZipFile(out/'clips.zip') as z:
   for r in rows:
    name=r['clip_id']+'.mp4';path=dest/name
    with path.open('xb') as f:f.write(z.read('clips/'+name))
    if not path.stat().st_size:raise ValueError('Empty extracted video')
    hashes[name]=hashlib.sha256(path.read_bytes()).hexdigest()
  (out/'_SUCCESS').write_text(json.dumps(dict(clips=len(rows),encounters=sum(len(r['encounter_ids']) for r in rows),hashes=hashes,inference=False),indent=2))
  html='<html><head><meta charset="utf-8"><title>Cyclist crossing clips</title></head><body style="font:16px system-ui;max-width:1000px;margin:30px auto"><h1>Saved cyclist sightings</h1><p>Clean clips around historical manual observations. Lines and their separation remain unconfirmed. No new detection or speed calculation.</p>'
  import html as safe
  for r in sorted(rows,key=lambda r:('pleasant' not in r['source_clip'],r['clip_id'])):
   html+='<section><h2>'+safe.escape(r['site'])+'</h2><p>'+safe.escape(r['clip_id'])+' · original review offset '+str(round(r['start_s'],2))+'–'+str(round(r['end_s'],2))+' s</p><video controls preload="metadata" width="720" src="clips/'+r['clip_id']+'.mp4"></video></section>'
  (out/'index.html').write_text(html+'</body></html>')
 except Exception as exc:
  (out/'_FAILED').write_text(json.dumps(dict(reason=str(exc))));raise
 print(out)
if __name__=='__main__':main()
