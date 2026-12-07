"""Queue live method inference and keep its results separate from review state."""
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading

from . import live_speed, speed_methods, speed_registry, video_cache

DEPLOYMENT = speed_methods.RESEARCH/'live_deployment'
REQUIRED = ('infer.py','linear_models.npz','live-resnet18-128.pt')
LEGACY_WORKER_SHA='69aa880f6f9e2b2cb3344be086e2b2d007067b6a38c3aa345db185b4c3b406e2'
FROZEN_DESIGN = speed_methods.RESEARCH/'round3/b2/final_evaluation_design.json'
_pool=ThreadPoolExecutor(max_workers=1,thread_name_prefix='speed-methods')
_lock=threading.Lock()
_active=set()
_errors={}


@lru_cache(maxsize=32)
def fingerprint_file(path, size, modified):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def versions():
    design=speed_methods.read(FROZEN_DESIGN)
    checkpoint=(design.get('support_upgrade') or {}).get('checkpoint')
    if not checkpoint:
        return None
    files=[*(DEPLOYMENT/name for name in REQUIRED),FROZEN_DESIGN,
            DEPLOYMENT/'infer.py', DEPLOYMENT/'recover.py', Path(__file__),
           speed_methods.RESEARCH/'round2/pose_final.pt',
            speed_methods.RESEARCH/'round3/support/frozen_supplement.py',
            speed_methods.RESEARCH/'round3/support/worker.py',
           speed_methods.RESEARCH/'speed_method_comparison/design.json',
           speed_methods.ROOT/checkpoint, speed_registry.PATH,
           Path(live_speed.__file__), speed_methods.ROOT/'cyclescope/service/atomic_speed.py']
    if not all(path.is_file() for path in files):
        return None
    return {str(p.relative_to(speed_methods.ROOT)):fingerprint_file(p,p.stat().st_size,p.stat().st_mtime_ns) for p in files}


def clock_identity(folder):
    try:
        cache=(folder/'interaction_frame_times.json').stat()
        return (cache.st_size,cache.st_mtime_ns)
    except FileNotFoundError:
        return None


def key_and_path(folder,state,track,gate,artifacts,*,legacy=False):
    identity={key:track.get(key) for key in ('id','source','boxes','keys','observations')}
    peers=[(t['id'],t.get('observations')) for t in state['tracks']
           if t['id']!=track['id'] and not t.get('deleted') and not t.get('suppressed')]
    meta=state['meta']
    file=folder/'video.mp4'
    local=file.stat() if file.is_file() else None
    video_id=meta.get('input_video_sha256') or ((local.st_size,local.st_mtime_ns) if local else None)
    evidence=dict(video=video_id,identity=identity,gate=gate,artifacts=artifacts,peers=peers,
                  camera=state.get('camera_view_name'),fps=meta.get('fps'))
    if not legacy:
        evidence['clock']=meta.get('frame_timestamps_s') or clock_identity(folder)
    key=hashlib.sha256(json.dumps(evidence,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    return key,folder/'speed-method-cache'/f'{track["id"]}-{key}.json'


def cached_direction(folder,state,track,gate,artifacts):
    """Recover only unchanged, explicitly stored results from the previous worker."""
    old={key:value for key,value in artifacts.items()
         if key not in (str(speed_registry.PATH.relative_to(speed_methods.ROOT)),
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
    return (track.get('cls')=='cyclist' and not track.get('deleted') and not track.get('suppressed')
            and speed_methods.partition(state['id'])!='test'
            and not speed_methods.manual_first(state)
            and bool(gate and len(gate.get('lines',[]))==2))


def inspect(folder,state,track,gate):
    if not can_run(state,track,gate):
        if speed_methods.partition(state['id'])=='test':
            reason='This is a reserved holdout video. The Speed tab shows its recorded research results.'
        elif speed_methods.manual_first(state):
            reason='Baxter automatic methods are withheld during the manual-first protocol.'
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
    with _lock:
        if key in _active:
            return {'status':'running'},previous
        error=_errors.get(key)
    return ({'status':'failed','reason':error} if error else {'status':'available'}),previous


def enqueue(folder,state,track,gate,executor=None):
    if not can_run(state,track,gate):
        raise ValueError('Live inference is unavailable for this rider or video.')
    artifacts=versions()
    if artifacts is None:
        raise ValueError('The live model files are not available on this server.')
    key,path=key_and_path(folder,state,track,gate,artifacts)
    with _lock:
        if path.is_file():
            return {'status':'ready'}
        if key not in _active:
            _active.add(key)
            _errors.pop(key,None)
            (executor or _pool).submit(_run,key,path,folder,state,track,gate,artifacts)
    return {'status':'running'}


def _run(key,path,folder,state,track,gate,artifacts):
    try:
        media=video_cache.ensure(folder,state)
        path.parent.mkdir(exist_ok=True)
        meta={k:state['meta'][k] for k in ('fps','frames','width','height')}
        def model_track(t):
            return {k:v for k,v in t.items() if k in ('id','source','boxes','keys','observations')}
        peers=[model_track(t) for t in state['tracks'] if not t.get('deleted') and not t.get('suppressed')]
        from . import atomic_speed
        archived={}
        if speed_methods.partition(state['id'])=='development':
            key_id=str(track['id'])
            archived=dict(atomic_speed.recorded().get((state['id'],key_id),{}))
            checkpoint=speed_methods.read(speed_methods.RESEARCH/'speed_review_checkpoint/development_website_predictions.json')
            prior=checkpoint.get('videos',{}).get(state['id'],{}).get(key_id,{})
            archived.update(direction_shift=prior.get('frozen',{}),original_box=prior.get('original_box',{}))
        old_direction=cached_direction(folder,state,track,gate,artifacts)
        if len(archived.get('direction_shift',{}))<2 and len(old_direction)==2:
            archived['direction_shift']=old_direction
        task=dict(saved={method:hits for method,hits in archived.items() if len(hits)==2},id=state['id'],protected=not can_run(state,track,gate),track=model_track(track),
                  other_tracks=peers,video=str(media),meta=meta,gate=gate,
                  times=speed_methods.playback_pts(state['meta'],folder),site=state.get('camera_view_name') or state.get('name',''))
        with tempfile.TemporaryDirectory(dir=path.parent) as temp:
            source=Path(temp)/'input.json'
            dest=Path(temp)/'output.json'
            source.write_text(json.dumps(task,separators=(',',':')))
            command=[sys.executable,str(DEPLOYMENT/'infer.py'),str(source),str(dest)]
            result=subprocess.run(command,capture_output=True,text=True,timeout=900,cwd=speed_methods.ROOT,
                                  env={**os.environ,'OMP_NUM_THREADS':'2','OPENBLAS_NUM_THREADS':'1'})
            if result.returncode:
                raise RuntimeError(result.stderr[-1600:] or 'Inference exited before producing results.')
            inference=json.loads(dest.read_text())
            output=inference.get('methods',inference)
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
                if recovered_boxes.get(str(track['id'])):
                    box_sources.append('shared supplemental detections present')
                details[method]=dict(mph=mph,elapsed_s=elapsed,clock=clock,
                    reliability='abstained' if mph is None else 'supported' if not reasons else 'review',
                    reasons=reasons,box_source=('original detections only' if method=='original_box'
                                                else ' + '.join(box_sources) if box_sources
                                                else 'observed track boxes'))
            dest.write_text(json.dumps({'methods':output,'details':details,'artifacts':artifacts,
                                        'recovered_boxes':recovered_boxes},allow_nan=False))
            dest.replace(path)
    except (OSError,ValueError,RuntimeError,subprocess.SubprocessError) as exc:
        with _lock:
            _errors[key]=str(exc)
    finally:
        with _lock:
            _active.discard(key)
