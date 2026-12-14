"""Transport a guarded development-only Slurm array."""
import argparse
import json
from pathlib import Path
import shlex
import subprocess
import sys
import tarfile
import tempfile

from dev_guard import HERE,check,partition,log

sys.path.insert(0,str(HERE.parents[3]))
from cyclescope.service import hipergator as h


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=('submit','status','fetch'))
    args=parser.parse_args()
    cfg=h.settings()
    ledger=HERE/'job.json'
    q=shlex.quote
    if args.action=='submit':
        inputs=[HERE/'development_requests.json',HERE/'development_allowlist.json']
        allowed=partition()
        for video in json.loads(inputs[0].read_text()):
            check(video['video'],allowed)
        head=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
        log('B0_slurm_submit',dict(shards=3,account='xilei.zhao',git_head=head,seed=20261204),inputs)
        remote=h.ssh(cfg,'mktemp -d "$HOME/cyclescope-b0.XXXXXXXX"')
        files=[*inputs,*(HERE/name for name in ('dev_guard.py','recovery_worker.py','slurm_b0.sh')),
               HERE.parents[3]/'cyclescope/service/manual_tracker.py',
               HERE.parent/'round2/extract_pixels.py',HERE.parent/'prepare_experiment.py',
               HERE.parent/'experiment_config.json']
        with tempfile.TemporaryDirectory() as scratch:
            path=Path(scratch)/'input.tar'
            with tarfile.open(path,'w') as tar:
                for f in files:
                    tar.add(f,arcname=f.name)
            h.copy(cfg,path,remote+'/input.tar')
        job=h.ssh(cfg,f'cd {q(remote)} && tar -xf input.tar && '
                  f'sbatch --parsable --export=ALL,B0_PYTHON={q(cfg["python"])},B0_WEIGHTS={q(cfg["weights"])},B0_HEAD={head} slurm_b0.sh').split(';')[0]
        ledger.write_text(json.dumps(dict(job=job,remote=remote),indent=2)+'\n')
        print(job)
        return
    data=json.loads(ledger.read_text())
    j,remote=data['job'],data['remote']
    if args.action=='status':
        print(h.ssh(cfg,f'squeue -j {j} -h -o "%i %T %R"; sacct -j {j} -n -X -P -o JobID,State,ElapsedRaw'))
        return
    names=[f'part_{k}.{ext}' for k in range(3) for ext in ('npz','json')]
    gpu=HERE/'gpu'
    gpu.mkdir(exist_ok=True)
    for name in [*names,'runs.jsonl']:
        h.copy(cfg,remote+'/'+name,gpu/name,download=True)
    stats=h.ssh(cfg,f'sacct -j {j} -n -X -P -o JobID,State,ElapsedRaw,AllocTRES')
    seconds=sum(int(row.split('|')[2]) for row in stats.splitlines() if row and row.split('|')[2].isdigit())
    (HERE/'compute_log.txt').write_text('Job ID | State | Wall seconds | Allocated resources\n'+stats+
                                     f'\nDetector recovery and strip extraction, one GPU per task: {seconds/3600:.4f} allocated GPU-hours.\n'
                                     'Line-strip classifier fit: local CPU.\n')


if __name__=='__main__':
    main()
