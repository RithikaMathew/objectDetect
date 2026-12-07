"""Pack the not-yet-started copies of our own curve jobs onto shared GPUs."""
import json,shlex,sys,subprocess
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent),str(HERE.parents[4])]
from dev_guard import log
from cyclescope.service import hipergator as h

q=shlex.quote
cfg=h.settings()
ledger=HERE/'pose_job.json'
data=json.loads(ledger.read_text())
original=data['job']
remote=data['remote']
if data.get('packed_job'):
    raise SystemExit('Packed job already submitted')
# The state filter preserves running and completed jobs.
h.ssh(cfg,f'scancel --state=PENDING {original} 2>/dev/null || true')
rows=h.ssh(cfg,f'sacct -j {original} -X -n -P -o JobID%100,State')
cancelled=[]
for line in rows.splitlines():
    job,state=line.split('|')
    suffix=job.removeprefix(original+'_')
    if not state.startswith('CANCELLED'):
        continue
    for part in suffix.strip('[]').split('%',1)[0].split(','):
        if part.isdigit():
            cancelled.append(int(part))
        elif '-' in part:
            a,b=map(int,part.split('-',1))
            cancelled.extend(range(a,b+1))
if not cancelled:
    raise SystemExit('No individually recorded pending cancellations')
path=HERE/'packed_indices.json'
path.write_text(json.dumps([cancelled[i:i+3] for i in range(0,len(cancelled),3)],indent=2)+'\n')
for file in (path,HERE/'group_pose.sh'):
    h.copy(cfg,file,remote+'/'+file.name)
before=json.loads((HERE.parents[1]/'round2/pose_job.json').read_text())['remote']
after=json.loads((HERE.parent/'pixels_job.json').read_text())['remote']
head=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
job=h.ssh(cfg,f'cd {q(remote)} && sbatch --parsable --array=0-{(len(cancelled)-1)//3}%3 '
             f'--export=ALL,B2_HEAD={head},B2_ORIGINAL={q(before)},B2_RECOVERED={q(after)},B2_PYTHON={q(cfg["python"])} group_pose.sh').split(';')[0]
data['packed_job']=job
data['reissued_tasks']=len(cancelled)
ledger.write_text(json.dumps(data,indent=2)+'\n')
log('B2_pose_pack_pending',dict(seed=20261204,job=job,reissued=len(cancelled),jobs_per_gpu=3),[path,HERE/'group_pose.sh'])
print(job,len(cancelled))
