import json,shlex,subprocess,sys,tarfile,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path[:0]=[str(ROOT),str(HERE.parents[4])]
from dev_guard import load,check,log
from cyclescope.service import hipergator as h
c=h.settings(); q=shlex.quote
ledger=HERE/'job.json'; action=sys.argv[1]
if action=='submit':
 allow,_=load()
 req=HERE/'requests.json'
 for v in json.loads(req.read_text()):
  check(v['video'],allow)
 files=[req,HERE/'worker.py',ROOT/'dev_guard.py',ROOT/'development_allowlist.json',ROOT.parent/'round2/extract_pixels.py',
        ROOT.parent/'prepare_experiment.py',ROOT.parent/'experiment_config.json']
 log('support_submit',dict(seed=20261204,variants=['baseline','lower_confidence','tiled','tracker','earlier_checkpoint']),files)
 remote=h.ssh(c,'mktemp -d "$HOME/cyclescope-support.XXXXXXXX"')
 with tempfile.TemporaryDirectory() as tmp:
  ar=Path(tmp)/'stage.tar'
  with tarfile.open(ar,'w') as tf:
   for f in files: tf.add(f,arcname=f.name)
  h.copy(c,ar,remote+'/stage.tar')
 v2='/orange/xiangyan/rithika/vision/vision3/finetune_runs/rtdetr_v2_overtriggers/weights/best.pt'
 cmd=f'export SUPPORT_SHARDS=3 OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 YOLO_CONFIG_DIR="$PWD/yolo_${{SLURM_ARRAY_TASK_ID}}"; {q(c["python"])} -u worker.py --checkpoint {q(c["weights"])} --v2 {q(v2)}'
 j=h.ssh(c,f'cd {q(remote)} && tar -xf stage.tar && sbatch --parsable --account=xilei.zhao --qos=xilei.zhao '
    '--partition=hpg-b200,hpg-rtx6000,hpg-turin --array=0-2 --gres=gpu:1 --cpus-per-task=3 --mem=16G --time=00:25:00 '
    f'--job-name=cyclescope-support --wrap={q(cmd)}').split(';')[0]
 ledger.write_text(json.dumps(dict(job=j,remote=remote),indent=2)+'\n')
 print(j)
else:
 d=json.loads(ledger.read_text()); j=d['job']; remote=d['remote']
 if action=='status':
  print(h.ssh(c,f'squeue -j {j} -h -o "%i %T %R %M"; sacct -j {j} -n -X -P -o JobID,State,ElapsedRaw'))
 elif action=='fetch':
  for i in range(3): h.copy(c,f'{remote}/part_{i}.json',HERE/f'part_{i}.json',download=True)
  (HERE/'compute_log.txt').write_text(h.ssh(c,f'sacct -j {j} -n -X -P -o JobID,State,ElapsedRaw,AllocTRES')+'\n')
