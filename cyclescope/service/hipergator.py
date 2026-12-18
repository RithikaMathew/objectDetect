"""SSH/Slurm transport. GPU work runs in a Slurm allocation, never on a login node."""
from . import execution
from .independent import sha
import json
import os
from pathlib import Path, PurePosixPath
import re
import shlex
import subprocess
import time
import uuid
import zipfile

ROOT = Path(__file__).resolve().parents[2]
DEFAULTS = dict(host='hpg.rc.ufl.edu', user='rmathew1',
    remote_root='/orange/xiangyan/rithika/vision/cyclescope_jobs',
    python='/orange/xiangyan/rithika/vision/yolo_env/bin/python',
    weights='/orange/xiangyan/rithika/vision/vision3/runs/detect/finetune_runs/rtdetr_v3/weights/best.pt',
    account='xiangyan', qos='xiangyan', partition='hpg-turin', time='02:00:00', memory='32G', cpus=4)
CONTROL = str(Path.home()/'.ssh/cyclescope-%C')


def settings():
    path = Path(os.getenv('CYCLESCOPE_HPG_CONFIG', str(ROOT/'cyclescope/hipergator.local.json')))
    cfg = {**DEFAULTS, **(json.loads(path.read_text()) if path.exists() else {})}
    for key in ('host','user','account','qos','partition','memory'):
        if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*',str(cfg[key])):
            raise ValueError(f'Invalid HiPerGator setting: {key}')
    for key in ('remote_root','python','weights'):
        if not re.fullmatch(r'/[A-Za-z0-9_./-]+',cfg[key]) or '..' in PurePosixPath(cfg[key]).parts:
            raise ValueError(f'{key} must be an absolute path without spaces or shell characters')
    if not re.fullmatch(r'\d{1,3}:\d{2}:\d{2}',cfg['time']): raise ValueError('Invalid Slurm time')
    cfg['cpus'] = int(cfg['cpus'])
    if not 1 <= cfg['cpus'] <= 32: raise ValueError('cpus must be 1–32')
    return cfg


def ssh_options():
    return ['-o','BatchMode=yes','-o','ConnectTimeout=10','-o','ServerAliveInterval=15',
            '-o','ServerAliveCountMax=2','-o',f'ControlPath={CONTROL}','-o','ControlMaster=no']


def call(args, timeout=60):
    result = execution.run(args,capture_output=True,text=True,timeout=timeout)
    if result.returncode:
        raise RuntimeError((result.stderr or result.stdout or 'SSH command failed')[-2000:].strip())
    return result.stdout.strip()


def ssh(cfg, command, timeout=60):
    return call(['ssh',*ssh_options(),f"{cfg['user']}@{cfg['host']}",command],timeout)


def copy(cfg, source, destination, download=False):
    remote = f"{cfg['user']}@{cfg['host']}:"
    return call(['scp',*ssh_options(),str(remote+source if download else source),
                 str(destination if download else remote+destination)],timeout=1800)


def check(cfg=None):
    cfg=cfg or settings()
    try:
        # Does not initialize Torch/CUDA or perform inference on the login node.
        command = ' && '.join(['command -v sbatch >/dev/null', 'command -v squeue >/dev/null',
            'command -v sacct >/dev/null', f'test -x {shlex.quote(cfg["python"])}',
            f'test -r {shlex.quote(cfg["weights"])}'])
        ssh(cfg, command)
        return dict(connected=True,message='SSH and Slurm tools ready; Python and weights exist. CUDA/dependencies are checked inside the GPU job.',host=cfg['host'])
    except (RuntimeError,subprocess.TimeoutExpired,OSError) as exc:
        return dict(connected=False,message='Run bash cyclescope/connect_hipergator.sh in your Mac terminal and complete UF login/Duo. '+str(exc),host=cfg['host'])


def bundle(path):
    # Ship the complete service module dependency set; repository imports evolve.
    # Source code only: no job data, local config, SSH material or weights.
    files=sorted((ROOT/'cyclescope/service').glob('*.py'))
    files += [p for p in (ROOT/'vision3/best/test_colonial/code').iterdir() if p.suffix in ('.py','.sh')]
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
        for p in files:z.write(p,p.relative_to(ROOT))


def script(cfg, remote):
    q=shlex.quote
    return '\n'.join(['#!/bin/bash',f'#SBATCH --job-name=cyclescope',
        f'#SBATCH --account={cfg["account"]}',f'#SBATCH --qos={cfg["qos"]}',
        f'#SBATCH --partition={cfg["partition"]}', '#SBATCH --gpus=1',
        f'#SBATCH --cpus-per-task={cfg["cpus"]}',f'#SBATCH --mem={cfg["memory"]}',
        f'#SBATCH --time={cfg["time"]}',f'#SBATCH --output={remote}/slurm.log',
        'set -euo pipefail',f'cd {q(remote)}','export PYTHONUNBUFFERED=1',
        f'export DETECTOR_WEIGHTS={q(cfg["weights"])}',f'export PIPELINE_PYTHON={q(cfg["python"])}',
        f'{q(cfg["python"])} -m zipfile -e code.zip workspace',
        f'{q(cfg["python"])} workspace/cyclescope/service/remote_worker.py "$PWD"',''])


def scheduler_state(cfg, jobid):
    if not re.fullmatch(r'\d+',str(jobid)):raise ValueError('Invalid Slurm job ID')
    try:state=ssh(cfg,f'squeue -h -j {jobid} -o %T')
    except RuntimeError:state=''  # completed jobs can already have left squeue
    if state:return state.splitlines()[0].strip().upper()
    rows=ssh(cfg,f'sacct -n -X -j {jobid} --format=JobIDRaw,State --parsable2')
    for row in rows.splitlines():
        fields=row.split('|')
        if fields[0].strip()==str(jobid):return fields[1].strip().split()[0].rstrip('+').upper()
    raise RuntimeError('Job not yet visible in Slurm accounting; retaining its submission ID')


def submit(cfg, remote):
    # Remote receipt + lock make a retry safe if the SSH response was interrupted.
    command=(f'cd {shlex.quote(remote)} && '
      "bash -c 'trap \"\" HUP; exec 9>submit.lock; flock -x 9; "
      "if test -s slurm.id; then cat slurm.id; else "
      "if test -e cancel.requested; then echo Cancelled >&2; exit 70; fi; sbatch --parsable job.slurm > slurm.id.tmp && mv slurm.id.tmp slurm.id && cat slurm.id; fi'")
    receipt=ssh(cfg,command).split(';')[0].strip()
    if not re.fullmatch(r'\d+',receipt):raise RuntimeError('Unexpected Slurm submission receipt: '+receipt)
    return receipt


def run(video, clock, state, persist, wait=time.sleep):
    """Durable remote identity in state; disconnects never start duplicate GPU jobs."""
    cfg=state.get('remote',{}).get('config') or settings()
    local=Path(video).parent
    remote_info=state.setdefault('remote',{})
    if not remote_info.get('directory'):
        remote_info.update(directory=cfg['remote_root']+'/'+uuid.uuid4().hex,config=cfg,phase='transferring')
        persist()
    remote=remote_info['directory']
    if not remote_info.get('prepared'):
        ready=check(cfg)
        if not ready['connected']:raise RuntimeError(ready['message'])
        ssh(cfg,f'mkdir -p {shlex.quote(remote)}')
        bundle(local/'remote-code.zip')
        source=state.get('remote_source')
        if source:
            source_path=source['path']
            allowed='/orange/xiangyan/rithika/vision/pilot_clips/'
            if not source_path.startswith(allowed) or '..' in PurePosixPath(source_path).parts:
                raise ValueError('Remote source must be an existing pilot_clips archive file')
            ssh(cfg,f'if test -r {shlex.quote(source_path)}; then ln -sfn {shlex.quote(source_path)} {shlex.quote(remote+"/video.mp4")}; else test -r /orange/xiangyan/rithika/vision/MioVision_Data.zip; fi')
        (local/'remote-request.json').write_text(json.dumps(dict(session_start=clock,raw_capture=bool(state.get("research_raw_capture")),
            **(dict(source_archive="/orange/xiangyan/rithika/vision/MioVision_Data.zip",source_archive_member=source["path"].split("/pilot_clips/",1)[1]) if source else {}),
            **(dict(source_window=source['source_window'],legacy_ffmpeg=True) if source and source.get('source_window') else {}))))
        slurm=script(cfg,remote)
        if source and source.get('source_window'):
            slurm=slurm.replace('set -euo pipefail','set -euo pipefail\nmodule load ffmpeg/4.3.1',1)
        (local/'job.slurm').write_text(slurm)
        for source,name in ([] if state.get('remote_source') else [(Path(video),'video.mp4')])+[(local/'remote-code.zip','code.zip'),
                            (local/'remote-request.json','request.json'),(local/'job.slurm','job.slurm')]:
            copy(cfg,str(source),remote+'/'+name)
        remote_info['prepared']=True
        persist()
    if not remote_info.get('job_id'):
        remote_info['phase']='submitting';persist()
        try:remote_info['job_id']=submit(cfg,remote)
        except Exception as exc:
            remote_info['phase']='submission_interrupted';persist()
            raise RuntimeError('Submission response interrupted. Retry this upload to recover its saved Slurm receipt; no CPU fallback. '+str(exc))
        persist()
    misses=0
    while True:
        try:
            status=scheduler_state(cfg,remote_info['job_id'])
            remote_info.update(phase=status.lower(),last_contact=time.time());remote_info.pop('connection_error',None)
            persist();misses=0
            if status=='COMPLETED':break
            if status in ('FAILED','CANCELLED','TIMEOUT','OUT_OF_MEMORY','NODE_FAIL','BOOT_FAIL','DEADLINE','PREEMPTED','REVOKED'):
                try:copy(cfg,remote+'/slurm.log',str(local/'hipergator-slurm.log'),download=True)
                except Exception:pass
                detail=(local/'hipergator-slurm.log').read_text()[-2000:] if (local/'hipergator-slurm.log').exists() else ''
                raise RemoteJobFailed(f'HiPerGator job {remote_info["job_id"]}: {status}. Remote files retained at {remote}. '+detail)
        except RemoteJobFailed:raise
        except (RuntimeError,subprocess.TimeoutExpired,OSError) as exc:
            misses+=1;remote_info.update(phase='reconnecting',connection_error=str(exc));persist()
            if misses>=120:raise RuntimeError('SSH unavailable for an hour. Remote job retained; retry to reconnect without resubmitting.')
        if wait(30):raise RemotePaused()
    remote_info['phase']='downloading';persist()
    copy(cfg,remote+'/result.json',str(local/'remote-result.json'),download=True)
    copy(cfg,remote+'/evidence.zip',str(local/'remote-evidence.zip'),download=True)
    result=json.loads((local/'remote-result.json').read_text())
    if result.get('meta',{}).get('device')!='cuda':raise RuntimeError('Remote result did not confirm CUDA execution')
    if os.getenv('CYCLESCOPE_ORANGE') and str(result['meta'].get('slurm_job_id'))!=str(remote_info['job_id']):
        raise RuntimeError('GPU receipt mismatch. Results not imported.')
    expected=result.get('meta',{}).get('input_video_sha256')
    if os.getenv('CYCLESCOPE_ORANGE') and not state.get('remote_source') and (not expected or sha(video)!=expected):
        raise RuntimeError('GPU result video identity mismatch. Results not imported.')
    if state.get('remote_source'):
        if Path(video).is_file() and expected and sha(video) != expected:
            # A prior full-hour/source selection is not the new inference input.
            Path(video).rename(local/('before_remote_source_'+uuid.uuid4().hex+'.mp4'))
            (local/'video-cache.json').unlink(missing_ok=True)
        # Results remain local; review video is fetched lazily and hash verified.
        from .video_cache import remote_media
        try:
            state['source_media'] = remote_media(remote_info)
        except (RuntimeError, OSError, ValueError, subprocess.TimeoutExpired):
            # A metadata transport problem must not discard completed GPU output.
            from .video_cache import ensure
            from . import media
            state['source_media'] = media.probe(ensure(local, {**state, 'meta': result['meta']}))
        timestamps = state['source_media'].pop('frame_timestamps_s', [])
        if timestamps:
            result['meta']['frame_timestamps_s'] = timestamps
        else:
            # Preserve timestamp-dependent calculations when remote probing fails.
            from .video_cache import ensure
            ensure(local, {**state, 'meta': result['meta']})
    remote_info['phase']='completed';persist()
    return result['meta'],result['tracks']


class RemoteJobFailed(RuntimeError):pass


class RemotePaused(Exception):pass


def cancel(remote):
    """Serialize with submission, including a lost SSH submission response."""
    if not remote.get('directory'):return
    directory=shlex.quote(remote['directory'])
    inner=('exec 9>submit.lock; flock -x 9; touch cancel.requested; '
        'if test -s slurm.id; then read -r receipt < slurm.id; id=${receipt%%;*}; '
        'if ! [[ $id =~ ^[0-9]+$ ]]; then exit 2; fi; scancel "$id"; fi')
    ssh(remote['config'],f'if test -d {directory}; then cd {directory} && bash -c {shlex.quote(inner)}; fi')
