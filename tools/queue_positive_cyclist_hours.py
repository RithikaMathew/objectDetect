"""Queue owner-authorized cyclist-positive source hours directly on HiPerGator.

A saved batch plan and per-directory Slurm receipts make --resume safe. Each input
is independent; afterany dependencies limit concurrency, not scientific eligibility.
"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import shlex
import urllib.request
import uuid
from cyclescope.service import hipergator as hpg
from cyclescope.service.independent import sha

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'cyclescope/data/jobs'
DEFAULT_MANIFEST=ROOT/'reports/positive_cyclist_hours/20261119T043938Z_84455622/manifest.json'


def persist(path,value):
    tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(value,indent=2)+'\n');tmp.replace(path)


def launch(folder,limit=None):
    plan=json.loads((folder/'plan.json').read_text());cfg=plan['config']
    ready=hpg.check(cfg)
    if not ready['connected']:raise RuntimeError(ready['message'])
    if not (folder/'code.zip').exists():hpg.bundle(folder/'code.zip')
    # Freeze the same code snapshot once; resume never replaces a running payload.
    remote_batch=plan['remote_batch'];q=shlex.quote
    hpg.ssh(cfg,f'mkdir -p {q(remote_batch)}')
    if not plan.get('code_uploaded'):
        hpg.copy(cfg,str(folder/'code.zip'),remote_batch+'/code.zip')
        plan['code_uploaded']=True;plan['code_sha256']=sha(folder/'code.zip');persist(folder/'plan.json',plan)
    eligible_jobs=[]
    for item in plan['jobs']:
        if item.get('source_window'):
            from tools.queue_positive_cyclist_quarters import eligibility
            item['eligibility']=eligibility(item.get('site'),detection_only=plan.get('detection_only',False))
            if not item['eligibility']['eligible']:
                item['excluded_by_policy']=True
                continue
        eligible_jobs.append(item)
    persist(folder/'plan.json',plan)
    dependencies=[plan['pilot_slurm_job_id'],None]
    for index,item in enumerate(eligible_jobs):
        if limit is not None and index>=limit:break
        jid=item['website_job_id'];local=DATA/jid;remote=item['remote_directory']
        state=json.loads((local/'state.json').read_text())
        dep=dependencies[index%2]
        if not item.get('slurm_job_id'):
            script=hpg.script(cfg,remote)
            if item.get('source_window'):
                script=script.replace('set -euo pipefail','set -euo pipefail\nmodule load ffmpeg/4.3.1\ncommand -v ffmpeg >/dev/null\ncommand -v ffprobe >/dev/null',1)
            if dep:script=script.replace('set -euo pipefail',f'#SBATCH --dependency=afterany:{dep}\nset -euo pipefail',1)
            (local/'job.slurm').write_text(script)
            (local/'remote-request.json').write_text(json.dumps(dict(session_start=item.get('session_start',item['hour']).replace('T',' '),raw_capture=True,
                clock_source='filename_inferred_not_verified',source_path=item['source_path'],manifest_sha256=plan['manifest_sha256'],
                source_archive='/orange/xiangyan/rithika/vision/MioVision_Data.zip',source_archive_member=item['source_archive_path'],
                **({'source_window':item['source_window'],'legacy_ffmpeg':True} if item.get('source_window') else {}))))
            hpg.ssh(cfg,f'mkdir -p {q(remote)} && if test -r {q(item["source_path"])}; then ln -sfn {q(item["source_path"])} {q(remote+"/video.mp4")}; else test -r /orange/xiangyan/rithika/vision/MioVision_Data.zip; fi && ln -sfn {q(remote_batch+"/code.zip")} {q(remote+"/code.zip")}')
            hpg.copy(cfg,str(local/'job.slurm'),remote+'/job.slurm')
            hpg.copy(cfg,str(local/'remote-request.json'),remote+'/request.json')
            receipt=hpg.submit(cfg,remote)
            item.update(slurm_job_id=receipt,dependency=dep);persist(folder/'plan.json',plan)
            state['remote'].update(prepared=True,job_id=receipt,phase='pending')
            persist(local/'state.json',state)
        dependencies[index%2]=item['slurm_job_id']
        # Website imports and monitors a submitted job; it never resubmits it.
        if not item.get('registered'):
            current=json.load(urllib.request.urlopen(f'http://localhost:8000/api/jobs/{jid}'))
            if current['status']=='failed':
                urllib.request.urlopen(urllib.request.Request(f'http://localhost:8000/api/jobs/{jid}/reprocess',method='POST')).read()
            item['registered']=True;persist(folder/'plan.json',plan)
        print(json.dumps(item),flush=True)
    if not all(x.get('slurm_job_id') and x.get('registered') for x in eligible_jobs):return
    (folder/'_SUBMITTED').write_text(json.dumps(dict(jobs=len(eligible_jobs),slurm_ids=[x['slurm_job_id'] for x in eligible_jobs],excluded_jobs=[x['website_job_id'] for x in plan['jobs'] if x.get('excluded_by_policy')],
        code_sha256=plan['code_sha256'],manifest_sha256=plan['manifest_sha256'],concurrency_limit=2))+'\n')


def create(manifest):
    manifest=Path(manifest).resolve()
    data=json.loads(manifest.read_text());selected=sorted((x for x in data['hours'] if x['selected']),key=lambda x:x['hour'])
    if not selected:raise ValueError('No cyclist-positive hours in manifest')
    site=data['site']
    for row in selected:
        if row['source_status']!='nominal_hour_source_matched' or not row['source_path'].startswith('/orange/xiangyan/rithika/vision/pilot_clips/'):
            raise ValueError('Source not uniquely mapped to pilot archive')
    # Refuse a second batch for a source already registered with the website.
    existing=[]
    for f in DATA.glob('*/state.json'):
        s=json.loads(f.read_text());path=s.get('remote_source',{}).get('path')
        if path in {x['source_path'] for x in selected}:existing.append(s['id'])
    if existing:raise ValueError('Sources already registered; resume the saved batch instead: '+','.join(existing))
    run=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'_'+uuid.uuid4().hex[:8]
    folder=ROOT/'reports/positive_cyclist_hours'/run;folder.mkdir(parents=True,exist_ok=False)
    cfg=hpg.settings();jobs=[]
    for index,row in enumerate(selected,1):
        jid=uuid.uuid4().hex[:10];local=DATA/jid;local.mkdir()
        remote=cfg['remote_root']+'/'+run+'/'+jid
        item=dict(website_job_id=jid,source_path=row['source_path'],source_archive_path=row['source_archive_path'],hour=row['hour'],study_bicycles=row['study_bicycles'],remote_directory=remote)
        jobs.append(item)
        persist(local/'state.json',dict(id=jid,name=f'{site} · {index:02d}/{len(selected):02d} · {row["hour"].replace("T"," ")} · {row["study_bicycles"]} study cyclists',
            status='failed',error='Preparing authorized positive-hour GPU batch submission',progress=0,tracks=[],calibration=None,
            research_raw_capture=True,research_purpose='positive_cyclist_hour',processing_target='hipergator',session_start=row['hour'],
            session_start_source='filename_inferred_not_verified',source_media=None,clip_start_s=0,clip_end_s=None,
            remote_source=dict(path=row['source_path'],manifest=str(manifest.relative_to(ROOT)),manifest_sha256=sha(manifest),
                hour=row['hour'],study_bicycles=row['study_bicycles'],clock_alignment='filename_inferred_not_verified'),
            remote=dict(directory=remote,config=cfg,phase='preparing'),speed_overrides={},speed_audit=[],decisions={},analysis={},meta=None))
    persist(folder/'plan.json',dict(run=run,manifest=str(manifest),manifest_sha256=sha(manifest),config=cfg,remote_batch=cfg['remote_root']+'/'+run,
        site=site,pilot_slurm_job_id=None,concurrency_limit=2,jobs=jobs))
    return folder


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--manifest',type=Path,default=DEFAULT_MANIFEST)
    ap.add_argument('--resume',type=Path);args=ap.parse_args()
    if not hpg.check()['connected']:raise RuntimeError('Reconnect with bash cyclescope/connect_hipergator.sh')
    folder=args.resume or create(args.manifest)
    print('BATCH',folder,flush=True)
    launch(folder)

if __name__=='__main__':main()
