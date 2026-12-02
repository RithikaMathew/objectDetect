"""Login-node metadata/Slurm submission only: no video decoding or inference."""
import fcntl
import json
from pathlib import Path
import re
import signal
import subprocess
import sys


def submit_all(payload):
    signal.signal(signal.SIGHUP,signal.SIG_IGN)
    dependencies=[None,None];results=[]
    for index,item in enumerate(payload['jobs']):
        directory=Path(item['remote_directory']);directory.mkdir(parents=True,exist_ok=True)
        source=Path(item['source_path']);video=directory/'video.mp4'
        if not video.exists() and source.is_file():video.symlink_to(source)
        code=directory/'code.zip'
        if not code.exists():code.symlink_to(payload['code_path'])
        with (directory/'submit.lock').open('a') as mutex:
            fcntl.flock(mutex,fcntl.LOCK_EX)
            receipt=directory/'slurm.id';dep=dependencies[index%2]
            if receipt.exists() and receipt.stat().st_size:
                jid=receipt.read_text().strip().split(';')[0]
            else:
                if (directory/'cancel.requested').exists():raise RuntimeError('This job was cancelled; use a new attempt directory')
                script=Path(item['template']).read_text()
                if dep:script=script.replace('set -euo pipefail',f'#SBATCH --dependency=afterany:{dep}\nset -euo pipefail',1)
                (directory/'job.slurm').write_text(script)
                result=subprocess.run(['sbatch','--parsable',str(directory/'job.slurm')],capture_output=True,text=True)
                if result.returncode:raise RuntimeError('Slurm submission failed: '+result.stderr)
                jid=result.stdout.strip().split(';')[0]
                if not re.fullmatch(r'\d+',jid):raise RuntimeError('Invalid submission receipt')
                tmp=receipt.with_suffix('.tmp');tmp.write_text(jid+'\n');tmp.replace(receipt)
            if not re.fullmatch(r'\d+',jid):raise RuntimeError('Invalid saved receipt')
        dependencies[index%2]=jid
        results.append(dict(website_job_id=item['website_job_id'],slurm_job_id=jid,dependency=dep))
    return results


if __name__=='__main__':
    print(json.dumps(submit_all(json.loads(Path(sys.argv[1]).read_text()))),flush=True)
