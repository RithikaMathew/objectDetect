"""Stage development-only media and GPU learning-curve Slurm arrays."""
import json,shlex,subprocess,sys,tarfile,tempfile
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path[:0]=[str(ROOT),str(HERE.parents[4])]
from dev_guard import load,check,log,sha
from cyclescope.service import hipergator as h
cfg=h.settings(); q=shlex.quote
action=sys.argv[1]
ledger=HERE/'jobs.json'
if action=='media':
    allow,_=load()
    requests=HERE/'requests.json'
    for v in json.loads(requests.read_text()):
        check(v['video'],allow)
    checkpoint=HERE/'resnet18-f37072fd.pth'
    if sha(checkpoint)!='f37072fd47e89c5e827621c5baffa7500819f7896bbacec160b1a16c560e07ec':
        raise ValueError('ImageNet checkpoint hash mismatch')
    remote=h.ssh(cfg,'mktemp -d "$HOME/cyclescope-cnn.XXXXXXXX"')
    paths=[requests,checkpoint,ROOT/'dev_guard.py',ROOT.parent/'prepare_experiment.py',
           ROOT.parent/'experiment_config.json',ROOT.parent/'round2/extract_pixels.py',
           *(HERE/k for k in ('media.py','labels.json','development_folds.json','design.json','plan.json','blocks.json'))]
    head=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
    log('CNN_media_submit',dict(seed=20261204,holdout_used=False,shards=3),paths)
    with tempfile.TemporaryDirectory() as temp:
        path=Path(temp)/'cnn.tar'
        with tarfile.open(path,'w') as arc:
            for f in paths:
                arc.add(f,arcname=f.name)
        h.copy(cfg,path,remote+'/cnn.tar')
    cmd=f'export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 CNN_HEAD={head}; {q(cfg["python"])} -u media.py'
    job=h.ssh(cfg,f'cd {q(remote)} && tar -xf cnn.tar && sbatch --parsable --account=xilei.zhao --qos=xilei.zhao '
              '--partition=hpg-default,hpg-milan,hpg-turin --cpus-per-task=2 --mem=8G --time=00:15:00 --array=0-2 '
              f'--job-name=cyclescope-cnn-media --wrap={q(cmd)}').split(';')[0]
    ledger.write_text(json.dumps(dict(remote=remote,media=job,git_head=head),indent=2)+'\n')
    print(job)
else:
    d=json.loads(ledger.read_text()); remote=d['remote']
    if action=='train':
        assert 'train' not in d
        for name in ('train.py','probability.py'):
            h.copy(cfg,HERE/name,remote+'/'+name)
        log('CNN_training_submit',dict(seed=20261204,holdout_used=False,blocks=len(json.loads((HERE/'blocks.json').read_text()))),
            [HERE/n for n in ('train.py','probability.py','design.json','plan.json','blocks.json')])
        cmd=f'export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 CNN_HEAD={d["git_head"]}; {q(cfg["python"])} -u train.py'
        job=h.ssh(cfg,f'cd {q(remote)} && sbatch --parsable --account=xilei.zhao --qos=xilei.zhao '
             '--partition=hpg-b200,hpg-rtx6000,hpg-turin --gres=gpu:1 --cpus-per-task=3 --mem=16G --time=00:25:00 '
             f'--array=0-25%3 --dependency=afterok:{d["media"]} --job-name=cyclescope-cnn --wrap={q(cmd)}').split(';')[0]
        d['train']=job
        ledger.write_text(json.dumps(d,indent=2)+'\n')
        print(job)
    elif action=='status':
        ids=','.join(d[k] for k in ('media','train') if k in d)
        print(h.ssh(cfg,f'cd {q(remote)} && find outputs -name "*.json" 2>/dev/null | wc -l; '
               f'sacct -j {ids} -n -X -P -o JobID,State,ElapsedRaw; squeue -j {ids} -h -o "%i %T %R %M"'))
    elif action=='fetch':
        h.ssh(cfg,f'cd {q(remote)} && tar -czf outputs.tar.gz outputs run_records')
        with tempfile.TemporaryDirectory() as tmp:
            bundle=Path(tmp)/'outputs.tar.gz'
            h.copy(cfg,remote+'/outputs.tar.gz',bundle,download=True)
            with tarfile.open(bundle) as tar:
                tar.extractall(HERE,filter='data')
        stats=h.ssh(cfg,f'sacct -j {d["media"]},{d["train"]} -n -X -P -o JobID,State,ElapsedRaw,AllocTRES')
        seconds=sum(int(r.split('|')[2]) for r in stats.splitlines() if '|COMPLETED|' in r and 'gres/gpu=1' in r)
        (HERE/'compute_log.txt').write_text(stats+f'\nAllocated GPU hours: {seconds/3600:.3f}\n')
