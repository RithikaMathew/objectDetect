"""Stage only development crops, submit GPU fine-tuning, and retrieve its outputs."""
import argparse
import json
from pathlib import Path
import shlex
import sys
import tarfile
import tempfile

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[3]))
from cyclescope.service import hipergator as h


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=('submit','status','fetch'))
    args=parser.parse_args()
    cfg=h.settings()
    ledger=HERE/'pose_job.json'
    quote=shlex.quote
    if args.action=='submit':
        rows=[r for r in json.loads((HERE/'physical_marks.json').read_text()) if r['split']=='development']
        ids={r['id'] for r in rows}
        samples=json.loads((HERE/'crop_samples.json').read_text())
        indexes=[i for i,s in enumerate(samples) if s['mark'] in ids]
        remote=h.ssh(cfg,'mktemp -d "$HOME/cyclescope-pose2.XXXXXXXX"')
        with tempfile.TemporaryDirectory() as scratch:
            folder=Path(scratch)
            (folder/'physical_marks.json').write_text(json.dumps(rows))
            (folder/'crop_samples.json').write_text(json.dumps([samples[i] for i in indexes]))
            with np.load(HERE/'crops.npz') as crops:
                np.savez_compressed(folder/'crops.npz',images=crops['images'][indexes])
            with tarfile.open(folder/'input.tar','w') as bundle:
                for filepath in [*(folder/n for n in ('physical_marks.json','crop_samples.json','crops.npz')),
                                 *(HERE/n for n in ('train_pose.py','yolo11n-pose.pt','pose_round2.slurm')),
                                 *(HERE.parent/n for n in ('prepare_experiment.py','pose_experiment.py','experiment_config.json'))]:
                    bundle.add(filepath,arcname=filepath.name)
            h.copy(cfg,folder/'input.tar',remote+'/input.tar')
        job=h.ssh(cfg,f'cd {quote(remote)} && tar -xf input.tar && sbatch --parsable '
            f'--export=ALL,CYCLESCOPE_POSE_PYTHON={quote(cfg["python"])} pose_round2.slurm').split(';')[0]
        ledger.write_text(json.dumps(dict(job=job,remote=remote,development_marks=len(ids),
                                          development_crops=len(indexes)),indent=2)+'\n')
        print('Submitted',job)
        return
    info=json.loads(ledger.read_text())
    job=info['job']
    remote=info['remote']
    if args.action=='status':
        print(h.ssh(cfg,f'squeue -j {job} -h -o "%T %R"; sacct -j {job} -n -X -o State,Elapsed; '
                       f'tail -c 1400 {quote(remote)}/pose2-{job}.log 2>/dev/null || true'))
        return
    for name in ('pose_development.json','pose_final.pt',f'pose2-{job}.log'):
        h.copy(cfg,remote+'/'+name,HERE/name,download=True)


if __name__=='__main__':
    main()
