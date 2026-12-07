"""Slurm development-only feature transport."""
import json,shlex,subprocess,sys,tarfile,tempfile
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path[:0]=[str(ROOT),str(HERE.parents[4])]
from dev_guard import load,check,log
from cyclescope.service import hipergator as h
c=h.settings()
action=sys.argv[1]
ledger=HERE/'job.json'
q=shlex.quote
if action=='submit':
    allow,_=load()
    for v in json.loads((HERE/'requests.json').read_text()):
        check(v['video'],allow)
    remote=h.ssh(c,'mktemp -d "$HOME/cyclescope-gate-c.XXXXXXXX"')
    files=[*(HERE/n for n in ('worker.py','requests.json','design.json')),ROOT/'dev_guard.py',
           ROOT/'development_allowlist.json',ROOT.parent/'prepare_experiment.py',ROOT.parent/'experiment_config.json',
           ROOT.parent/'round2/extract_pixels.py']
    head=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
    log('C_feature_submit',dict(seed=20261204,array=3),files)
    with tempfile.TemporaryDirectory() as tmp:
        archive=Path(tmp)/'stage.tar'
        with tarfile.open(archive,'w') as tar:
            for f in files:
                tar.add(f,arcname=f.name)
        h.copy(c,archive,remote+'/stage.tar')
    command=f'export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1; {q(c["python"])} -u worker.py'
    job=h.ssh(c,f'cd {q(remote)} && tar -xf stage.tar && sbatch --parsable --account=xilei.zhao --qos=xilei.zhao '
         '--partition=hpg-default,hpg-milan,hpg-turin --cpus-per-task=2 --mem=6G --time=00:12:00 --array=0-2 '
         f'--export=ALL,C_HEAD={head} --job-name=cyclescope-c --wrap={q(command)}').split(';')[0]
    ledger.write_text(json.dumps(dict(job=job,remote=remote),indent=2)+'\n')
    print(job)
else:
    data=json.loads(ledger.read_text())
    j,remote=data['job'],data['remote']
    if action=='status':
        print(h.ssh(c,f'squeue -j {j} -h -o "%i %T %R"; sacct -j {j} -n -X -P -o JobID,State,ElapsedRaw'))
    elif action=='fetch':
        h.ssh(c,f'cd {q(remote)} && tar -cf result.tar features_*.npz features_*.json blind_*.json blind_frames runs.jsonl')
        with tempfile.TemporaryDirectory() as tmp:
            archive=Path(tmp)/'result.tar'
            h.copy(c,remote+'/result.tar',archive,download=True)
            with tarfile.open(archive) as tar:
                tar.extractall(HERE,filter='data')
        (HERE/'compute_log.txt').write_text(h.ssh(c,f'sacct -j {j} -n -X -P -o JobID,State,ElapsedRaw,AllocTRES')+'\n')
