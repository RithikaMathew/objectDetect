"""Bounded cache for remote-backed clips. Never evicts uploads or legacy files."""
import json
import math
import os
from pathlib import Path
import shlex
import threading
import time
import uuid
from functools import lru_cache

_guard = threading.RLock()
_locks = {}


def status(directory):
    directory = Path(directory)
    if os.getenv('CYCLESCOPE_ORANGE') and not (directory/'video.mp4').is_file():
        directory = Path.home()/'.cache/cyclescope/xiangyan'/directory.name
    marker = directory/'video-cache.json'
    info = json.loads(marker.read_text()) if marker.exists() else {}
    return dict(cached=(directory/'video.mp4').is_file(), pinned=info.get('pinned', False),
                managed=bool(info), limit_gb=float(os.getenv('CYCLESCOPE_VIDEO_CACHE_GB', '8')))


def trim(root, keep):
    """Only completed, hash-verified cache copies inactive for an hour are evictable."""
    limit = int(float(os.getenv('CYCLESCOPE_VIDEO_CACHE_GB', '8'))*1024**3)
    entries = []
    for marker in Path(root).glob('*/video-cache.json'):
        try:
            info = json.loads(marker.read_text()); video = marker.parent/'video.mp4'
            if video.is_file() and not info.get('original'): entries.append((info.get('accessed', 0), video, info, video.stat().st_size))
        except (OSError, ValueError): continue
    total = sum(e[3] for e in entries)
    for accessed, video, info, size in sorted(entries):
        if total <= limit: break
        if video.parent == keep or info.get('pinned') or accessed > time.time()-3600: continue
        video.unlink(missing_ok=True); total -= size


@lru_cache(maxsize=96)
def _verified_clip(path, size, modified, expected):
    from .independent import sha
    return sha(path)==expected


def local_clip(directory,state):
    """Use a pre-existing verified clip without copying or evicting the original."""
    expected=(state.get('meta') or {}).get('input_video_sha256')
    if not expected or state.get('id')!=directory.name:return None
    if os.getenv('CYCLESCOPE_ORANGE'):
        cached=Path.home()/'.cache/cyclescope/xiangyan'/directory.name/'video.mp4'
        if cached.is_file():
            stat=cached.stat()
            if _verified_clip(cached,stat.st_size,stat.st_mtime_ns,expected):return cached
    for root in (Path(os.getenv('CYCLE_DEV_DIR',Path.home()/'cycle-dev-clips')),
                 Path.home()/'cycle-baxter-clips'):
        path=root/(directory.name+'.mp4')
        if path.is_file():
            stat=path.stat()
            if _verified_clip(path,stat.st_size,stat.st_mtime_ns,expected):return path
    return None


def ensure(directory, state, pinned=None):
    from . import hipergator
    from .independent import sha
    directory = Path(directory)
    if not (directory/'video.mp4').is_file() and pinned is None:
        cached=local_clip(directory,state)
        if cached:return cached
    if os.getenv('CYCLESCOPE_ORANGE'):
        if (directory/'video.mp4').is_file():
            return directory/'video.mp4'
        # Keep each workstation's cache separate from the shared originals.
        directory = Path.home()/'.cache/cyclescope/xiangyan'/directory.name
        directory.mkdir(parents=True, exist_ok=True)
    video = directory/'video.mp4'; marker = directory/'video-cache.json'
    with _guard:
        job_lock = _locks.setdefault(str(directory), threading.RLock())
    with job_lock:
        info = json.loads(marker.read_text()) if marker.exists() else {}
        if not video.is_file():
            remote = state.get('remote', {})
            expected = state.get('meta', {}).get('input_video_sha256')
            if not remote.get('directory') or not expected:
                raise RuntimeError('Video is not locally available and has no verified remote copy.')
            incoming = directory/('video-cache-'+uuid.uuid4().hex+'.part')
            try:
                cfg = remote.get('config') or hipergator.settings()
                if os.getenv('CYCLESCOPE_ORANGE'):
                    cfg = hipergator.settings()
                    import re
                    if not re.fullmatch(r'/(orange|blue)/xiangyan/[A-Za-z0-9_./-]+',remote['directory']) or '..' in Path(remote['directory']).parts:
                        raise RuntimeError('Expected a team video path.')
                hipergator.copy(cfg, remote['directory']+'/video.mp4', str(incoming), download=True)
                if sha(incoming) != expected: raise RuntimeError('Remote video hash differs from the inference input.')
                incoming.replace(video)
                info = dict(verified_sha256=expected, pinned=False)
            finally: incoming.unlink(missing_ok=True)
        # Pin existing originals without making them eviction candidates.
        if not info and pinned is not None: info = dict(original=True)
        if info:
            info['accessed'] = time.time()
            if pinned is not None: info['pinned'] = pinned
            temp = marker.with_suffix('.tmp'); temp.write_text(json.dumps(info)); temp.replace(marker)
        trim(directory.parent, directory)
        return video


def review_playback(source):
    """Use a frame-aligned review copy only for the exact source it was checked against."""
    preview=source.with_name('review-playback.mp4')
    receipt=source.with_name('review-playback.json')
    try:
        stat=source.stat()
        expected=json.loads(receipt.read_text())['source_stat']
        if preview.is_file() and expected==[stat.st_size,stat.st_mtime_ns]:
            return preview
    except (OSError,ValueError,KeyError,TypeError):
        pass
    return source


def remote_media(remote):
    from . import hipergator, media
    cfg = hipergator.settings() if os.getenv('CYCLESCOPE_ORANGE') else (remote.get('config') or hipergator.settings())
    playback=remote['directory']+'/video.mp4'

    def probe(args,timeout):
        command='module load ffmpeg/4.3.1 && '+shlex.join(
            ['ffprobe','-v','error','-select_streams','v:0',*args,'-of','json',playback])
        return json.loads(hipergator.ssh(cfg,command,timeout=timeout))

    # Older staged workers may not contain the media helpers. Use the same
    # ffprobe timing fields directly so result imports can stay metadata-only.
    payload=probe(['-show_packets','-show_streams','-show_entries',
        'stream=width,height,duration,codec_name,nb_frames:stream_tags=creation_time:'
        'format=duration:format_tags=creation_time:packet=pts_time'],60)
    result=media.probe_metadata(payload)
    stream=payload['streams'][0]
    times=[]
    try:
        if stream['codec_name'] in ('h264','hevc','mpeg4','av1'):
            packets=payload['packets']
            if int(stream.get('nb_frames',0))==len(packets):
                times=sorted(float(row['pts_time']) for row in packets)
    except (KeyError,ValueError,TypeError):
        pass
    if not times:
        frames=probe(['-show_frames','-show_entries','frame=best_effort_timestamp_time'],180)
        times=[float(row['best_effort_timestamp_time']) for row in frames.get('frames',[])]
    if times and all(math.isfinite(t) for t in times) and all(a<b for a,b in zip(times,times[1:])):
        origin=times[0]
        result['frame_timestamps_s']=[t-origin for t in times]
    return result
