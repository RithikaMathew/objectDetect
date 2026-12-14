"""Executed ONLY by the generated Slurm GPU script, inside its allocation."""
import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path
import sys
import zipfile

# Payload layout has the exact repository module and scientific code snapshot.
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))


def extract_parts(directory, request, video, selected):
    """Join only the available portions of a quarter spanning a camera restart."""
    from cyclescope.service import media
    parts = request['source_window']['parts']
    if len(parts) != 2 or parts[0]['member'] != request['source_archive_member']:
        raise ValueError('Invalid split interval')
    member = parts[1]['member']
    if Path(member).is_absolute() or '..' in Path(member).parts:
        raise ValueError('Unsafe continuation path')
    second = directory/'continuation.mp4'
    try:
        with zipfile.ZipFile(request['source_archive']) as archive:
            with archive.open(member) as source, second.open('wb') as dest:
                shutil.copyfileobj(source,dest)
        args = ['ffmpeg','-v','error','-y']
        seconds = 0
        for source, part in zip((video,second),parts):
            start,end = media.clip_range(media.probe(source)['duration_s'],part['start_s'],part['end_s'])
            seconds += end-start
            args.extend(['-ss',str(start),'-t',str(end-start),'-i',str(source)])
        if seconds > 900.1:
            raise ValueError('Split selection exceeds one quarter')
        args.extend(['-filter_complex','[0:v]setpts=PTS-STARTPTS[a];[1:v]setpts=PTS-STARTPTS[b];[a][b]concat=n=2:v=1:a=0[v]',
                     '-map','[v]','-an',*(['-vsync','0'] if request.get('legacy_ffmpeg') else ['-fps_mode','passthrough']),'-c:v','libx264','-crf','18','-pix_fmt','yuv420p',
                     '-movflags','+faststart',str(selected)])
        subprocess.run(args,check=True,capture_output=True)
        return seconds, media.sha256(second)
    finally:
        second.unlink(missing_ok=True)


def prepare_video(directory,request):
    """Extract/trim only inside the allocated Slurm worker; never alter the source."""
    from cyclescope.service import media
    directory=Path(directory);video=directory/'video.mp4'
    window=request.get('source_window')
    receipt=directory/'source-window.json'
    if window and receipt.exists() and video.exists():
        saved=json.loads(receipt.read_text())
        digest=media.sha256(video)
        if saved.get('window')!=window:raise ValueError('Source window changed after preparation; use a new job')
        if saved.get('clip_sha256')==digest:return saved
        if saved.get('source_sha256')!=digest:raise ValueError('Prepared video differs from its source-window receipt')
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
    if not window:return None
    info=media.probe(video)
    requested_start,requested_end=float(window['start_s']),float(window['end_s'])
    start,end=media.clip_range(info['duration_s'],requested_start,min(requested_end,info['duration_s']))
    truncated=max(0.,requested_end-end)
    if truncated and not window.get('parts'):print(f'Source ends {truncated:.3f}s before the requested interval; retaining available frames and marking incomplete coverage.',flush=True)
    source_digest=media.sha256(video)
    selected=directory/'selected.mp4'
    continuation_digest=None
    try:
        if window.get('parts'):
            available,continuation_digest=extract_parts(directory,request,video,selected)
            truncated=max(0.,requested_end-requested_start-available)
        else:
            available=end-start
            media.extract(video,selected,start,end,legacy_ffmpeg=bool(request.get('legacy_ffmpeg')))
    except subprocess.CalledProcessError as exc:
        raise RuntimeError('Video trim failed: '+str(exc.stderr)[-4000:]) from exc
    selected_info=media.probe(selected)
    if abs(selected_info['duration_s']-available)>0.5:raise ValueError('Selected video duration does not match requested window')
    saved=dict(window=window,selected_start_s=start,selected_end_s=end,truncated_end_s=truncated,source_sha256=source_digest,source_duration_s=info['duration_s'],clip_duration_s=selected_info['duration_s'],clip_sha256=media.sha256(selected))
    if continuation_digest:
        saved.update(continuation_sha256=continuation_digest,available_s=available,
                     selected_end_s=window['parts'][0]['end_s'],coverage_gap_s=truncated)
    # Receipt precedes replacement: retries verify the selected content hash before
    # skipping work, including a crash between these two atomic replacements.
    tmp=receipt.with_suffix('.tmp');tmp.write_text(json.dumps(saved,indent=2));tmp.replace(receipt)
    selected.replace(video)  # replaces the job symlink, never its canonical target
    return saved


def main(directory):
    import torch
    if not os.getenv('SLURM_JOB_ID') or not torch.cuda.is_available():
        raise RuntimeError('A Slurm GPU allocation with working CUDA is required. CPU fallback is disabled.')
    from cyclescope.service import repository
    directory=Path(directory)
    request=json.loads((directory/'request.json').read_text())
    window_receipt=prepare_video(directory,request)
    meta,tracks=repository.run(str(directory/'video.mp4'),lambda p:print(f'CycleScope progress {p:.0%}',flush=True),request.get('session_start'),**({'raw_capture':True} if request.get('raw_capture') else {}))
    with (directory/'video.mp4').open('rb') as source:
        digest=hashlib.sha256()
        for block in iter(lambda:source.read(1048576),b''):digest.update(block)
        source_sha256=digest.hexdigest()
    if window_receipt:meta['source_window']=window_receipt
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
