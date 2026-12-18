"""Queue live method inference and keep its results separate from review state."""
from concurrent.futures import ThreadPoolExecutor
from collections import OrderedDict
from functools import lru_cache
import hashlib
import json
import logging
import os
from . import team_paths
from pathlib import Path
import sys
import tempfile
import threading
from time import monotonic, perf_counter

from . import gate_speed, live_speed, speed_methods, speed_registry, video_cache

DEPLOYMENT = speed_methods.RESEARCH/'live_deployment'
REQUIRED = ('infer.py','linear_models.npz','live-resnet18-128.pt')
LEGACY_WORKER_SHA='69aa880f6f9e2b2cb3344be086e2b2d007067b6a38c3aa345db185b4c3b406e2'
# Cache epoch of the current numerical worker. Encoding NumPy scalars as native
# JSON leaves existing successful method results valid. Bump when task semantics change.
WORKER_CACHE_EPOCH = 'recovery-only-v1'
FROZEN_DESIGN = speed_methods.RESEARCH/'round3/b2/final_evaluation_design.json'
_pool=ThreadPoolExecutor(max_workers=1,thread_name_prefix='speed-methods')
_lock=threading.Lock()
_active=set()
_errors={}
_logger=logging.getLogger(__name__)
_BACKGROUND_RETRY_SECONDS=600
_peer_cache=OrderedDict()
_peer_cache_lock=threading.Lock()


@lru_cache(maxsize=32)
def fingerprint_file(path, size, modified):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def _serialized_peers(folder,state):
    state_path=Path(folder)/'state.json'
    try:
        stat=state_path.stat()
        token=(state.get('id'),state.get('edit_version'),state.get('review_revision'),
               stat.st_size,stat.st_mtime_ns)
    except OSError:
        token=(state.get('id'),state.get('edit_version'),state.get('review_revision'),id(state))
    with _peer_cache_lock:
        cached=_peer_cache.get(token)
        if cached is not None:
            _peer_cache.move_to_end(token)
            return cached
        rows=tuple((track['id'],json.dumps((track['id'],track.get('observations')),
                                           sort_keys=True,separators=(',',':')))
                   for track in state.get('tracks',[])
                   if not track.get('deleted') and not track.get('suppressed'))
        _peer_cache[token]=rows
        while len(_peer_cache)>32:
            _peer_cache.popitem(last=False)
        return rows


def _evidence_json(evidence,peer_rows,exclude_track):
    parts=[]
    for key in sorted(evidence):
        if key=='peers':
            value='['+','.join(encoded for track_id,encoded in peer_rows
                                if track_id!=exclude_track)+']'
        else:
            value=json.dumps(evidence[key],sort_keys=True,separators=(',',':'))
        parts.append(json.dumps(key)+':'+value)
    return '{'+','.join(parts)+'}'


def versions():
    design=speed_methods.read(FROZEN_DESIGN)
    checkpoint=(design.get('support_upgrade') or {}).get('checkpoint')
    if not checkpoint:
        return None
    files=[*(DEPLOYMENT/name for name in REQUIRED),FROZEN_DESIGN,
           *(Path(__file__).with_name(name+'.py') for name in ('speed_recovery','recovery_images','recovery_motion')),
            DEPLOYMENT/'infer.py', DEPLOYMENT/'recover.py', Path(__file__),
           speed_methods.RESEARCH/'round2/pose_final.pt',
            speed_methods.RESEARCH/'round3/support/frozen_supplement.py',
            speed_methods.RESEARCH/'round3/support/worker.py',
           speed_methods.RESEARCH/'speed_method_comparison/design.json',
           speed_methods.ROOT/checkpoint, speed_registry.PATH,
           Path(live_speed.__file__), speed_methods.ROOT/'cyclescope/service/atomic_speed.py']
    if not all(path.is_file() for path in files):
        return None
    # The shared registry lives on Orange. Keep its logical key stable across mounts.
    return {('cyclescope/config/speed_methodologies.json' if p==speed_registry.PATH else str(p.relative_to(speed_methods.ROOT))):(WORKER_CACHE_EPOCH if p==Path(__file__) else
            fingerprint_file(p,p.stat().st_size,p.stat().st_mtime_ns)) for p in files}


def clock_identity(folder):
    try:
        cache=(folder/'interaction_frame_times.json').stat()
        return (cache.st_size,cache.st_mtime_ns)
    except FileNotFoundError:
        return None


def key_and_path(folder,state,track,gate,artifacts,*,legacy=False):
    gate=gate_speed.pairs(gate)[0]
    identity={key:track.get(key) for key in ('id','source','boxes','keys','observations')}
    if not legacy:
        if track.get('tracking_boxes'):identity['tracking_boxes']=track['tracking_boxes']
        identity['manual_display_frames']=track.get('manual_display_frames', [])
        identity['display_path']=live_speed.display_path(state,track)
        identity['display_gap']=track.get('display_gap_proposal')
        identity['assisted_path']=((state.get('analysis') or {}).get('assisted_paths') or {}).get(str(track['id'])) or track.get('assisted_path')
    peers=_serialized_peers(folder,state)
    meta=state['meta']
    file=folder/'video.mp4'
    local=file.stat() if file.is_file() else None
    video_id=meta.get('input_video_sha256') or ((local.st_size,local.st_mtime_ns) if local else None)
    evidence=dict(video=video_id,identity=identity,gate=gate,artifacts=artifacts,peers=peers,
                  camera=state.get('camera_view_name'),fps=meta.get('fps'))
    if not legacy:
        evidence['clock']=meta.get('frame_timestamps_s') or clock_identity(folder)
    encoded=_evidence_json(evidence,peers,track['id'])
    key=hashlib.sha256(encoded.encode()).hexdigest()
    return key,folder/'speed-method-cache'/f'{track["id"]}-{key}.json'


def cached_direction(folder,state,track,gate,artifacts):
    """Recover only unchanged, explicitly stored results from the previous worker."""
    if live_speed.corrected(track):
        return {}
    old={key:value for key,value in artifacts.items()
         if key not in ('cyclescope/config/speed_methodologies.json',
                        str(Path(live_speed.__file__).relative_to(speed_methods.ROOT)))}
    old[str((DEPLOYMENT/'infer.py').relative_to(speed_methods.ROOT))]=LEGACY_WORKER_SHA
    _,path=key_and_path(folder,state,track,gate,old,legacy=True)
    if not path.is_file():
        return {}
    data=json.loads(path.read_text())
    if data.get('artifacts')!=old:
        return {}
    return {line:{**hit,'reused_legacy_direction':True} for line,hit in data['methods'].get('frozen',{}).items()}


def can_run(state,track,gate):
    return (not state.get('research_label_only') and track.get('cls')=='cyclist' and not track.get('deleted') and not track.get('suppressed')
            and speed_methods.partition(state['id'])!='test'
            and not speed_methods.manual_first(state)
            and bool(gate and len(gate.get('lines',[]))==2))


def compatible_image_hits(folder,state,track,gate,current):
    """Read earlier pixel models only if the full prior evidence signature matches.
    New edits change keys or boxes and therefore cannot inherit stale proposals.
    """
    meta=state['meta']
    if not meta.get('input_video_sha256'):return {}
    identity={k:track.get(k) for k in ('id','source','boxes','keys','observations')}
    peers=_serialized_peers(folder,state)
    for path in sorted((folder/'speed-method-cache').glob(f"{track['id']}-*.json")):
        try:
            data=json.loads(path.read_bytes())
            versions=data['artifacts']
            if 'recovery_evidence' in data:continue
            if any(versions.get(k)!=value for k,value in current.items() if not k.startswith('cyclescope/service/')):continue
            evidence=dict(video=meta['input_video_sha256'],identity=identity,gate=gate_speed.pairs(gate)[0],
                artifacts=versions,peers=peers,camera=state.get('camera_view_name'),fps=meta.get('fps'),
                clock=meta.get('frame_timestamps_s') or clock_identity(folder))
            key=hashlib.sha256(_evidence_json(evidence,peers,track['id']).encode()).hexdigest()
            if path.stem==f"{track['id']}-{key}":
                return {k:data['methods'][k] for k in ('ridge','logistic','resnet18','line_strip','pose')}
        except (KeyError,ValueError,OSError):
            continue
    return {}


def inspect(folder,state,track,gate):
    if not can_run(state,track,gate):
        if speed_methods.partition(state['id'])=='test':
            reason='This is a reserved holdout video. The Speed tab shows its recorded research results.'
        elif speed_methods.manual_first(state):
            reason='Automatic methods are withheld during the manual-first protocol.'
        elif not gate or len(gate.get('lines',[]))!=2:
            reason='Save both timing lines for this camera to generate automatic crossing points.'
        else:
            reason='Live crossing methods are available for active cyclist tracks.'
        return {'status':'unavailable','reason':reason},None
    artifacts=versions()
    if artifacts is None:
        return {'status':'unavailable','reason':'The live model files are not available on this server.'},None
    key,path=key_and_path(folder,state,track,gate,artifacts)
    if path.is_file():
        data=json.loads(path.read_text())
        return {'status':'ready'},data
    cached=cached_direction(folder,state,track,gate,artifacts)
    previous={'methods':{'direction_shift':cached}} if cached else None
    if not (folder/'video.mp4').is_file() and not video_cache.local_clip(folder,state):
        images=compatible_image_hits(folder,state,track,gate,artifacts)
        if images:
            previous={'methods':images,'cached_images':True}
    with _lock:
        if key in _active:
            return {'status':'running'},previous
        error=_errors.get(key)
    return ({'status':'failed','reason':error[1]} if error else {'status':'available'}),previous


def enqueue(folder,state,track,gate,executor=None,*,background=False):
    if not can_run(state,track,gate):
        raise ValueError('Live inference is unavailable for this rider or video.')
    artifacts=versions()
    if artifacts is None:
        raise ValueError('The live model files are not available on this server.')
    key,path=key_and_path(folder,state,track,gate,artifacts)
    with _lock:
        if path.is_file():
            return {'status':'ready'}
        if background:
            if _active:
                return {'status':'busy'}
            failure=_errors.get(key)
            if failure and monotonic()-failure[0]<_BACKGROUND_RETRY_SECONDS:
                return {'status':'failed','reason':failure[1]}
        if key not in _active:
            _active.add(key)
            _errors.pop(key,None)
            (executor or _pool).submit(_run,key,path,folder,state,track,gate,artifacts)
    return {'status':'running'}


def prefill(data,stop,*,idle_interval=20):
    """Attempt every active cyclist with saved timing lines, one rider at a time."""
    from . import gate_speed, library

    data=Path(data)
    gate_path=team_paths.config(speed_methods.ROOT,'timing_gates.json')
    completed={}
    while not stop.is_set():
        artifacts=versions()
        if artifacts is None:
            stop.wait(idle_interval)
            continue
        try:
            gate_version=gate_path.stat().st_mtime_ns
        except FileNotFoundError:
            gate_version=None
        # Do not repeatedly try off-machine media when the SSH master is down.
        import subprocess
        from . import hipergator
        cfg=hipergator.settings()
        connected=subprocess.run(['ssh','-o',f'ControlPath={hipergator.CONTROL}','-O','check',
                                  f"{cfg['user']}@{cfg['host']}"],capture_output=True).returncode==0
        for path in sorted(data.glob('*/state.json')):
            if stop.is_set():
                return
            try:
                if not connected and not (path.parent/'video.mp4').is_file():
                    continue
                if speed_methods.partition(path.parent.name)=='test':
                    continue
                stat=path.stat()
                version=(stat.st_mtime_ns,stat.st_size,gate_version,artifacts)
                if completed.get(path)==version:
                    continue
                if library.header_status(path) not in (None,'ready'):
                    continue
                state=json.loads(path.read_text())
                if state.get('status')!='ready' or state.get('research_label_only') or speed_methods.manual_first(state):
                    completed[path]=version
                    continue
                gate=gate_speed.config(speed_methods.ROOT,state)
                if not gate or len(gate.get('lines',[]))!=2:
                    completed[path]=version
                    continue
                retry_needed=False
                targets=((track,pair) for track in state.get('tracks',[]) for pair in gate_speed.pairs(gate))
                for track,pair in targets:
                    if not can_run(state,track,pair):
                        continue
                    while True:
                        if stop.is_set():
                            return
                        # An edit may change which rider and gate this job should use.
                        current=path.stat()
                        if (current.st_mtime_ns,current.st_size)!=version[:2]:
                            break
                        status=enqueue(path.parent,state,track,pair,background=True)['status']
                        if status not in ('busy','running'):
                            retry_needed=retry_needed or status=='failed'
                            break
                        stop.wait(1)
                    if (current.st_mtime_ns,current.st_size)!=version[:2]:
                        break
                else:
                    if not retry_needed:
                        completed[path]=version
            except (OSError,ValueError,KeyError,TypeError) as exc:
                _logger.warning('Could not queue speed methods for %s: %s',path.parent.name,exc)
        stop.wait(idle_interval)


def _run(key,path,folder,state,track,gate,artifacts):
    progress_path=path.with_name(f'{track["id"]}-{key}.progress.jsonl')
    def report(event):
        row=dict(video=state['id'],track=track['id'],**event)
        with progress_path.open('a') as stream:
            stream.write(json.dumps(row,separators=(',',':'))+'\n')
    try:
        progress_path.parent.mkdir(exist_ok=True)
        progress_path.write_text('')
        started=perf_counter()
        report(dict(stage='video_cache',status='started'))
        media=video_cache.ensure(folder,state)
        report(dict(stage='video_cache',status='complete',elapsed_s=perf_counter()-started))
        path.parent.mkdir(exist_ok=True)
        if not can_run(state,track,gate):
            raise ValueError('This track is not eligible for live recovery.')
        meta=state['meta']
        deployment=str(DEPLOYMENT)
        if deployment not in sys.path:
            sys.path.insert(0,deployment)
        import infer
        progress_path=path.with_name(f'{track["id"]}-{key}.progress.jsonl')
        def progress(event):
            with progress_path.open('a') as stream:
                stream.write(json.dumps(dict(video=state['id'],track=track['id'],**event),separators=(',',':'))+'\n')
        report(dict(stage='live_methods',status='started'))
        from . import speed_recovery
        inference=speed_recovery.infer_current(infer,state,track,gate,media,
            speed_methods.playback_pts(meta,folder),progress)
        output=inference['methods']
        evidence=inference['recovery_evidence']
        recovered_boxes=inference.get('recovered_boxes',{})
        details={}
        for method,hits in output.items():
            elapsed,mph,clock=speed_methods.pair_clock(list(hits.values()),meta,gate.get('distance_feet'))
            reasons=[hit['review_reason'] for hit in hits.values() if hit.get('review_reason')]
            if mph is None:
                reasons.append('No usable two-crossing speed' if method!='ridge' else 'No usable pair from a compatible Direction Shift prior and rider crops')
            box_sources=[]
            if track.get('keys'):
                box_sources.append('manual correction boxes present')
            if method=='track_based' and live_speed.corrected(track):
                box_sources.append('human-assisted path including available inferred boxes')
            if recovered_boxes.get(str(track['id'])):
                box_sources.append('shared supplemental detections present')
            details[method]=dict(mph=mph,elapsed_s=elapsed,clock=clock,
                reliability='abstained' if mph is None else 'supported' if not reasons else 'review',
                reasons=reasons,box_source=('original detections only' if method=='original_box'
                                            else ' + '.join(box_sources) if box_sources
                                            else 'observed track boxes'))
        from numpy import generic

        def encode_scalar(value):
            if isinstance(value,generic):
                return value.item()
            raise TypeError(f'Cannot store crossing result of type {type(value).__name__}')

        with tempfile.NamedTemporaryFile(mode='w',dir=path.parent,delete=False) as stream:
            json.dump({'methods':output,'details':details,'artifacts':artifacts,'recovery_evidence':evidence,
                       'recovered_boxes':recovered_boxes,'timings':inference.get('timings',{})},stream,allow_nan=False,default=encode_scalar)
        Path(stream.name).replace(path)
        report(dict(stage='live_methods',status='complete',
                    methods={name:len(hits) for name,hits in output.items()}))
    except Exception as exc:
        with _lock:
            _errors[key]=(monotonic(),str(exc))
        _logger.exception('Speed methods failed for %s cyclist %s',state['id'],track['id'])
        report(dict(stage='live_methods',status='failed',error=str(exc)))
    finally:
        with _lock:
            _active.discard(key)
