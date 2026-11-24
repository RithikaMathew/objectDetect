"""Bounded CPU Slurm audit of the explicitly selected video files."""
import json
from pathlib import Path
import shlex
import time
import zipfile
from cyclescope.service import hipergator as h


def audit(folder,manifest_rows,run_name=None):
    folder=Path(folder);cfg=h.settings()
    remote='/orange/xiangyan/rithika/vision/vision3/best/test_colonial/exp_results/scale_validation/'+(run_name or folder.name)+'_timebase'
    h.ssh(cfg,'mkdir '+shlex.quote(remote))
    worker=Path(__file__).with_name('timebase.py')
    h.copy(cfg,str(worker),remote+'/timebase.py');h.copy(cfg,str(folder/'manifest.csv'),remote+'/manifest.csv')
    script='\n'.join(['#!/bin/bash','#SBATCH --job-name=cyclescope-timebase',
        '#SBATCH --account='+cfg['account'],'#SBATCH --qos='+cfg['qos'],'#SBATCH --partition='+cfg['partition'],
        '#SBATCH --cpus-per-task=4','#SBATCH --mem=16G','#SBATCH --time=00:30:00',
        '#SBATCH --output='+remote+'/slurm.log','set -euo pipefail','module load ffmpeg',
        'cd '+shlex.quote(remote),shlex.quote(cfg['python'])+' timebase.py --manifest manifest.csv --out results --workers 4',''])
    local=folder/'timebase.slurm';local.write_text(script);h.copy(cfg,str(local),remote+'/job.slurm')
    jobid=h.submit(cfg,remote)
    info=dict(job_id=jobid,directory=remote,resources='4 CPUs; 16G; no GPU; 30min maximum',status='submitted')
    (folder/'timebase_remote.json').write_text(json.dumps(info,indent=2)+'\n')
    print('CPU time-base job '+jobid,flush=True)
    failures=0
    while True:
        try:status=h.scheduler_state(cfg,jobid);failures=0
        except RuntimeError:
            failures+=1
            if failures>=12:raise
            time.sleep(5);continue
        print('Time-base '+jobid+': '+status,flush=True)
        if status=='COMPLETED':break
        if status in ('FAILED','CANCELLED','TIMEOUT','OUT_OF_MEMORY','NODE_FAIL'):
            h.copy(cfg,remote+'/slurm.log',str(folder/'timebase_slurm.log'),download=True)
            info['status']=status;(folder/'timebase_remote.json').write_text(json.dumps(info,indent=2)+'\n')
            raise RuntimeError('CPU time-base job '+jobid+' '+status+'; see timebase_slurm.log')
        time.sleep(20)
    h.ssh(cfg,'cd '+shlex.quote(remote)+" && /usr/bin/python3 -m zipfile -c results.zip results")
    h.copy(cfg,remote+'/results.zip',str(folder/'timebase_results.zip'),download=True)
    h.copy(cfg,remote+'/slurm.log',str(folder/'timebase_slurm.log'),download=True)
    target=folder/'timebase_results';target.mkdir()
    with zipfile.ZipFile(folder/'timebase_results.zip') as z:z.extractall(target)
    results={p.stem:json.loads(p.read_text()) for p in target.rglob('*.json')}
    if set(results)!={r['clip_key'] for r in manifest_rows}:raise RuntimeError('Audit did not return every selected clip')
    info.update(status='completed',clips=len(results));(folder/'timebase_remote.json').write_text(json.dumps(info,indent=2)+'\n')
    return results
