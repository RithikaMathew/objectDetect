"""Stage, monitor or fetch the guarded pose learning-curve array."""
import json,sys,shlex,subprocess,tempfile,tarfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent),str(HERE.parents[4])]
from dev_guard import load,check,log
from cyclescope.service import hipergator as h
cfg=h.settings()
q=shlex.quote
ledger=HERE/'pose_job.json'
action=sys.argv[1]
if action=='submit':
    allow,marks=load()
    for unit in json.loads((HERE/'plan.json').read_text()):
        for v in unit['train']:
            check(v,allow)
    before=json.loads((HERE.parents[1]/'round2/pose_job.json').read_text())['remote']
    after=json.loads((HERE.parent/'pixels_job.json').read_text())['remote']
    # Use the development-only request manifest for trajectory line geometry.
    fit=json.loads((HERE.parent/'trajectory_shift.json').read_text())
    for req in json.loads((HERE.parent/'trajectory_requests.json').read_text()):
        check(req['video'],allow)
        for item in req['tasks']:
            fit[str(item['mark'])]['physical_line_geometry']=item['line']
    (HERE/'trajectory_shift.json').write_text(json.dumps(fit))
    remote=h.ssh(cfg,'mktemp -d "$HOME/cyclescope-b2.XXXXXXXX"')
    paths=[*(HERE/n for n in ('design.json','plan.json','development_folds.json','trajectory_shift.json','pose_curve.py','slurm_curve.sh')),
           HERE.parent/'dev_guard.py',HERE.parents[1]/'prepare_experiment.py',HERE.parents[1]/'experiment_config.json',
           HERE.parents[1]/'pose_experiment.py',HERE.parents[1]/'round2/train_pose.py']
    head=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
    log('B2_pose_submit',dict(seed=20261204,array='0-68%12'),paths)
    with tempfile.TemporaryDirectory() as tmp:
        archive=Path(tmp)/'input.tar'
        with tarfile.open(archive,'w') as tar:
            for path in paths:
                tar.add(path,arcname=path.name)
        h.copy(cfg,archive,remote+'/input.tar')
    job=h.ssh(cfg,f'cd {q(remote)} && tar -xf input.tar && sbatch --parsable '
         f'--export=ALL,B2_HEAD={head},B2_ORIGINAL={q(before)},B2_RECOVERED={q(after)},B2_PYTHON={q(cfg["python"])} slurm_curve.sh').split(';')[0]
    ledger.write_text(json.dumps(dict(job=job,remote=remote),indent=2)+'\n')
    print(job)
else:
    info=json.loads(ledger.read_text())
    job,remote=info['job'],info['remote']
    accounts=','.join(info[k] for k in ('job','packed_job') if k in info)
    if action=='status':
        print(h.ssh(cfg,f'cd {q(remote)} && find pose_results -name "*.json" 2>/dev/null | wc -l; '
                        f'sacct -j {accounts} -X -n -P -o State | sort | uniq -c'))
    elif action=='fetch':
        h.ssh(cfg,f'cd {q(remote)} && tar -czf curve_results.tar.gz pose_results runs.jsonl')
        with tempfile.TemporaryDirectory() as tmp:
            archive=Path(tmp)/'curve.tar.gz'
            h.copy(cfg,remote+'/curve_results.tar.gz',archive,download=True)
            with tarfile.open(archive) as tar:
                tar.extractall(HERE,filter='data')
        rows=h.ssh(cfg,f'sacct -j {accounts} -X -n -P -o JobID,State,ElapsedRaw,AllocTRES')
        (HERE/'pose_compute_log.txt').write_text(rows+'\n')
