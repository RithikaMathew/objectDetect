"""Guarded Slurm staging for Gate B0b diagnostics and trajectory crop inference."""
import json,sys,shlex,subprocess,tempfile,tarfile
from pathlib import Path
from dev_guard import HERE,partition,check,log
sys.path.insert(0,str(HERE.parents[3]))
from cyclescope.service import hipergator as h

action,kind=sys.argv[1:3]
cfg=h.settings()
ledger=HERE/f'{kind}_job.json'
q=shlex.quote
if action=='submit':
    request=HERE/('diagnostic_requests.json' if kind=='diag' else 'trajectory_requests.json')
    worker=HERE/('detect_b0b.py' if kind=='diag' else 'pixels_b0b.py')
    for row in json.loads(request.read_text()):
        check(row['video'],partition())
    files=[request,worker,HERE/'dev_guard.py',HERE/'development_allowlist.json',
           HERE.parent/'experiment_config.json',HERE.parent/'prepare_experiment.py',
           HERE.parent/'round2/extract_pixels.py',HERE.parent/'round2/train_pose.py',HERE.parent/'pose_experiment.py']
    head=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
    log('B0b_submit',dict(kind=kind,seed=20261204),files)
    remote=h.ssh(cfg,'mktemp -d "$HOME/cyclescope-b0b.XXXXXXXX"')
    with tempfile.TemporaryDirectory() as scratch:
        p=Path(scratch)/'input.tar'
        with tarfile.open(p,'w') as tar:
            for f in files:
                tar.add(f,arcname=f.name)
        h.copy(cfg,p,remote+'/input.tar')
    command=f'export OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=1 YOLO_CONFIG_DIR="$PWD/yolo_config"; {q(cfg["python"])} -u {worker.name}'
    foldrun=json.loads((HERE.parent/'round2/pose_job.json').read_text())['remote']
    job=h.ssh(cfg,f'cd {q(remote)} && tar -xf input.tar && sbatch --parsable --account=xilei.zhao '
          '--qos=xilei.zhao --partition=hpg-turin,hpg-b200,hpg-rtx6000 --array=0-2 --gres=gpu:1 '
          '--cpus-per-task=4 --mem=12G --time=00:20:00 '
          f'--job-name=cyclescope-b0b-{kind} --export=ALL,B0_WEIGHTS={q(cfg["weights"])},B0_HEAD={head},POSE_DIR={q(foldrun)} '
          f'--wrap={q(command)}').split(';')[0]
    ledger.write_text(json.dumps(dict(job=job,remote=remote),indent=2)+'\n')
    print(job)
else:
    d=json.loads(ledger.read_text())
    job,remote=d['job'],d['remote']
    if action=='status':
        print(h.ssh(cfg,f'squeue -j {job} -h -o "%i %T %R"; sacct -j {job} -X -n -P -o JobID,State,ElapsedRaw'))
    elif action=='fetch':
        for name in [*(f'{kind}_{i}.{e}' for i in range(3) for e in (('json',) if kind=='diag' else ('json','npz'))),'runs.jsonl']:
            h.copy(cfg,remote+'/'+name,HERE/(f'{kind}_remote_runs.jsonl' if name=='runs.jsonl' else name),download=True)
        stats=h.ssh(cfg,f'sacct -j {job} -X -n -P -o JobID,State,ElapsedRaw,AllocTRES')
        with (HERE/'compute_log.txt').open('a') as stream:
            duration=sum(int(r.split('|')[2]) for r in stats.splitlines() if r.split('|')[2].isdigit())
            stream.write(f'\nB0b {kind}, {duration/3600:.4f} allocated GPU-hours\n{stats}\n')
