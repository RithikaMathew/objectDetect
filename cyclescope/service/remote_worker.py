"""Executed ONLY by the generated Slurm GPU script, inside its allocation."""
import hashlib
import json
import os
import shutil
from pathlib import Path
import sys
import zipfile

# Payload layout has the exact repository module and scientific code snapshot.
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))


def main(directory):
    import torch
    if not os.getenv('SLURM_JOB_ID') or not torch.cuda.is_available():
        raise RuntimeError('A Slurm GPU allocation with working CUDA is required. CPU fallback is disabled.')
    from cyclescope.service import repository
    directory=Path(directory)
    request=json.loads((directory/'request.json').read_text())
    video=directory/'video.mp4'
    if not video.exists() and request.get('source_archive'):
        # Extract only this requested hour inside Slurm, never on the login node.
        member=request['source_archive_member']
        if Path(member).is_absolute() or '..' in Path(member).parts:raise ValueError('Unsafe archive member')
        with zipfile.ZipFile(request['source_archive']) as archive:
            info=archive.getinfo(member)
            if info.is_dir() or info.file_size<=0:raise ValueError('Missing/empty source video')
            tmp=directory/'source.mp4.part'
            with archive.open(info) as source,tmp.open('wb') as dest:shutil.copyfileobj(source,dest)
            if tmp.stat().st_size!=info.file_size:raise ValueError('Incomplete source extraction')
            tmp.replace(video)
    meta,tracks=repository.run(str(directory/'video.mp4'),lambda p:print(f'CycleScope progress {p:.0%}',flush=True),request.get('session_start'),**({'raw_capture':True} if request.get('raw_capture') else {}))
    with (directory/'video.mp4').open('rb') as source:
        digest=hashlib.sha256()
        for block in iter(lambda:source.read(1048576),b''):digest.update(block)
        source_sha256=digest.hexdigest()
    meta.update(input_video_sha256=source_sha256,device='cuda',gpu=torch.cuda.get_device_name(0),slurm_job_id=os.environ['SLURM_JOB_ID'])
    tmp=directory/'result.json.tmp';tmp.write_text(json.dumps(dict(meta=meta,tracks=tracks)));tmp.replace(directory/'result.json')
    with zipfile.ZipFile(directory/'evidence.zip','w',zipfile.ZIP_DEFLATED) as z:
        for p in (directory/'inference').rglob('*'):
            if p.is_file() and p.suffix in ('.json','.jsonl','.csv','.log'):z.write(p,p.relative_to(directory))

    (directory/'_SUCCESS').write_text(json.dumps(dict(slurm_job_id=os.environ['SLURM_JOB_ID'],
        input_video_sha256=source_sha256,tracks=len(tracks),frames=meta.get('frames'),
        worker_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()))+'\n')


if __name__=='__main__':
    try:main(sys.argv[1])
    except Exception as exc:
        (Path(sys.argv[1])/'_FAILED').write_text(json.dumps(dict(reason=str(exc)))+'\n')
        raise
