#!/usr/bin/env python3
"""Clean inspection stills for five reference sites; not a detection-evaluation sample."""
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
from cyclescope.service import hipergator as h,independent

WORKER='''import json,subprocess,zipfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
requests=json.loads(Path('requests.json').read_text())
def one(r):
 out=Path('frames')/r['key'];out.mkdir(parents=True);images=[]
 if r.get('archive_member'):
  with zipfile.ZipFile(r['archive']) as z:(out/'original.jpg').write_bytes(z.read(r['archive_member']))
  subprocess.run(['ffmpeg','-v','error','-i',str(out/'original.jpg'),str(out/'0.png')],check=True)
  images=[dict(frame=0,source_offset_s=None,description='Original archived camera JPEG sidecar; precise video frame/time correspondence unverified')]
 else:
  for i,offset in enumerate([10,30,50]):
   subprocess.run(['ffmpeg','-v','error','-ss',str(offset),'-i',r['video'],'-frames:v','1',str(out/(str(i)+'.png'))],check=True)
   images.append(dict(frame=i,source_offset_s=offset,description='Clean video still at requested playback offset; inspection index is not native video frame number'))
 info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','stream=width,height','-of','json',str(out/'0.png')],text=True))['streams'][0]
 (out/'result.json').write_text(json.dumps(dict(images=images,width=info['width'],height=info['height'])))
 print(r['key'],flush=True)
with ThreadPoolExecutor(max_workers=4) as pool:list(pool.map(one,requests))
'''

def requests():
 metadata=json.loads(Path('data/reviews/speed_readiness_47393224/camera_metadata.json').read_text());lookup={r['site']:r for r in metadata}
 rows=[]
 for site,camera in [('Baxter','Baxter'),('Daniels','Daniels Path'),('West Orange/Park','West Orange Path'),('Winter Park','Winter Park Rd Speed')]:
  rows.append(dict(key=camera.lower().replace(' ','_').replace('/','_'),site=site,camera=camera,video=lookup[camera]['video']['path'],year=2019,study_correspondence='candidate camera alias; exact speed-study session and timing endpoints unverified'))
 for side,device in [('North','SCU8PM'),('South','SCU8OG')]:
  member=f'MioVision Data/2022 Data/Silver Star/{side} Side/Standard_{device}_2022-05-10_0000/Standard_{device}_2022-05-10_0000.013.jpg'
  rows.append(dict(key='silver_star_'+side.lower(),site='Silver Star',camera='Silver Star '+side+' Side',year=2022,archive='/orange/xiangyan/rithika/vision/MioVision_Data.zip',archive_member=member,
   study_correspondence='2022 camera sidecar only; NOT established as the workbook speed-study camera/session. No 2019 Silver Star footage found in the archive listing.'))
 return rows

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--data',type=Path,default=Path('cyclescope/data/jobs'));a=p.parse_args()
 stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'_'+uuid.uuid4().hex[:8];out=Path('vision3/best/test_colonial/exp_results/scale_validation')/stamp;out.mkdir();rows=requests()
 (out/'requests.json').write_text(json.dumps(rows,indent=2));(out/'worker.py').write_text(WORKER)
 cfg=h.settings();remote='/orange/xiangyan/rithika/vision/vision3/best/test_colonial/exp_results/scale_validation/'+stamp+'_timing_frames'
 try:
  h.ssh(cfg,'mkdir '+shlex.quote(remote))
  script='\n'.join(['#!/bin/bash','#SBATCH --job-name=timing-line-frames','#SBATCH --account='+cfg['account'],'#SBATCH --qos='+cfg['qos'],'#SBATCH --partition='+cfg['partition'],'#SBATCH --cpus-per-task=4','#SBATCH --mem=8G','#SBATCH --time=00:10:00','#SBATCH --output='+remote+'/slurm.log','set -euo pipefail','module load ffmpeg','cd '+shlex.quote(remote),'/usr/bin/python3 worker.py','/usr/bin/python3 -m zipfile -c frames.zip frames',''])
  (out/'job.slurm').write_text(script)
  for name in ('requests.json','worker.py','job.slurm'):h.copy(cfg,str(out/name),remote+'/'+name)
  job=h.submit(cfg,remote);(out/'remote.json').write_text(json.dumps(dict(job_id=job,directory=remote)));print('CPU timing-line frames '+job,flush=True)
  while True:
   status=h.scheduler_state(cfg,job);print(status,flush=True)
   if status=='COMPLETED':break
   if status in ('FAILED','CANCELLED','TIMEOUT','OUT_OF_MEMORY','NODE_FAIL'):raise RuntimeError(status)
   time.sleep(20)
  h.copy(cfg,remote+'/frames.zip',str(out/'frames.zip'),download=True)
  entries=[];hashes={}
  with zipfile.ZipFile(out/'frames.zip') as z:
   for r in rows:
    info=json.loads(z.read('frames/'+r['key']+'/result.json'));jid=uuid.uuid4().hex[:10];sid=uuid.uuid4().hex;folder=a.data/jid;dest=folder/'research/frames';dest.mkdir(parents=True)
    for image in info['images']:
     file=dest/(str(image['frame'])+'.png');file.write_bytes(z.read('frames/'+r['key']+'/'+str(image['frame'])+'.png'));file.chmod(0o444);hashes[str(file)]=independent.sha(file)
    meta=dict(width=info['width'],height=info['height'],frames=len(info['images']),fps=1,media_kind='inspection_stills',frame_basis='inspection_index_not_native_video_frame',pipeline='independent_label_only')
    design=dict(id=sid,annotator='Timing-line inspection (no labels required)',created=datetime.now(timezone.utc).isoformat(),purpose='timing_line_inspection',unit='inspection_still',frames=info['images'],classes=independent.CLASSES,meta=meta,source=r,predictions_hidden=True,evaluation_eligible=False,rule='Purposeful stills to inspect visible scene markings; not random evaluation frames',used_for_training='unknown')
    state=dict(id=jid,name='Timing lines · '+r['camera']+' · '+str(r['year']),status='ready',research_label_only=True,research_purpose='timing_line_inspection',meta=meta,tracks=[],analysis=dict(calibrated=False),inspection_source=r)
    independent.exclusive(folder/'state.json',state);(folder/'state.json').chmod(0o644);session=folder/'research/independent'/sid;session.mkdir(parents=True);independent.exclusive(session/'design.json',design)
    entries.append(dict(**r,job_id=jid,session_id=sid,images=info['images'],state=state,design=design))
  (out/'timing_frame_index.json').write_text(json.dumps(entries,indent=2));(out/'_SUCCESS').write_text(json.dumps(dict(locations=len({r['site'] for r in entries}),views=len(entries),frames=len(hashes),image_hashes=hashes,code_sha256=independent.sha(__file__),inference=False),indent=2));print(out)
 except Exception as exc:
  (out/'_FAILED').write_text(json.dumps(dict(reason=str(exc))));raise
if __name__=='__main__':main()
