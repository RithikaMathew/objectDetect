"""Recover missing review evidence with an explicitly authorized CPU-only job."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import time
import uuid
import zipfile
from cyclescope.service import hipergator as h, study
from pipeline.scale_validation.phase_a import write_csv
from tools.prepare_cyclist_clips import WORKER

ROOT=Path(__file__).resolve().parents[1]


def windows(riders, padding=4):
    if padding<=0:raise ValueError('Positive padding required')
    grouped={}
    for rider in riders:
        for sample in rider['samples']:
            if sample['local_media']:continue
            t=sample['review_offset_s']
            grouped.setdefault(rider['source_clip'],[]).append(dict(start=max(0,t-padding),end=t+padding,
                encounter=rider['encounter_id'],offset=t,source=rider['remote_review_video'],site=rider['site']))
    rows=[]
    for key,intervals in sorted(grouped.items()):
        merged=[]
        for item in sorted(intervals,key=lambda r:r['start']):
            if merged and item['start']<=merged[-1]['end']:
                merged[-1]['end']=max(merged[-1]['end'],item['end']);merged[-1]['samples'].append(item)
            else:merged.append(dict(start=item['start'],end=item['end'],samples=[item]))
        for i,interval in enumerate(merged,1):
            points=interval['samples'];ids=sorted({p['encounter'] for p in points})
            rows.append(dict(clip_id=f'{key}_facility_{i:02d}',source_clip=key,site=points[0]['site'],source_video=points[0]['source'],
                start_s=interval['start'],end_s=interval['end'],encounter_ids=ids,
                time_basis='Saved review playback offsets; camera-clock continuity unverified',
                purpose='Local evidence around missing automatic contact samples; no detector inference or facility assignment',
                expected_observations=[dict(encounter_id=eid,start_s=min(p['offset'] for p in points if p['encounter']==eid),
                                             end_s=max(p['offset'] for p in points if p['encounter']==eid)) for eid in ids]))
    return rows


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--submit',action='store_true');a=parser.parse_args()
    audit_folder,inventory=study.audit(ROOT);requests=windows(inventory['riders'])
    if not requests:print('No missing contact samples.');return
    print(json.dumps(dict(requested_windows=len(requests),seconds=sum(r['end_s']-r['start_s'] for r in requests),inference=False)),flush=True)
    if not a.submit:return
    cfg=h.settings();ready=h.check(cfg)
    if not ready['connected']:raise RuntimeError(ready['message'])
    previous,oldrows=study.clip_catalog(ROOT)
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'_'+uuid.uuid4().hex[:8]
    out=previous.parent/stamp;out.mkdir()
    remote='/orange/xiangyan/rithika/vision/vision3/best/test_colonial/exp_results/scale_validation/'+stamp+'_facility_windows'
    (out/'extraction_requests.json').write_text(json.dumps(requests,indent=2)+'\n')
    worker=WORKER+'''
import hashlib
def fingerprint(path):
 h=hashlib.sha256()
 with open(path,'rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
sources={p:fingerprint(p) for p in sorted({r['source_video'] for r in rows})}
hashes={r['clip_id']+'.mp4':fingerprint(Path('clips')/(r['clip_id']+'.mp4')) for r in rows}
Path('_SUCCESS').write_text(json.dumps(dict(source_hashes=sources,hashes=hashes,inference=False)))
'''
    (out/'worker.py').write_text(worker)
    script='\n'.join(['#!/bin/bash','#SBATCH --job-name=facility-windows','#SBATCH --account='+cfg['account'],
        '#SBATCH --qos='+cfg['qos'],'#SBATCH --partition='+cfg['partition'],'#SBATCH --cpus-per-task=4',
        '#SBATCH --mem=4G','#SBATCH --time=00:10:00','#SBATCH --output='+remote+'/slurm.log',
        'set -euo pipefail','module load ffmpeg','cd '+shlex.quote(remote),'/usr/bin/python3 worker.py',
        '/usr/bin/python3 -m zipfile -c clips.zip clips _SUCCESS',''])
    (out/'job.slurm').write_text(script)
    try:
        h.ssh(cfg,'mkdir '+shlex.quote(remote))
        for local,name in [('extraction_requests.json','requests.json'),('worker.py','worker.py'),('job.slurm','job.slurm')]:
            h.copy(cfg,str(out/local),remote+'/'+name)
        job=h.submit(cfg,remote);(out/'remote.json').write_text(json.dumps(dict(job_id=job,directory=remote,cpu_only=True),indent=2)+'\n')
        print('CPU-only extraction job '+job,flush=True)
        while True:
            status=h.scheduler_state(cfg,job);print(status,flush=True)
            if status=='COMPLETED':break
            if status in ('FAILED','CANCELLED','TIMEOUT','OUT_OF_MEMORY','NODE_FAIL'):raise RuntimeError(status)
            time.sleep(10)
        remote_zip_hash=h.ssh(cfg,'sha256sum '+shlex.quote(remote+'/clips.zip')).split()[0]
        h.copy(cfg,remote+'/clips.zip',str(out/'clips.zip'),download=True)
        if study.sha(out/'clips.zip')!=remote_zip_hash:raise ValueError('Downloaded ZIP hash mismatch')
        destination=out/'clips';destination.mkdir()
        hashes={};checks=[]
        with zipfile.ZipFile(out/'clips.zip') as z:
            receipt=json.loads(z.read('_SUCCESS'))
            (out/'extraction_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
            for row in requests:
                name=row['clip_id']+'.mp4';path=destination/name
                with path.open('xb') as f:f.write(z.read('clips/'+name))
                actual=study.sha(path)
                if actual!=receipt['hashes'][name]:raise ValueError('Extracted video hash mismatch')
                duration=float(json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0',
                    '-show_entries','stream=duration','-of','json',str(path)],text=True))['streams'][0]['duration'])
                if abs(duration-(row['end_s']-row['start_s']))>.2:raise ValueError('Unexpected excerpt duration')
                hashes[name]=actual;checks.append(dict(clip_id=row['clip_id'],duration_s=duration))
        oldreceipt=json.loads((previous/'_SUCCESS').read_text())
        for row in oldrows:
            name=row['clip_id']+'.mp4';source=previous/'clips'/name;target=destination/name
            try:os.link(source,target)
            except OSError:shutil.copyfile(source,target)
            hashes[name]=study.sha(target)
            if hashes[name]!=oldreceipt['hashes'][name]:raise ValueError('Preserved excerpt hash mismatch')
        combined=oldrows+requests
        (out/'requests.json').write_text(json.dumps(combined,indent=2)+'\n');write_csv(out/'cyclist_clip_index.csv',combined)
        provenance=json.loads((previous/'provenance.json').read_text())
        provenance.update(source_collection=str(previous),facility_inventory=str(audit_folder),
            cpu_job=job,remote_zip_sha256=remote_zip_hash,code_sha256=study.sha(__file__),inference=False)
        (out/'provenance.json').write_text(json.dumps(provenance,indent=2)+'\n')
        (out/'media_verification.json').write_text(json.dumps(checks,indent=2)+'\n')
        carried={}
        for row in oldrows:
            source=study.protocol_folder(ROOT,previous.name,row['clip_id'])
            for annotation in source.glob('*/*.json'):
                value=json.loads(annotation.read_text())
                if value['source_video_sha256']!=hashes[row['clip_id']+'.mp4']:
                    raise ValueError('Existing annotation source hash mismatch')
                target=study.protocol_folder(ROOT,out.name,row['clip_id'])/annotation.parent.name/annotation.name
                target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(annotation,target)
                carried[str(annotation)]=study.sha(target)
        (out/'annotations_carried_forward.json').write_text(json.dumps(carried,indent=2)+'\n')
        h.copy(cfg,remote+'/slurm.log',str(out/'slurm.log'),download=True)
        (out/'_SUCCESS').write_text(json.dumps(dict(clips=len(combined),hashes=hashes,cpu_job=job,
            added_windows=len(requests),inference=False,extraction_receipt_sha256=study.sha(out/'extraction_receipt.json')),indent=2)+'\n')
        print(out,flush=True)
    except Exception as exc:
        (out/'_FAILED').write_text(json.dumps(dict(reason=str(exc)),indent=2)+'\n');raise


if __name__=='__main__':main()
