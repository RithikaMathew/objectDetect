"""Submit and retrieve the read-only playback extraction, without copying clips."""
import argparse
import json
from pathlib import Path
import shlex
import sys
import tarfile
import tempfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[3]))
from cyclescope.service import hipergator as h


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=('submit','status','fetch'))
    args=parser.parse_args()
    cfg=h.settings()
    ledger=HERE/'remote_job.json'
    if args.action=='submit':
        remote=h.ssh(cfg,'mktemp -d "$HOME/cyclescope-pixels.XXXXXXXX"')
        with tempfile.TemporaryDirectory() as scratch:
            path=Path(scratch)/'input.tar'
            with tarfile.open(path,'w') as bundle:
                for name in ('extract_pixels.py','remote_requests.json'):
                    bundle.add(HERE/name,arcname=name)
                for name in ('prepare_experiment.py','experiment_config.json'):
                    bundle.add(HERE.parent/name,arcname=name)
            h.copy(cfg,path,remote+'/input.tar')
        work=' && '.join(['export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1',
            f'{shlex.quote(cfg["python"])} -u extract_pixels.py remote_requests.json remote_pixels',
            'tar -czf output.tar.gz remote_pixels'])
        q=shlex.quote
        cmd=(f'cd {q(remote)} && tar -xf input.tar && '
             'sbatch --parsable --account=xilei.zhao --qos=xilei.zhao --partition=hpg-default,hpg-milan,hpg-turin '
             '--job-name=cyclescope-pixels --cpus-per-task=2 --mem=8G --time=00:15:00 '
             f'--wrap={q(work)}')
        job=h.ssh(cfg,cmd).split(';')[0]
        ledger.write_text(json.dumps(dict(job=job,remote=remote),indent=2)+'\n')
        print('Submitted',job)
        return
    data=json.loads(ledger.read_text())
    job=data['job']
    remote=data['remote']
    if args.action=='status':
        print(h.ssh(cfg,f'squeue -j {job} -h -o "%T %R"; sacct -j {job} -n -X -o State,Elapsed'))
        return
    with tempfile.TemporaryDirectory() as scratch:
        path=Path(scratch)/'output.tar.gz'
        h.copy(cfg,remote+'/output.tar.gz',path,download=True)
        with tarfile.open(path) as bundle:
            bundle.extractall(HERE,filter='data')


if __name__=='__main__':
    main()
