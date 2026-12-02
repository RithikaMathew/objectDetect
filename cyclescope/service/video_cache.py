"""Bounded cache for remote-backed clips. Never evicts uploads or legacy files."""
import json
import os
from pathlib import Path
import shlex
import threading
import time
import uuid

_guard = threading.RLock()
_locks = {}


def status(directory):
    directory = Path(directory)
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


def ensure(directory, state, pinned=None):
    from . import hipergator
    from .independent import sha
    directory = Path(directory); video = directory/'video.mp4'; marker = directory/'video-cache.json'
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
                hipergator.copy(remote.get('config') or hipergator.settings(), remote['directory']+'/video.mp4', str(incoming), download=True)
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


def remote_media(remote):
    from . import hipergator
    cfg = remote.get('config') or hipergator.settings()
    code = ('from cyclescope.service.media import probe; '
            'from cyclescope.service.pixel_interactions import _decoded_times; '
            'from pathlib import Path; import json; '
            'p=Path('+repr(remote['directory']+'/video.mp4')+'); '
            's=p.stat(); m=probe(p); '
            'm["frame_timestamps_s"]=list(_decoded_times(str(p),s.st_size,s.st_mtime_ns)); '
            'print(json.dumps(m))')
    command = 'module load ffmpeg/4.3.1 && cd '+shlex.quote(remote['directory']+'/workspace')+' && '+shlex.quote(cfg['python'])+' -c '+shlex.quote(code)
    return json.loads(hipergator.ssh(cfg, command, timeout=60).splitlines()[-1])
