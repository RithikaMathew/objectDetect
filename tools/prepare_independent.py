#!/usr/bin/env python3
"""Freeze a per-camera/time-stratified sample of the 18 existing clips; fetch clean frames on CPU."""
import argparse
from datetime import datetime,timezone
import json
from pathlib import Path
import shlex
import sys
import time
import uuid
import zipfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from cyclescope.service import independent,hipergator as h

WORKER='''import json,subprocess,hashlib
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
rows=json.loads(Path('requests.json').read_text())
def one(r):
 p=Path('frames')/r['job'];p.mkdir(parents=True)
 ids=r['frames'];expr='+'.join('eq(n\\\\,%d)'%i for i in ids)
 subprocess.run(['ffmpeg','-v','error','-threads','1','-i',r['video'],'-vf','select='+expr,'-vsync','0',str(p/'%03d.png')],check=True)
 files=sorted(p.glob('*.png'))
 if len(files)!=len(ids):raise RuntimeError('Frame count mismatch')
 for f,index in zip(files,ids):f.rename(p/('frame_'+str(index)+'.png'))
 print(r['job']+': '+str(len(ids)),flush=True)
with ThreadPoolExecutor(max_workers=4) as pool:list(pool.map(one,rows))
'''

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--phase-a-run',type=Path,required=True);p.add_argument('--annotator',default='primary');p.add_argument('--seed',type=int,default=20261117);p.add_argument('--data',type=Path,default=Path('cyclescope/data/jobs'));a=p.parse_args()
 evidence=json.loads((a.phase_a_run/'data.json').read_text());rows=evidence['tables']['Manifest'];
 if len(rows)!=18:raise ValueError('This study requires the complete 18-clip Phase A manifest')
 times={r['clip_key']:r for r in evidence['tables']['TimeBase']}
 stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'_'+uuid.uuid4().hex[:8]
 out=a.phase_a_run.parent/('phaseB_'+stamp);out.mkdir();requests=[];sessions=[];frozen=[]
 for row in rows:
  key=row['clip_key'];log=json.loads((a.phase_a_run/'remote_inputs/windows'/key/'run_log.json').read_text())
  jid=uuid.uuid4().hex[:10];folder=a.data/jid;folder.mkdir(parents=True)
  meta=dict(frames=times[key]['frames'],fps=log['fps'],width=log['resolution'][0],height=log['resolution'][1],pipeline='independent_label_only')
  design=independent.plan(folder,meta,a.annotator,a.seed,2,'unknown')
  # Same design seed enables a second annotator to reproduce this exact frame set.
  state=dict(id=jid,name=key,status='ready',research_label_only=True,meta=meta,tracks=[],analysis=dict(calibrated=False),research_study=stamp,source_clip=row,source_phaseA=str(a.phase_a_run.resolve()))
  frozen.append(dict(job_id=jid,state=state,design=design))
  (folder/'state.json').write_text(json.dumps(state,indent=2));sessions.append(dict(job_id=jid,clip_key=key,session_id=design['id'],frames=design['frames']))
  requests.append(dict(job=jid,video=row['review_video_path'],frames=[r['frame'] for r in design['frames']]))
 (out/'frozen_sessions.json').write_text(json.dumps(frozen,indent=2))
 (out/'sessions.json').write_text(json.dumps(sessions,indent=2));(out/'requests.json').write_text(json.dumps(requests,indent=2))
 (out/'worker.py').write_text(WORKER);cfg=h.settings();remote='/orange/xiangyan/rithika/vision/vision3/best/test_colonial/exp_results/scale_validation/'+out.name
 try:
  h.ssh(cfg,'mkdir '+shlex.quote(remote))
  script='\n'.join(['#!/bin/bash','#SBATCH --job-name=independent-frames','#SBATCH --account='+cfg['account'],'#SBATCH --qos='+cfg['qos'],'#SBATCH --partition='+cfg['partition'],'#SBATCH --cpus-per-task=4','#SBATCH --mem=8G','#SBATCH --time=00:30:00','#SBATCH --output='+remote+'/slurm.log','set -euo pipefail','module load ffmpeg','cd '+shlex.quote(remote),'/usr/bin/python3 worker.py','/usr/bin/python3 -m zipfile -c frames.zip frames',''])
  (out/'job.slurm').write_text(script)
  for name in ('worker.py','requests.json','job.slurm'):h.copy(cfg,str(out/name),remote+'/'+name)
  job=h.submit(cfg,remote);(out/'remote.json').write_text(json.dumps(dict(job_id=job,directory=remote)));print('CPU frame extraction '+job,flush=True)
  while True:
   status=h.scheduler_state(cfg,job);print(status,flush=True)
   if status=='COMPLETED':break
   if status in ('FAILED','CANCELLED','TIMEOUT','OUT_OF_MEMORY','NODE_FAIL'):raise RuntimeError(status)
   time.sleep(20)
  h.copy(cfg,remote+'/frames.zip',str(out/'frames.zip'),download=True)
  hashes={}
  with zipfile.ZipFile(out/'frames.zip') as z:
   for req in requests:
    dest=a.data/req['job']/'research/frames';dest.mkdir()
    for frame in req['frames']:
     path=dest/(str(frame)+'.png');path.write_bytes(z.read('frames/'+req['job']+'/frame_'+str(frame)+'.png'));path.chmod(0o444);hashes[str(path)]=independent.sha(path)
  (out/'_SUCCESS').write_text(json.dumps(dict(clips=len(rows),frames=len(hashes),seed=a.seed,frame_hashes=hashes,source_phaseA=str(a.phase_a_run),code_sha256=independent.sha(__file__)),indent=2))
 except Exception as exc:
  (out/'_FAILED').write_text(json.dumps(dict(reason=str(exc))));raise
 print(out)
if __name__=='__main__':main()
