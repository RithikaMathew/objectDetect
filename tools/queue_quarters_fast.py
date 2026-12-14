"""Stage small metadata once and submit two durable Slurm dependency chains."""
import json
from pathlib import Path
import shlex
import urllib.request
import zipfile
from tools import queue_positive_cyclist_hours as hourly
from tools.queue_positive_cyclist_quarters import eligibility


def launch(folder):
    folder=Path(folder);plan=json.loads((folder/'plan.json').read_text());cfg=plan['config'];q=shlex.quote
    for item in plan['jobs']:
        check=eligibility(item['site'],detection_only=plan.get('detection_only',False))
        if not check['eligible']:raise ValueError('Submission blocked: '+json.dumps(check))
        item['eligibility']=check
    ready=hourly.hpg.check(cfg)
    if not ready['connected']:raise RuntimeError(ready['message'])
    remote=plan['remote_batch'];hourly.hpg.ssh(cfg,'mkdir -p '+q(remote))
    if not (folder/'code.zip').exists():hourly.hpg.bundle(folder/'code.zip')
    if not plan.get('code_uploaded'):
        hourly.hpg.copy(cfg,str(folder/'code.zip'),remote+'/code.zip');plan['code_uploaded']=True;plan['code_sha256']=hourly.sha(folder/'code.zip');hourly.persist(folder/'plan.json',plan)
    packet=folder/'submission-packet.zip'
    if not packet.exists():
        items=[]
        with zipfile.ZipFile(packet,'w',zipfile.ZIP_DEFLATED) as archive:
            for item in plan['jobs']:
                jid=item['website_job_id'];local=hourly.DATA/jid;directory=item['remote_directory']
                request=dict(session_start=item['interval_start'].replace('T',' '),raw_capture=True,
                    clock_source=item.get('clock_alignment','filename_inferred_not_verified'),source_path=item['source_path'],manifest_sha256=plan['manifest_sha256'],
                    source_archive='/orange/xiangyan/rithika/vision/MioVision_Data.zip',source_archive_member=item['source_archive_path'],
                    source_window=item['source_window'],legacy_ffmpeg=True)
                hourly.persist(local/'remote-request.json',request)
                script=hourly.hpg.script(cfg,directory).replace('set -euo pipefail','set -euo pipefail\nmodule load ffmpeg/4.3.1\ncommand -v ffmpeg >/dev/null\ncommand -v ffprobe >/dev/null',1)
                (local/'job.slurm.template').write_text(script)
                archive.writestr(jid+'/request.json',json.dumps(request));archive.writestr(jid+'/job.slurm.template',script)
                items.append(dict(website_job_id=jid,remote_directory=directory,source_path=item['source_path'],template=directory+'/job.slurm.template'))
            archive.writestr('submission-payload.json',json.dumps(dict(code_path=remote+'/code.zip',jobs=items)))
            archive.write(Path(__file__).with_name('submit_quarter_metadata.py'),'submit_quarter_metadata.py')
    hourly.hpg.copy(cfg,str(packet),remote+'/submission-packet.zip')
    plan['submission_packet_sha256']=hourly.sha(packet);hourly.persist(folder/'plan.json',plan)
    hourly.hpg.ssh(cfg,'cd '+q(remote)+' && '+q(cfg['python'])+' -m zipfile -e submission-packet.zip .')
    raw=hourly.hpg.ssh(cfg,'cd '+q(remote)+' && '+q(cfg['python'])+' submit_quarter_metadata.py submission-payload.json',timeout=180)
    receipts=json.loads(raw);lookup={r['website_job_id']:r for r in receipts}
    if set(lookup)!={j['website_job_id']for j in plan['jobs']}:raise RuntimeError('Incomplete receipt set; resume to recover remote receipts')
    for item in plan['jobs']:item.update(lookup[item['website_job_id']])
    hourly.persist(folder/'plan.json',plan)
    for item in plan['jobs']:
        jid=item['website_job_id'];file=hourly.DATA/jid/'state.json';state=json.loads(file.read_text())
        if not item.get('registered'):
            if state['status'] not in ('ready','processing','queued'):
                state['remote'].update(prepared=True,job_id=item['slurm_job_id'],phase='pending');hourly.persist(file,state)
                urllib.request.urlopen(urllib.request.Request(f'http://localhost:8000/api/jobs/{jid}/reprocess',method='POST')).read()
            item['registered']=True;hourly.persist(folder/'plan.json',plan)
        print(json.dumps(dict(site=item['site'],id=jid,slurm_job_id=item['slurm_job_id'])),flush=True)
    plan['prepared_only']=False;hourly.persist(folder/'plan.json',plan)
    hourly.persist(folder/'_SUBMITTED',dict(jobs=len(plan['jobs']),slurm_ids=[j['slurm_job_id']for j in plan['jobs']],code_sha256=plan['code_sha256'],submission_packet_sha256=plan['submission_packet_sha256'],concurrency_limit=2))
