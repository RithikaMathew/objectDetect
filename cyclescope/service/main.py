"""CycleScope API.  Run:  python -m uvicorn cyclescope.service.main:app --reload --port 8000"""
import csv
import io
import json
import os
import shutil
import subprocess
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Annotated, Literal, Optional

from fastapi import BackgroundTasks, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, PlainTextResponse
from pydantic import BaseModel, Field

from . import video_cache
from . import interaction_settings
from . import repository, media, hipergator, execution, independent, review, library, gate_speed, timing_setup, manual_tracker, quality, help as project_help

DATA = Path(os.getenv("DATA_DIR", str(Path(__file__).resolve().parents[1] / "data/jobs")))
SHARED = os.getenv('CYCLESCOPE_ORANGE')
if SHARED:
    from . import shared_storage
    DATA = shared_storage.workspace(SHARED)
else:
    DATA.mkdir(parents=True, exist_ok=True)
lock = threading.Lock()
write_lock = threading.RLock()
shutdown = threading.Event()
WORKERS = max(1, min(4, int(os.getenv("PROCESSING_WORKERS", "2"))))
workers = ThreadPoolExecutor(max_workers=WORKERS, thread_name_prefix="cyclescope")
RESULT_IMPORT_WORKERS = max(1, min(6, int(os.getenv("RESULT_IMPORT_WORKERS", "6"))))
result_import_workers = ThreadPoolExecutor(max_workers=RESULT_IMPORT_WORKERS, thread_name_prefix="cyclescope-import")

def enqueue(jid, *, result_import=False):
    control=execution.register(jid)
    pool=result_import_workers if result_import else workers
    future=pool.submit(process, jid)
    control.future=future
    future.add_done_callback(lambda f:control.done.set())
    return future

app = FastAPI(title="CycleScope")
from .access import install as install_access
install_access(app)
if SHARED:
    shared_storage.protect(app, SHARED)
app.add_middleware(CORSMiddleware, allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:5173").split(","),
                   allow_methods=["*"], allow_headers=["*"])

from .study_routes import router as study_router
app.include_router(study_router(repository.ROOT, DATA.parent/'research-frames'))
from .projective_view import router as projective_router
app.include_router(projective_router)


# ---------- storage (one folder + state.json per job; swap for a DB in production) ----------
def jdir(jid: str) -> Path:
    if not jid.isalnum() or len(jid) != 10:
        raise HTTPException(404, "Job not found")
    d = DATA / jid
    if not d.is_dir():
        raise HTTPException(404, "Job not found")
    return d


def load(jid: str) -> dict:
    raw = (jdir(jid) / "state.json").read_bytes()
    state = json.loads(raw)
    for track in state.get('tracks',[]):
        if 'speed_contacts' in track:
            track['speed_contacts']={k:v for k,v in track['speed_contacts'].items() if k in ('0_crossing','1_crossing')}
    from . import camera_regions
    state = camera_regions.apply(repository.ROOT,state)
    return shared_storage.loaded(state, raw) if SHARED else state


def save(jid: str, state: dict):
    with write_lock:
        if getattr(execution.local,'control',None) and execution.local.control.stop.is_set():
            state['status']='cancelling'
        p = DATA / jid / "state.json"
        if SHARED:
            if not hasattr(state, "revision") and state.get("status")=="queued" and state.get("id")==jid:
                state["submitted_by"]=hipergator.settings()["user"]
                shared_storage.initialize(p,state)
            else:
                shared_storage.store(p, state)
            library.remember(p,state)
            return
        tmp = p.with_suffix(".tmp")
        tmp.write_text(json.dumps(state))
        tmp.replace(p)
        library.remember(p,state)


def refresh(jid: str, state: dict, invalidate_review=True) -> dict:
    """Recompute speeds + near misses from the (possibly corrected) tracks, then persist."""
    from . import invalid_marks, speed_methods, speed_warnings
    if invalidate_review:state.pop("review_completion",None)
    state["review_revision"]=uuid.uuid4().hex
    state["edit_version"]=int(state.get("edit_version",0))+1
    state["analysis"] = repository.analyze(state)
    state.pop("analysis_pending_interactions",None)
    save(jid, state)
    # Inherited camera lines belong in every review response, without pinning them on disk.
    pending=bool(invalid_marks.unresolved(state))
    gate=gate_speed.config(repository.ROOT,state)
    tracks=[invalid_marks.filtered_track(jid,t) for t in state['tracks']]
    return {**state, "timing_gate": gate,
            "tracks":[{**t,'speed_review_warnings':speed_warnings.for_track(state,t,gate)}
                      if t.get('speed_contacts') or str(t['id']) in state.get('speed_overrides',{}) else t for t in tracks],
            "invalid_mark_review_pending":pending,
            "speed_manual_first":speed_methods.manual_first(state),
            "analysis":speed_methods.mask_automatic(state,state['analysis']),
            "review_completion":None if pending else state.get('review_completion')}


def get_track(state: dict, tid: int) -> dict:
    for t in state["tracks"]:
        if t["id"] == tid:
            return t
    raise HTTPException(404, "Track not found")


# ---------- background processing ----------
def process(jid: str):
    control=execution.register(jid)
    with execution.scope(control):
        try:
            execution.checkpoint()
            if not (DATA/jid/'state.json').exists():return
            _process(jid)
        except execution.Cancelled:
            pass


def _process(jid: str):
    from . import repository as pipeline
    d = DATA / jid
    s = load(jid)
    if SHARED and s.get('remote',{}).get('job_id'):
        remote=s['remote']
        cfg=hipergator.settings()
        if (remote.get('config')!=cfg or not str(remote['job_id']).isdigit()
                or not remote.get('prepared') or Path(remote.get('directory','')).parent!=Path(cfg['remote_root'])):
            raise HTTPException(409,'Cannot verify submitted job identity.')
    if SHARED and (s.get('status')!='queued' or s.get('submitted_by')!=hipergator.settings()['user'] or s.get('tracks')):
        return
    try:
        s["status"] = "processing"
        save(jid, s)
        raw, out = d / "upload", d / "video.mp4"
        remote_source=s.get('remote_source') if s.get('processing_target')=='hipergator' else None
        resumed_archive_job=bool(remote_source and s.get('remote',{}).get('job_id'))
        if remote_source:
            # The registered source already exists on HiPerGator. Slurm reads it
            # directly; download its original video only with completed results.
            info=None;start=0;end=None
        else:
            info = s.get('source_media') or media.probe(raw)
            start,end = media.clip_range(info['duration_s'],s.get('clip_start_s',0),s.get('clip_end_s'))
            if SHARED and s.get('remote',{}).get('job_id'):
                if not out.is_file():raise RuntimeError('The original GPU input is missing.')
            else:
                media.extract(raw,out,start,end)
        clip_clock = None
        if s.get('session_start'):
            clip_clock=(datetime.fromisoformat(s['session_start'])+timedelta(seconds=start)).strftime('%Y-%m-%d %H:%M:%S')
        last = [0.0]

        def progress(p):
            if p - last[0] >= 0.02:
                last[0] = p
                s["progress"] = round(p, 3)
                save(jid, s)

        clipped = not remote_source and (start>0 or end<info['duration_s']-.01)
        if s.get('processing_target') == 'hipergator':
            # Transfer the selected clip only, including full-file selections.
            meta, tracks = hipergator.run(str(out), clip_clock, s, lambda: save(jid,s), wait=lambda seconds:execution.wait(seconds,shutdown))
        else:
            meta, tracks = pipeline.run(str(out if clipped else raw), progress, clip_clock, **({'raw_capture':True} if s.get('research_raw_capture') else {}))
        execution.checkpoint()
        if remote_source:
            info=s.get('source_media') or media.probe(out);end=info['duration_s']
            s.update(source_media=info,clip_start_s=0,clip_end_s=end)
        meta.update(source_offset_s=start, selected_duration_s=end-start, source_duration_s=info['duration_s'],
                    clip_camera_clock=clip_clock, clock_source=s.get('session_start_source','reviewer_supplied') if clip_clock else 'unknown')
        s.update(meta=meta, tracks=tracks, status="ready", progress=1.0)
        s["raw_snapshot"] = independent.snapshot(d,s)
        if resumed_archive_job:
            # Import counts, speeds and tracks now. The Interactions tab already
            # fetches full interaction analysis when its results are pending.
            s["analysis"]=repository.analyze(s,include_interactions=False)
            s["analysis"]["interactions_pending"]=True
            s["analysis_pending_interactions"]=True
        else:
            s["analysis"]=repository.analyze(s)
    except execution.Cancelled:
        raise
    except hipergator.RemotePaused:
        return  # saved remote identity is resumed after the API restarts
    except Exception as e:  # surface the reason in the UI
        s["status"], s["error"] = "failed", str(e)
    save(jid, s)


# ---------- schemas ----------
class Calibration(BaseModel):
    image_points: list[list[float]] = Field(min_length=4)
    world_points_metres: list[list[float]] = Field(min_length=4)
    regions: list[dict] = Field(default_factory=list)
    measurement_source: str = Field(min_length=1)


class KeyBox(BaseModel):
    frame: int = Field(ge=0)
    box: list[float] = Field(min_length=4, max_length=4)
    track_forward_seconds: float = Field(default=0,ge=0,le=30)


class NewTrack(KeyBox):
    cls: Literal["cyclist", "person", "car", "truck", "bus", "motorcycle"]


class MergeTrack(BaseModel):
    target_id: int = Field(ge=1)


class TimingLink(BaseModel):
    measurement_id: str


class TrackPatch(BaseModel):
    review_method: Optional[Literal["opened_auto", "explicit_confirmation", "unreviewed"]] = None
    cls: Optional[Literal["cyclist", "person", "car", "truck", "bus", "motorcycle"]] = None
    deleted: Optional[bool] = None
    suppressed: Optional[bool] = None
    reviewed: Optional[bool] = None






class BulkTracks(BaseModel):
    track_ids: list[int] = Field(min_length=1, max_length=10000)
    action: Literal['delete','set_class']
    cls: Optional[Literal['cyclist','person','car','truck','bus','motorcycle']] = None


class Regions(BaseModel):
    regions: list[dict]


class SpeedOverride(BaseModel):
    mph: Optional[float] = Field(default=None, ge=0, allow_inf_nan=False)
    reason: str = ""


class InteractionSettings(BaseModel):
    pair_types: list[Literal['cyclist_vehicle','person_vehicle','cyclist_cyclist','cyclist_person']] = Field(min_length=1,max_length=4)
    conflict_polygon_px: Optional[list[list[float]]] = None


class EventDecision(BaseModel):
    status: Literal["auto", "confirmed", "rejected"]


class BulkEventDecision(EventDecision):
    event_keys: list[str] = Field(min_length=1,max_length=2000)


class HelpQuestion(BaseModel):
    question: str = Field(min_length=1,max_length=2000)
    job_id: Optional[str] = None


@app.post('/api/help')
def ask_help(body: HelpQuestion):
    return project_help.answer(body.question,load(body.job_id) if body.job_id else None)


@app.get('/api/help/sources/{key}')
def help_source(key: str):
    if key not in project_help.SOURCES:raise HTTPException(404,'Source not found')
    return PlainTextResponse((project_help.ROOT/project_help.SOURCES[key][1]).read_text())


# ---------- routes ----------
@app.get("/api/jobs")
def list_jobs():
    if SHARED and (DATA.parent/'team-list/seed.json').is_file():
        return library.team_rows(DATA)
    rows = []
    for d in sorted(DATA.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True):
        if (d / "state.json").exists():
            rows.append(library.read(d / "state.json"))
    return rows




@app.get("/api/config")
def config():
    return {"shared_storage": bool(SHARED), "processing_workers": WORKERS, "processing_targets": ["local", "hipergator"],
            "hipergator": {"host": hipergator.settings()["host"], "user": hipergator.settings()["user"]}}


@app.on_event("startup")
def resume_remote_jobs():
    shutdown.clear()
    if SHARED: return
    from . import speed_method_jobs
    threading.Thread(target=speed_method_jobs.prefill,args=(DATA,shutdown),
                     name='speed-method-prefill',daemon=True).start()
    pending=[]
    for directory in DATA.iterdir():
        path=directory/'state.json'
        if path.exists() and library.header_status(path) in (None,'queued','processing'):
            state=library.read(path)
            if state.get('processing_target')=='hipergator' and state.get('status') in ('queued','processing'):
                # Library summaries omit the import audit used to select the
                # result-only pool when recovery survives an API restart.
                pending.append((directory,load(directory.name)))
    # Collect older completed GPU results before waiting on later dependent jobs.
    for directory,state in sorted(pending,key=lambda item:(
            item[1]['status']!='processing',int(item[1].get('remote',{}).get('job_id') or 0))):
        receipt=state.get('remote',{}).get('job_id')
        imports=state.get('result_import_audit') or []
        verified=bool(receipt and imports and imports[-1].get('slurm_job_id')==receipt
                      and imports[-1].get('scheduler_state')=='COMPLETED')
        enqueue(directory.name,result_import=verified)


@app.on_event("shutdown")
def pause_remote_polling():
    shutdown.set()
    # Leave queued state/Slurm receipts intact; do not drain 140 jobs during shutdown.
    with execution.registry_lock:
        for control in execution.controls.values():
            if control.future: control.future.cancel()


@app.get('/api/runtime-status')
def runtime_status():
    import socket
    try:
        with socket.create_connection(('127.0.0.1',8765),timeout=.3):shared=True
    except OSError:shared=False
    return dict(website_active=True,public_sharing_active=shared and bool(SHARED),shared_storage=bool(SHARED))


@app.get('/api/hipergator/status')
def hipergator_status():
    try:return hipergator.check()
    except ValueError as exc:raise HTTPException(422,str(exc))


@app.post('/api/jobs/{jid}/cancel-remote')
def cancel_remote(jid: str):
    state=load(jid)
    remote=state.get('remote',{})
    if SHARED and (state.get('submitted_by')!=hipergator.settings()['user'] or remote.get('config')!=hipergator.settings()):
        raise HTTPException(403,'Only the submitting account can cancel this job.')
    if state['status'] not in ('queued','processing') or not remote.get('job_id'):
        raise HTTPException(409,'No active submitted GPU job to cancel')
    try:
        if not str(remote['job_id']).isdigit():raise ValueError('Invalid Slurm job ID')
        hipergator.ssh(remote['config'],'scancel '+str(remote['job_id']))
    except Exception as exc:raise HTTPException(502,str(exc))
    return {'message':'Cancellation requested. Slurm status will update shortly.'}


@app.get('/api/current-speed-comparison')
def current_speed_comparison(location: str):
    from . import current_speed_comparison as current
    return current.collect(repository.ROOT,DATA,location)


@app.get('/api/location-review-results')
def location_review_results(location: str, time_of_day: str = 'all', segment: str | None = None,
                            include_quality: bool = True, include_speed_inventory: bool = True,
                            prefer_cached_overview: bool = False, allow_stale: bool = False, cache_only: bool = False):
    from . import location_results
    if time_of_day not in ('all','day','night'):raise HTTPException(422,'time_of_day must be all, day or night')
    return location_results.collect(repository.ROOT,DATA,location,time_of_day,segment,
                                    include_quality=include_quality,
                                    include_speed_inventory=include_speed_inventory,
                                    prefer_cached_overview=prefer_cached_overview,allow_stale=allow_stale,cache_only=cache_only)


@app.get('/api/speed-holdout')
def speed_holdout():
    from . import speed_methods

    path=speed_methods.RESEARCH/'retrospective_holdout/holdout_website.json'
    if not path.is_file():
        raise HTTPException(404,'The frozen holdout report is unavailable.')
    return FileResponse(path,media_type='application/json')


@app.get('/api/projective-study')
def projective_study(location: str):
    """Read a fixed comparison only. Never load it into a live job."""
    from . import speed_methods
    if location not in ('Baxter','West Orange Path','Pleasant Hill Path','Rinehart Path'):
        return []
    filename='baxter.json' if location=='Baxter' else 'dev.json'
    path=repository.ROOT/'experiments/projective'/filename
    if not path.exists():
        return []
    return [{k:v for k,v in r.items() if k!='trim'} for r in json.loads(path.read_bytes())
            if r['site']==location and speed_methods.partition(r['video'])!='test']


@app.get('/api/location-speed-methods')
def location_speed_methods(location: str, time_of_day: Literal['all','day','night']='all',
                           segment: str | None=None, video: str | None=None,
                           format: Literal['json','csv']='json'):
    from . import location_results, speed_method_results
    known=speed_method_results.development_pairs()+speed_method_results.development_crossings()
    aliases=location_results.location_aliases(repository.ROOT,location)
    eligible=set()
    segment_members={}
    for vid in {r['video'] for r in known if not video or r['video']==video}:
        path=DATA/vid/'state.json'
        if not path.is_file():
            continue
        hint=location_results.header_location(path)
        if hint is not None and location_results.current_speed_comparison.normalized(hint) not in aliases:
            continue
        brief=library.read(path)
        if brief['location']!=location or not brief['review_complete'] or not location_results.matches_time_of_day(brief,time_of_day):
            continue
        eligible.add(vid)
        if segment:
            segment_members[vid]=set(location_results.video_result(repository.ROOT,path,include_quality=False)['segments'].get(segment,[]))
    allowed={(r['video'],r['track']) for r in known if r['video'] in eligible
             and (not segment or r['track'] in segment_members[r['video']])}
    report=speed_method_results.collect_atomic(allowed,video)
    if format=='csv':
        return PlainTextResponse(speed_method_results.export_csv(report),media_type='text/csv',
            headers={'Content-Disposition':'attachment; filename="cyclescope-development-speed-methods.csv"'})
    return report


@app.get("/api/dashboard")
def dashboard():
    return repository.dashboard()


@app.delete("/api/jobs/{jid}")
def delete_job(jid: str):
    with lock:
        state=load(jid)
        control=execution.controls.get(jid)
        if control and not control.done.is_set():
            control.stop.set()
            if control.future:control.future.cancel()
        state['status']='cancelling'
        save(jid,state)
    if control and not control.done.wait(timeout=10):
        raise HTTPException(409,'Stopping this video. Try Delete again in a moment; its files are retained until the worker stops.')
    # Old API versions could leave children after reload. Never match a broad name.
    execution.stop_legacy(jdir(jid))
    state=load(jid)  # includes any submission receipt saved while cancellation began
    remote=state.get('remote',{})
    terminal={'completed','failed','cancelled','timeout','out_of_memory','node_fail','boot_fail','deadline','preempted','revoked'}
    if remote.get('directory') and remote.get('phase') not in terminal:
        try:hipergator.cancel(remote)
        except Exception as exc:
            state.update(status='failed',error='Could not confirm GPU cancellation. Reconnect with bash cyclescope/connect_hipergator.sh and retry Delete. '+str(exc))
            save(jid,state)
            raise HTTPException(502,state['error'])
    with lock:
        shutil.rmtree(jdir(jid))
        execution.controls.pop(jid,None)
    return {'id':jid,'deleted':True}


@app.post("/api/jobs/{jid}/reprocess")
def reprocess(jid: str, bg: BackgroundTasks):
    with lock:
        s = load(jid)
        if s['status'] in ('queued', 'processing', 'cancelling'):
            raise HTTPException(409, 'Video is already processing')
        purpose=s.get('research_purpose')
        if purpose in ('positive_cyclist_quarter','detection_only_cyclist_quarter'):
            from tools.queue_positive_cyclist_quarters import eligibility
            try:allowed=eligibility(s.get('camera_view_name'),detection_only=purpose=='detection_only_cyclist_quarter')
            except (OSError,ValueError,KeyError):raise HTTPException(422,'Cannot verify yellow lines and a unique reference distance; no GPU job submitted')
            if not allowed['eligible']:raise HTTPException(422,'Not submitted: '+allowed['reason'])
        if any(t.get('reviewed') or t.get('source') == 'manual' for t in s['tracks']):
            raise HTTPException(409, 'This video has review edits. Upload a new copy to preserve those edits.')
        # Retain an audit snapshot; analysis is never silently carried across models.
        (jdir(jid) / ('before_reprocess_' + uuid.uuid4().hex + '.json')).write_text(json.dumps(s))
        s.update(status='queued', progress=0, tracks=[], analysis={}, decisions={})
        if s.get('remote',{}).get('phase') in ('completed','failed','cancelled','timeout','out_of_memory','node_fail','boot_fail','deadline','preempted','revoked'):
            s.pop('remote',None)
        s.pop('error',None)
        save(jid, s)
    bg.add_task(enqueue, jid)
    return s


@app.post('/api/jobs/{jid}/resume-result-import')
def resume_result_import(jid: str, bg: BackgroundTasks):
    # This endpoint cannot submit a fresh Slurm job or reset review data.
    with lock:
        state=load(jid)
        if state.get('status')=='ready':return {'id':jid,'status':'ready'}
        if SHARED and (state.get('submitted_by')!=hipergator.settings()['user'] or state.get('tracks')
                       or state.get('remote',{}).get('config')!=hipergator.settings()):
            raise HTTPException(409,'Import only your own unreviewed jobs.')
        active=execution.controls.get(jid)
        if state.get('status') in ('queued','processing','cancelling') and (not SHARED or state['status']=='cancelling' or (active and not active.done.is_set())):
            raise HTTPException(409,'Result collection is already active')
        remote=state.get('remote',{})
        if state.get('processing_target')!='hipergator' or not remote.get('prepared') or not remote.get('job_id') or not remote.get('directory'):
            raise HTTPException(409,'No existing submitted GPU job to import')
        if remote.get('phase') in ('failed','cancelled','timeout','out_of_memory','node_fail','boot_fail','deadline','preempted','revoked'):
            raise HTTPException(409,'This GPU job did not complete; result-only recovery is unavailable')
        if any(t.get('reviewed') or t.get('source')=='manual' or t.get('keys') for t in state.get('tracks',[])) or state.get('speed_audit') or state.get('review_audit') or state.get('interaction_decision_audit') or state.get('track_merge_history') or state.get('speed_contact_audit'):
            raise HTTPException(409,'Review edits exist; preserved without reimporting original tracks')
        revision=state.get('review_revision');receipt=remote['job_id']
    try:status=hipergator.scheduler_state(remote.get('config') or hipergator.settings(),receipt)
    except Exception as exc:raise HTTPException(503,'Reconnect HiPerGator to collect results. '+str(exc))
    if status!='COMPLETED':raise HTTPException(409,'Existing GPU job state is '+status+'; not importing')
    with lock:
        latest=load(jid)
        if (SHARED and latest.revision!=state.revision) or latest.get('status')!=state.get('status') or latest.get('review_revision')!=revision:raise HTTPException(409,'Video changed; retry after refreshing')
        (jdir(jid)/('before_import_resume_'+uuid.uuid4().hex+'.json')).write_text(json.dumps(latest))
        latest.setdefault('result_import_audit',[]).append({'saved':datetime.now(timezone.utc).isoformat(),'slurm_job_id':receipt,'previous_status':latest['status'],'previous_error':latest.get('error'),'scheduler_state':'COMPLETED'})
        latest.update(status='queued',progress=0)
        latest['remote']['phase']='completed'
        latest['remote'].pop('connection_error',None)
        latest.pop('error',None)
        save(jid,latest)
    bg.add_task(enqueue,jid,result_import=True)
    return {'id':jid,'status':'queued','slurm_job_id':receipt,'result_import_only':True}


@app.post("/api/jobs")
def create_job(bg: BackgroundTasks, file: UploadFile = File(...), session_start: Optional[str] = Form(None),
               clip_start_s: float = Form(0), clip_end_s: Optional[float] = Form(None),
               processing_target: Annotated[Literal['local','hipergator'], Form()] = 'local',
               research_raw_capture: Annotated[bool, Form()] = False):
    if processing_target == 'hipergator':
        ready=hipergator.check()
        if not ready['connected']:raise HTTPException(409,ready['message'])
    if session_start:
        try:
            clock=datetime.fromisoformat(session_start)
            if clock.tzinfo: raise ValueError('Use the camera local clock without a timezone')
        except ValueError: raise HTTPException(422, 'Recording start must be a local ISO date and time')
    jid = uuid.uuid4().hex[:10]
    (DATA / jid).mkdir(parents=True)
    try:
        with open(DATA / jid / "upload", "wb") as f:
            shutil.copyfileobj(file.file, f)
        info=media.probe(DATA / jid / "upload")
        start,end=media.clip_range(info['duration_s'],clip_start_s,clip_end_s)
    except (ValueError, subprocess.CalledProcessError, FileNotFoundError) as exc:
        shutil.rmtree(DATA / jid)
        raise HTTPException(422, 'Cannot prepare video; ffmpeg and ffprobe are required. ' + str(exc))
    save(jid, {"id": jid, "name": file.filename, "status": "queued", "progress": 0.0, "tracks": [],
               "calibration": None, "research_raw_capture": research_raw_capture, "processing_target": processing_target, "session_start": session_start, "source_media": info,
               "clock_hint": media.clock_hint(file.filename), "clip_start_s": start, "clip_end_s": end,
               "speed_overrides": {}, "speed_audit": [], "decisions": {}, "analysis": {}, "meta": None})
    bg.add_task(enqueue, jid)
    return {"id": jid, "status": "queued", "clip_start_s": start, "clip_end_s": end}


@app.get("/api/jobs/{jid}")
def get_job(jid: str, compact: bool = False, rider: int | None = None):
    s = load(jid)
    if compact:
        from .review_payload import payload
        return payload(s,gate_speed.config(repository.ROOT,s),rider_id=rider)
    if s.get('status') == 'ready' and not s.get('research_label_only'):
        from . import invalid_marks, speed_methods
        s['analysis'] = repository.analyze(s)
        s['analysis']['interactions_pending']=False
        s['analysis']=speed_methods.mask_automatic(s,s['analysis'])
        s['speed_manual_first']=speed_methods.manual_first(s)
        s['timing_gate'] = gate_speed.config(repository.ROOT,s)
        s['tracks']=[invalid_marks.filtered_track(jid,t) for t in s.get('tracks',[])]
        s['invalid_mark_review_pending']=bool(invalid_marks.unresolved(s))
        if s['invalid_mark_review_pending']:
            s['review_completion']=None
    return s


@app.get('/api/jobs/{jid}/review-geometry')
def review_geometry(jid: str, classes: str = 'car,truck,bus,motorcycle', rider: int | None = None):
    from .review_payload import payload
    selected=set(classes.split(','))
    if not selected <= {'cyclist','person','car','truck','bus','motorcycle'}:raise HTTPException(422,'Unknown object class')
    state=load(jid)
    subset={**state,'tracks':[t for t in state['tracks']
                             if t.get('cls') in selected and (rider is None or t['id']==rider)]}
    projected=payload(subset,gate_speed.config(repository.ROOT,state),selected,rider_id=rider)
    return {k:projected.get(k) for k in ('id','review_revision','edit_version','tracks','analysis','review_payload_version')}



class VideoReview(BaseModel):
    complete: bool
    classes: list[Literal['cyclist','person']] = Field(default_factory=lambda:['cyclist','person'],min_length=1)
    resolve_invalid_marks: bool = False


@app.put('/api/jobs/{jid}/review-completion')
def complete_review(jid: str, body: VideoReview, compact: bool=False):
    from . import invalid_marks
    with lock:
        s=load(jid)
        if s.get('status')!='ready':raise HTTPException(409,'Wait until processing finishes')
        if body.complete:
            now=datetime.now(timezone.utc).isoformat()
            pending=invalid_marks.unresolved(s)
            if pending:
                gate=gate_speed.config(repository.ROOT,s)
                if not body.resolve_invalid_marks and not all(
                    invalid_marks.has_valid_replacement(s,tid,gate) for tid in {entry['track_id'] for entry in pending}
                ):
                    raise HTTPException(409,'Save two valid replacement crossings or explicitly resolve the invalid-mark review.')
                resolutions=s.setdefault('invalid_mark_resolutions',{})
                for entry in pending:
                    resolutions[entry['id']]={'status':'resolved','saved':now,
                        'source':'owner_explicit_resolution' if body.resolve_invalid_marks else 'owner_reviewed_replacement_crossings'}
            s['review_completion']={'saved':now,'method':'owner_finished_video_review','classes':body.classes}
        else:s.pop('review_completion',None)
        # Completion is a review marker, not a change to scientific inputs.
        s['review_revision']=uuid.uuid4().hex
        s['edit_version']=int(s.get('edit_version',0))+1
        save(jid,s)
        if compact:
            return dict(id=s['id'],compact_edit=True,review_completion=s.get('review_completion'),
                        invalid_mark_review_pending=bool(invalid_marks.unresolved(s)),
                        review_revision=s['review_revision'],edit_version=s['edit_version'])
        return s

@app.get('/api/jobs/{jid}/interaction-analysis')
def fresh_interaction_analysis(jid: str, cyclist_only: bool=False):
    # Snapshot under the write lock; expensive computation never holds that lock.
    with lock:
        state=load(jid)
        revision=state.get('review_revision')
    if cyclist_only and not state.get('calibration'):
        state={**state,'interaction_settings':{**(state.get('interaction_settings') or {}),'pair_types':['cyclist_vehicle']}}
    analysis=repository.analyze(state)
    analysis['interactions_pending']=False
    with lock:
        latest=load(jid)
        if not cyclist_only and not SHARED and latest.get('review_revision')==revision:
            latest['analysis']=analysis
            latest.pop('analysis_pending_interactions',None)
            save(jid,latest)
    return dict(id=jid,analysis=analysis,review_revision=revision)


@app.get('/api/jobs/{jid}/interaction-frame-times')
def interaction_frame_times(jid: str):
    from . import pixel_interactions
    state=load(jid)
    import math
    try:times=[float(t) for t in pixel_interactions.frame_times(repository.ROOT,state)]
    except (ValueError,TypeError):times=[]
    if any(not math.isfinite(t) for t in times) or any(b<=a for a,b in zip(times,times[1:])):times=[]
    return {'times':times}


@app.get('/api/reference-videos/colonial-1708/clean')
def colonial_clean_video():
    path=repository.ROOT/'reports/near_miss/inputs/colonial_1708_pedestrian_car.mp4'
    if not path.is_file():raise HTTPException(404,'Clean reference clip is not installed')
    return FileResponse(path,media_type='video/mp4',filename='colonial_1708_pedestrian_car_clean.mp4')


@app.get("/api/jobs/{jid}/video")
def get_video(jid: str, review: bool=False):
    try:
        directory=jdir(jid)
        path=video_cache.ensure(directory, {} if (directory/'video.mp4').is_file() else load(jid))
    except (RuntimeError,OSError,subprocess.TimeoutExpired) as exc: raise HTTPException(503, 'Video download unavailable. Reconnect HiPerGator and retry. '+str(exc))
    if review:path=video_cache.review_playback(path)
    return FileResponse(path, media_type="video/mp4")  # Range requests supported


@app.get('/api/jobs/{jid}/video-storage')
def video_storage(jid: str):
    return video_cache.status(jdir(jid))


@app.put('/api/jobs/{jid}/video-storage')
def pin_video(jid: str, pinned: bool = True):
    try: video_cache.ensure(jdir(jid), load(jid), pinned=pinned)
    except (RuntimeError,OSError,subprocess.TimeoutExpired) as exc: raise HTTPException(503,str(exc))
    return video_cache.status(jdir(jid))


def validate_regions(regions):
    import cv2
    import numpy as np
    for region in regions:
        points=np.asarray(region.get('points'),dtype=float)
        if not region.get('name') or points.ndim!=2 or points.shape[1]!=2 or len(points)<3 or not np.isfinite(points).all() or abs(cv2.contourArea(points.astype(np.float32)))<1:
            raise ValueError('Each named region needs at least three points forming a valid polygon')


@app.put('/api/jobs/{jid}/camera-regions')
def set_camera_regions(jid: str, body: Regions):
    from . import camera_regions
    try:validate_regions(body.regions)
    except (ValueError,TypeError,KeyError) as exc:raise HTTPException(422,str(exc))
    with lock:
        state=load(jid)
        width,height=state['meta']['width'],state['meta']['height']
        if any(not (0<=x<=width and 0<=y<=height) for r in body.regions for x,y in r['points']):
            raise HTTPException(422,'Region points must be inside the image')
        entry=camera_regions.store(repository.ROOT,state,body.regions)
    return dict(regions=entry['regions'],profile={k:v for k,v in entry.items() if k!='regions'})


@app.put("/api/jobs/{jid}/regions")
def set_regions(jid: str, body: Regions):
    try: validate_regions(body.regions)
    except (ValueError,TypeError,KeyError) as exc:raise HTTPException(422,str(exc))
    with lock:
        s=load(jid);s['regions']=body.regions
        if s.get('region_profile'):
            from . import camera_regions
            camera_regions.store(repository.ROOT,s,body.regions)
        if s.get('calibration'):s['calibration']['regions']=body.regions
        return refresh(jid,s)


@app.put("/api/jobs/{jid}/calibration")
def set_calibration(jid: str, c: Calibration):
    try:
        repository.homography(c.model_dump())
        for p in c.image_points + c.world_points_metres:
            if len(p) != 2: raise ValueError('Each point needs two coordinates')
        validate_regions(c.regions)
    except (ValueError, TypeError, KeyError) as exc:
        raise HTTPException(422, str(exc))
    with lock:
        s = load(jid)
        s["calibration"] = c.model_dump()
        s["regions"] = c.regions
        return refresh(jid, s)


@app.post("/api/jobs/{jid}/tracks")
def add_track(jid: str, body: NewTrack):
    """Human adds an object the detector missed."""
    with lock:
        s = load(jid)
        if body.frame >= s['meta'].get('frames', float('inf')) or body.box[2] <= body.box[0] or body.box[3] <= body.box[1]:
            raise HTTPException(422, 'Choose a valid frame and a box with positive area')
        tid = max([t["id"] for t in s["tracks"]], default=0) + 1
        keys = {str(body.frame): body.box}
        s["tracks"].append({"id": tid, "cls": body.cls, "orig_cls": None, "source": "manual", "deleted": False,
                            "suppressed": False, "reviewed": True, "conf": 1.0, "keys": keys,
                            "boxes": repository.boxes_from_keys(keys, s["meta"]["fps"])})
        if body.track_forward_seconds:
            try:manual_tracker.apply(s['tracks'][-1],video_cache.ensure(jdir(jid),s),s['meta'],body.track_forward_seconds)
            except ValueError as exc:s['tracks'][-1]['tracking_proposal']={'needs_review':True,'stop_reason':str(exc),'frames':0}
        return refresh(jid, s)


@app.post("/api/jobs/{jid}/tracks/{tid}/keyframes")
def add_keyframe(jid: str, tid: int, body: KeyBox):
    with lock:
        s = load(jid)
        t = get_track(s, tid)
        if t["source"] not in ("manual","merged"):
            raise HTTPException(400, "Keyframes can only be added to manual objects")
        s.setdefault("manual_box_audit",[]).append(dict(track_id=tid,frame=body.frame,before=t.get("keys",{}).get(str(body.frame)),after=body.box,saved=datetime.now(timezone.utc).isoformat()))
        if t.get("assisted_path"):
            from . import assisted_path
            assisted_path.apply(s,tid,[],clear=True)
        t["keys"][str(body.frame)] = body.box
        t['tracking_boxes']=[b for b in t.get('tracking_boxes',[]) if b[0]<body.frame]
        t.pop('tracking_proposal',None)
        if body.track_forward_seconds:
            try:manual_tracker.apply(t,video_cache.ensure(jdir(jid),s),s['meta'],body.track_forward_seconds,start_frame=body.frame)
            except ValueError as exc:t['tracking_proposal']={'needs_review':True,'stop_reason':str(exc),'frames':0}
        manual_tracker.update_display(t,s["meta"]["fps"])
        return refresh(jid, s)



class SpeedContact(BaseModel):
    identify_line: bool = False
    confirm_line: bool = False
    other_than_line: int | None = Field(default=None,ge=0,le=1)
    pair_id: Optional[str] = None
    line: int = Field(ge=0,le=1)
    side: Literal['crossing']
    frame: int = Field(ge=0)
    point: list[float] = Field(min_length=2,max_length=2)
    clear: bool = False
    clear_line: bool = False
    amend_after_reveal: bool = False


@app.get('/api/jobs/{jid}/speed-previews')
def speed_previews(jid: str):
    from . import speed_method_jobs, speed_registry

    state=load(jid)
    gate=gate_speed.config(repository.ROOT,state) if state.get('status')=='ready' else None
    previews={}
    order=('track_based',*(m for m in speed_registry.ATOMIC if m!='track_based'))
    for track in state.get('tracks',[]):
        if not speed_method_jobs.can_run(state,track,gate):
            continue
        pending=None
        for pair in gate_speed.pairs(gate):
            status,cached=speed_method_jobs.inspect(jdir(jid),state,track,pair)
            details=(cached or {}).get('details',{})
            method=next((m for m in order if details.get(m,{}).get('mph') is not None),None)
            if method:
                label=speed_registry.REGISTRY[method]['name']
                if pair.get('pair_id'):
                    offset=pair['line_offset']
                    label+=f' · lines {offset+1}–{offset+2}'
                previews[track['id']]={'status':status['status'],'mph':details[method]['mph'],'method':label}
                break
            if pending is None or status['status'] in ('available','running'):
                pending=status['status']
        else:
            previews[track['id']]={'status':pending}
    return previews


def selected_timing_pair(state,pair_id=None):
    gate=gate_speed.config(repository.ROOT,state)
    if not pair_id:
        return next(iter(gate_speed.pairs(gate)),None)
    pair=next((g for g in gate_speed.pairs(gate) if g.get('pair_id')==pair_id),None)
    if not pair:
        raise HTTPException(422,'Choose a saved timing pair')
    return pair


@app.get('/api/jobs/{jid}/tracks/{tid}/speed-methods')
@app.post('/api/jobs/{jid}/tracks/{tid}/speed-methods/open')
def speed_method_comparison(jid: str, tid: int, request: Request, pair_id: str | None=None):
    from contextlib import nullcontext
    from . import atomic_speed,guided_recovery,speed_method_jobs,speed_methods
    # State files are replaced atomically. Read-only polling needs no edit lock.
    with lock if request.method=='POST' else nullcontext():
        state=load(jid)
        track=get_track(state,tid)
        if state.get('status')!='ready' or track.get('cls')!='cyclist' or track.get('deleted') or track.get('suppressed'):
            raise HTTPException(404,'Speed comparison is available for active cyclists in ready videos')
        if request.method=='POST' and speed_methods.manual_first(state):
            review=state.setdefault('speed_method_review',{}).setdefault(str(tid),{})
            if not review.get('opened_at'):
                review['opened_at']=datetime.now(timezone.utc).isoformat()
                save(jid,state)
    gate=selected_timing_pair(state,pair_id)
    status,live_result=speed_method_jobs.inspect(jdir(jid),state,track,gate)
    baseline=atomic_speed.comparison(state,gate_speed.pair_track(track,gate or {}),gate,jdir(jid),live_result)
    baseline['guided_recovery']={} if pair_id else guided_recovery.review(jdir(jid),state,track,gate,baseline)
    return {**baseline,'live_inference':status}


class SpeedQueueDecision(BaseModel):
    status: Literal['pending', 'reviewed', 'no_speed']
    note: str = Field(default='', max_length=500)


@app.put('/api/jobs/{jid}/tracks/{tid}/speed-queue-decision')
def set_speed_queue_decision(jid: str, tid: int, body: SpeedQueueDecision):
    with lock:
        state=load(jid)
        track=get_track(state,tid)
        if state.get('status')!='ready' or track.get('cls')!='cyclist' or track.get('deleted') or track.get('suppressed'):
            raise HTTPException(404,'Choose an active cyclist in a ready video')
        decisions=state.setdefault('speed_queue_decisions',{})
        decision=dict(status=body.status,note=body.note.strip())
        if body.status=='pending' and not decision['note']:
            decisions.pop(str(tid),None)
        else:
            decisions[str(tid)]=decision
        save(jid,state)
    return decision


@app.post('/api/jobs/{jid}/tracks/{tid}/speed-methods/run')
def run_speed_methods(jid: str, tid: int, pair_id: str | None=None):
    from . import speed_method_jobs
    state=load(jid)
    if state.get('status')!='ready':
        raise HTTPException(409,'Wait until video processing finishes.')
    track=get_track(state,tid)
    try:
        return speed_method_jobs.enqueue(jdir(jid),state,track,selected_timing_pair(state,pair_id))
    except ValueError as exc:
        raise HTTPException(409,str(exc))


class BlindSpeedPoint(BaseModel):
    frame: int
    point: list[float] = Field(min_length=2,max_length=2)


class BlindSpeedPair(BaseModel):
    reviewer: str
    unexposed: bool
    contacts: list[BlindSpeedPoint] = Field(min_length=2,max_length=2)


@app.get('/api/jobs/{jid}/tracks/{tid}/blind-speed')
def blind_speed_clip(jid: str, tid: int):
    from . import blind_speed_review
    state=load(jid)
    track=get_track(state,tid)
    gate=gate_speed.config(repository.ROOT,state)
    if (state.get('status')!='ready' or track['cls']!='cyclist' or track.get('deleted') or track.get('suppressed')
            or not blind_speed_review.available(state,gate)):
        raise HTTPException(409,'This rider is unavailable for an independent speed review.')
    return blind_speed_review.clip_info(jdir(jid),state,track,gate)


@app.post('/api/jobs/{jid}/tracks/{tid}/blind-speed')
def save_blind_speed_pair(jid: str, tid: int, body: BlindSpeedPair):
    from . import blind_speed_review
    with lock:
        state=load(jid)
        track=get_track(state,tid)
        gate=gate_speed.config(repository.ROOT,state)
        if state.get('status')!='ready' or track['cls']!='cyclist' or track.get('deleted') or track.get('suppressed'):
            raise HTTPException(409,'This rider is unavailable for an independent speed review.')
        try:
            return blind_speed_review.save(jdir(jid),state,track,gate,body.reviewer,body.unexposed,
                                           [p.model_dump() for p in body.contacts])
        except ValueError as exc:
            raise HTTPException(422,str(exc))


@app.put('/api/jobs/{jid}/tracks/{tid}/speed-contact')
def save_speed_contact(jid: str,tid: int,body: SpeedContact,compact: bool=False):
    import math
    from . import invalid_marks, speed_methods, speed_warnings
    with lock:
        s=load(jid);track=get_track(s,tid)
        review=(s.get('speed_method_review') or {}).get(str(tid))
        if track['cls'] not in gate_speed.SPEED_CLASSES or track.get('deleted') or track.get('suppressed'):raise HTTPException(422,'Select an active cyclist or vehicle')
        x,y=body.point;meta=s['meta']
        if not all(math.isfinite(v)for v in body.point) or not (0<=x<=meta['width'] and 0<=y<=meta['height']) or body.frame>=meta['frames']:
            raise HTTPException(422,'Choose a valid frame and contact point inside the image')
        if body.identify_line and not (body.clear or body.clear_line):
            hit=gate_speed.timing_line_at_point(body.point,gate_speed.config(repository.ROOT,s))
            if hit is None:
                raise HTTPException(422,'Click close to one solid timing line. To mark a crossing farther along a dashed extension, set that line explicitly.')
            gate,slot=hit
            if body.other_than_line is not None and (
                gate.get('pair_id')!=body.pair_id or slot==body.other_than_line
            ):
                raise HTTPException(422,'Click the other solid line in the same timing pair. Your first point is saved.')
            body=body.model_copy(update={'pair_id':gate.get('pair_id'),'line':slot})
        else:
            gate=selected_timing_pair(s,body.pair_id)
        if not gate:raise HTTPException(422,'Set timing lines for this camera first')
        if speed_methods.manual_first(s) and review and review.get('revealed_at') and not body.amend_after_reveal and not body.pair_id:
            raise HTTPException(409,'Manual marks are locked after prediction reveal. Explicitly amend them to record a non-independent edit.')
        assignment=dict(pair_id=body.pair_id,line=body.line,line_offset=gate.get('line_offset',0))
        mark=dict(frame=body.frame,point=body.point,saved=datetime.now(timezone.utc).isoformat())
        if body.confirm_line or body.identify_line:
            mark['line_confirmed']=True
        if body.pair_id:
            contacts=track.setdefault('timing_pair_contacts',{})
            before=contacts.get(body.pair_id,{}).copy()
            marks=before.copy()
            if body.clear:
                marks.clear()
            elif body.clear_line:
                marks.pop(f'{body.line}_crossing',None)
            else:
                marks[f'{body.line}_crossing']=mark
            contacts[body.pair_id]=marks
            s.setdefault('speed_contact_audit',[]).append(dict(track_id=tid,pair_id=body.pair_id,before=before,after=marks,
                saved=datetime.now(timezone.utc).isoformat(),source='owner_assisted_speed_contact'))
            if compact:
                from . import review_fast
                s.pop('review_completion',None)
                result=review_fast.response(s,track,{'timing_pair_contacts':contacts},recompute_speed=True)
                save(jid,s)
                return {**result,'contact_assignment':assignment}
            return {**refresh(jid,s),'contact_assignment':assignment}
        before=json.loads(json.dumps(track.get('speed_contacts',{})))
        # Only the two current crossing points are active; old bracket clicks are retired.
        track['speed_contacts']={k:v for k,v in track.get('speed_contacts',{}).items() if k in ('0_crossing','1_crossing')}
        if body.clear:
            track.pop('speed_contacts',None)
        elif body.clear_line:
            track['speed_contacts'].pop(f'{body.line}_crossing',None)
        else:
            track.setdefault('speed_contacts',{})[f'{body.line}_crossing']=mark
        s.setdefault('speed_contact_audit',[]).append(dict(track_id=tid,before=before,after=track.get('speed_contacts',{}).copy(),saved=datetime.now(timezone.utc).isoformat(),source='owner_assisted_speed_contact'))
        if review:
            operation=review.setdefault('entries',[])
            operation.append({'saved_at':s['speed_contact_audit'][-1]['saved'],'action':'manual_override' if review.get('revealed_at') else 'manual_save'})
            if review.get('revealed_at'):
                review['edited_after_reveal']=True
        if compact:
            from . import review_fast
            s.pop('review_completion',None)
            active_track=invalid_marks.filtered_track(jid,track)
            result=review_fast.response(s,track,dict(speed_contacts=active_track.get('speed_contacts',{}),
                speed_review_warnings=speed_warnings.for_track(s,active_track,gate)),recompute_speed=True)
            save(jid,s);return {**result,'contact_assignment':assignment}
        return {**refresh(jid,s),'contact_assignment':assignment}


class TrackingRequest(BaseModel):
    seconds: float = Field(default=10,gt=0,le=30)
    clear: bool = False


@app.post('/api/jobs/{jid}/tracks/{tid}/follow')
def follow_manual(jid: str,tid: int,body: TrackingRequest):
    with lock:
        s=load(jid);track=get_track(s,tid)
        if track['source'] not in ('manual','merged') or track.get('deleted'):raise HTTPException(422,'Choose an active manually added object')
        if body.clear:
            track.pop('tracking_boxes',None);track.pop('tracking_proposal',None)
            manual_tracker.update_display(track,s['meta']['fps'])
        else:
            try:manual_tracker.apply(track,video_cache.ensure(jdir(jid),s),s['meta'],body.seconds)
            except ValueError as exc:raise HTTPException(422,str(exc))
        return refresh(jid,s)


class AdditionalTimingPair(BaseModel):
    id: Optional[str] = None
    lines: list[list[list[float]]]
    distance_feet: Optional[float] = None
    distance_note: str = Field(default='',max_length=500)


class TimingSetup(BaseModel):
    additional_pairs: list[AdditionalTimingPair] = Field(default_factory=list,max_length=15)
    lines: list[list[list[float]]] = Field(default_factory=list)
    name: str = Field(default='',max_length=150)
    reuse_id: Optional[str] = None
    distance_feet: Optional[float] = None
    distance_note: str = Field(default='',max_length=500)


def camera_setup_payload(state):
    from . import location_results
    references=location_results.references(repository.ROOT,library.location(state))
    facilities=sorted({facility for ref in references for facility in ref.get('facilities',[]) if facility and facility!='Unknown'})
    return {**{key:state.get(key) for key in ('id','name','meta','regions','region_profile')},
            'workbook_facilities':facilities,
            'timing_gate':gate_speed.config(repository.ROOT,state),
            'timing_setup_info':timing_setup.options(repository.ROOT,state)}


@app.get('/api/jobs/{jid}/camera-setup')
def camera_setup_metadata(jid: str):
    return camera_setup_payload(load(jid))


@app.get('/api/jobs/{jid}/facility-drafts')
def facility_drafts(jid: str):
    from . import facility_drafts as drafts,camera_still,speed_methods
    state=load(jid)
    if state.get('research_label_only') or speed_methods.partition(jid)=='test':
        raise HTTPException(403,'Choose a development reference picture for proposals.')
    try:
        picture=camera_still.ensure(jdir(jid),state)
        setup=camera_setup_payload(state)
        regions=drafts.proposals(picture,library.location(state),setup['timing_gate'],setup['workbook_facilities'])
        validate_regions(regions)
        return dict(regions=regions,revision=drafts.REV)
    except (OSError,ImportError,RuntimeError,ValueError,subprocess.TimeoutExpired) as exc:
        raise HTTPException(503,'Drafts unavailable. Check the camera picture and model download. Manual drawing is still available.') from exc


@app.get('/api/jobs/{jid}/camera-still.jpg')
def camera_picture(jid: str):
    from . import camera_still
    folder=jdir(jid);cached=folder/'camera-still-v1.jpg'
    try:path=cached if cached.is_file() else camera_still.ensure(folder,load(jid))
    except (RuntimeError,OSError,subprocess.TimeoutExpired) as exc:
        raise HTTPException(503,'Camera picture unavailable. Reconnect HiPerGator if needed, then retry. '+str(exc))
    return FileResponse(path,media_type='image/jpeg')


@app.get('/api/jobs/{jid}/timing-setup')
def timing_setup_options(jid: str):return timing_setup.options(repository.ROOT,load(jid))


@app.put('/api/jobs/{jid}/timing-setup')
def save_timing_setup(jid: str,body: TimingSetup,setup_only: bool=False):
    with lock:
        s=load(jid)
        try:timing_setup.save(repository.ROOT,s,body)
        except ValueError as exc:raise HTTPException(422,str(exc))
        if setup_only:
            s.pop('review_completion',None)
            s['review_revision']=uuid.uuid4().hex
            s['edit_version']=int(s.get('edit_version',0))+1
            s['analysis_pending_interactions']=True
            s.setdefault('analysis',{})['interactions_pending']=True
            save(jid,s)
            return camera_setup_payload(s)
        return refresh(jid,s)


@app.post('/api/jobs/{jid}/tracks/bulk')
def bulk_tracks(jid: str, body: BulkTracks):
    with lock:
        state=load(jid)
        try:review.bulk_edit(state,body.track_ids,body.action,body.cls)
        except ValueError as exc:raise HTTPException(422,str(exc))
        return refresh(jid,state)


class SelectedMerge(BaseModel):
    track_ids: list[int] = Field(min_length=2,max_length=50)
    keep_id: int
    estimate_gaps: bool = True
    max_gap_s: float = Field(default=2.,gt=0,le=10)


class DisplayGaps(BaseModel):
    max_gap_s: float = Field(default=2.,gt=0,le=10)
    clear: bool = False


@app.post('/api/jobs/{jid}/merge-selected')
def merge_selected(jid: str,body: SelectedMerge,compact: bool=False):
    from . import gap_preview,pixel_interactions
    with lock:
        state=load(jid)
        times=pixel_interactions.frame_times(repository.ROOT,state) if body.estimate_gaps else None
        if body.estimate_gaps and not times:raise HTTPException(422,'Recorded timestamps unavailable; uncheck estimated display gaps to merge observations only')
        try:gap_preview.merge_selected(state,body.track_ids,body.keep_id,times,body.max_gap_s)
        except (ValueError,KeyError,TypeError) as exc:raise HTTPException(422,str(exc))
        if compact:
            from .review_fast import merged_response
            result=merged_response(state,body.track_ids);save(jid,state);return result
        return refresh(jid,state)


class AssistedPath(BaseModel):
    clear: bool = False
    max_gap_s: float = Field(default=2.,gt=0,le=10)
    extrapolate_s: float = Field(default=.5,ge=0,le=1)


@app.post('/api/jobs/{jid}/tracks/{tid}/assisted-path')
def infer_assisted_path(jid: str,tid: int,body: AssistedPath):
    from . import assisted_path,pixel_interactions
    with lock:
        state=load(jid)
        times=[] if body.clear else pixel_interactions.frame_times(repository.ROOT,state)
        try:assisted_path.apply(state,tid,times,**body.model_dump())
        except (ValueError,KeyError,TypeError) as exc:raise HTTPException(422,str(exc))
        return refresh(jid,state,invalidate_review=False)


@app.post('/api/jobs/{jid}/tracks/{tid}/display-gaps')
def display_gaps(jid: str,tid: int,body: DisplayGaps):
    from . import gap_preview,pixel_interactions
    with lock:
        state=load(jid)
        times=[] if body.clear else pixel_interactions.frame_times(repository.ROOT,state)
        if not body.clear and not times:raise HTTPException(422,'Recorded timestamps unavailable')
        try:gap_preview.apply(state,tid,times,body.max_gap_s,body.clear)
        except (ValueError,KeyError,TypeError) as exc:raise HTTPException(422,str(exc))
        return refresh(jid,state,invalidate_review=False)


@app.patch("/api/jobs/{jid}/tracks/{tid}")
def patch_track(jid: str, tid: int, body: TrackPatch,compact: bool=False):
    with lock:
        s = load(jid)
        t = get_track(s, tid)
        if t.get("merged_into") and body.deleted is False:
            raise HTTPException(422,"Undo the identity merge to restore this ID")
        changes=body.model_dump(exclude_none=True)
        previous={k:t.get(k)for k in changes}
        for k, v in changes.items():t[k]=v
        if any(previous[k]!=v for k,v in changes.items()):
            s.setdefault('review_audit',[]).append(dict(id=uuid.uuid4().hex,track_id=tid,before=previous,after=changes,saved=datetime.now(timezone.utc).isoformat()))
        if body.cls or body.deleted is not None:
            t["reviewed"] = True
        if compact:
            from . import review_fast
            scientific_change=any(k in changes and previous[k]!=changes[k] for k in ('cls','deleted','suppressed'))
            if scientific_change:s.pop('review_completion',None)
            patch={**changes,'reviewed':t.get('reviewed',False)}
            result=review_fast.response(s,t,patch,recompute_speed=scientific_change,interactions_changed=scientific_change)
            save(jid,s);return result
        return refresh(jid, s)




@app.post('/api/jobs/{jid}/tracks/{tid}/merge')
def merge_track(jid: str,tid: int,body: MergeTrack,compact: bool=False):
    with lock:
        s=load(jid)
        try:review.merge(s,tid,body.target_id)
        except ValueError as exc:raise HTTPException(422,str(exc))
        if compact:
            from .review_fast import merged_response
            result=merged_response(s,[tid,body.target_id]);save(jid,s);return result
        return refresh(jid,s)


@app.post('/api/jobs/{jid}/merges/{merge_id}/undo')
def undo_merge(jid: str,merge_id: str,compact: bool=False):
    with lock:
        s=load(jid)
        try:review.undo(s,merge_id)
        except ValueError as exc:raise HTTPException(422,str(exc))
        if compact:
            from .review_fast import merged_response
            record=next(r for r in s['track_merge_history'] if r['id']==merge_id)
            result=merged_response(s,[record['source_id'],record['target_id']]);save(jid,s);return result
        return refresh(jid,s)


@app.get('/api/jobs/{jid}/timing-measurements')
def available_timings(jid: str):return review.timing_measurements(repository.ROOT,load(jid))


@app.put('/api/jobs/{jid}/tracks/{tid}/timing-measurement')
def link_timing(jid: str,tid: int,body: TimingLink):
    with lock:
        s=load(jid);track=get_track(s,tid)
        if track['cls']!='cyclist' or track.get('deleted'):raise HTTPException(422,'Choose an active cyclist')
        measurement=next((r for r in review.timing_measurements(repository.ROOT,s) if r['id']==body.measurement_id),None)
        if not measurement:raise HTTPException(422,'Saved timing is unavailable for this source video')
        active={str(t['id']) for t in s['tracks'] if not t.get('deleted') and not t.get('suppressed')}
        other=next((k for k,v in s.get('speed_overrides',{}).items() if k!=str(tid) and k in active and v.get('timing_measurement',{}).get('id')==body.measurement_id),None)
        if other:raise HTTPException(422,f'This timing is already linked to object #{other}; merge duplicate IDs or select the other rider')
        entry=dict(mph=measurement['mph'],reason='Reviewer matched this object to saved tire-contact timing; assumes Excel zone equals visible line separation.',
            updated_at=datetime.now(timezone.utc).isoformat(),timing_measurement=measurement)
        previous=s.setdefault('speed_overrides',{}).get(str(tid))
        s['speed_overrides'][str(tid)]=entry
        s.setdefault('speed_audit',[]).append(dict(track_id=tid,previous=previous,value=entry,source='human_rider_timing_match'))
        track.update(reviewed=True,review_method='timing_identity_confirmed')
        return refresh(jid,s)


@app.put("/api/jobs/{jid}/tracks/{tid}/speed")
def set_speed(jid: str, tid: int, body: SpeedOverride):
    if body.mph is not None and not body.reason.strip():
        raise HTTPException(422, 'Describe the measurement or reason for the reviewed speed')
    with lock:
        s=load(jid)
        if s['status']!='ready': raise HTTPException(409, 'Wait for processing before reviewing speed')
        track=get_track(s,tid)
        if track['cls'] not in gate_speed.SPEED_CLASSES or track.get('deleted') or track.get('suppressed'):raise HTTPException(422,'Speed measurements are available only for active cyclists and vehicles')
        track['reviewed']=True
        overrides=s.setdefault('speed_overrides',{})
        previous=overrides.get(str(tid))
        stamp=datetime.now(timezone.utc).isoformat()
        if body.mph is None: overrides.pop(str(tid),None)
        else: overrides[str(tid)]=dict(mph=body.mph,reason=body.reason.strip(),updated_at=stamp)
        s.setdefault('speed_audit',[]).append(dict(track_id=tid,previous=previous,value=overrides.get(str(tid)),updated_at=stamp))
        return refresh(jid,s)


@app.put('/api/jobs/{jid}/interaction-settings')
def set_interaction_settings(jid: str, body: InteractionSettings):
    with lock:
        state=load(jid)
        if state.get('analysis',{}).get('calibrated'):
            raise HTTPException(422,'These options apply to image-space interactions only; calibrated calculations are unchanged')
        settings=body.model_dump()
        settings['pair_types']=list(dict.fromkeys(settings['pair_types']))
        gate=gate_speed.config(repository.ROOT,state)
        from .pixel_interactions import zone_polygon
        try:
            meta=state['meta']
            interaction_settings.review_zone(gate,settings,meta['width'],meta['height'])
        except (ValueError,KeyError,TypeError) as exc:raise HTTPException(422,str(exc))
        previous=state.get('interaction_settings')
        if previous!=settings:
            state.setdefault('interaction_settings_audit',[]).append(dict(before=previous,after=settings,saved=datetime.now(timezone.utc).isoformat()))
            state['interaction_settings']=settings
        return refresh(jid,state)


class ReviewMoment(BaseModel):
    frame: int = Field(ge=0)


@app.put('/api/jobs/{jid}/interaction-moments/{key}')
def set_review_moment(jid: str,key: str,body: ReviewMoment):
    with lock:
        state=load(jid)
        if body.frame>=state['meta']['frames']:raise HTTPException(422,'Frame outside video')
        analysis=repository.analyze(state)
        if not any(e['key']==key for e in analysis['events']):raise HTTPException(422,'Choose an existing pair')
        before=state.setdefault('interaction_review_moments',{}).get(key)
        after=dict(frame=body.frame,source='manual_review',saved=datetime.now(timezone.utc).isoformat())
        state['interaction_review_moments'][key]=after
        state.setdefault('interaction_moment_audit',[]).append(dict(key=key,before=before,after=after))
        return refresh(jid,state,invalidate_review=False)


class PossibleNearMiss(BaseModel):
    subject_id: int
    other_id: int
    frame: int = Field(ge=0)
    note: str = Field(default='',max_length=2000)


@app.post('/api/jobs/{jid}/possible-near-misses')
def flag_possible_near_miss(jid: str, body: PossibleNearMiss):
    with lock:
        state=load(jid)
        a,b=get_track(state,body.subject_id),get_track(state,body.other_id)
        if a['id']==b['id'] or any(t.get('deleted') or t.get('suppressed') for t in (a,b)):
            raise HTTPException(422,'Choose two different active objects')
        if body.frame>=state['meta']['frames']:raise HTTPException(422,'Frame outside video')
        record=dict(id=uuid.uuid4().hex,**body.model_dump(),classification='possible_near_miss',
            source='manual_review',metrics=None,saved=datetime.now(timezone.utc).isoformat())
        state.setdefault('manual_encounters',[]).append(record)
        state.setdefault('manual_encounter_audit',[]).append(dict(action='flag',record=dict(record)))
        return refresh(jid,state,invalidate_review=False)


@app.put('/api/jobs/{jid}/events/bulk')
def bulk_event_decision(jid: str, body: BulkEventDecision):
    with lock:
        state=load(jid)
        analysis=repository.analyze(state)
        try:review.bulk_decide_events(state,body.event_keys,body.status,analysis['events'])
        except ValueError as exc:raise HTTPException(422,str(exc))
        # Decisions change review labels, not trajectories or metric values.
        # Reuse this fresh analysis instead of calculating it again per pair.
        state['analysis']=analysis
        state.pop('review_completion',None)
        save(jid,state)
        return {**state,'timing_gate':gate_speed.config(repository.ROOT,state)}


@app.put("/api/jobs/{jid}/events/{key}")
def set_event(jid: str, key: str, body: EventDecision):
    with lock:
        s = load(jid)
        before=s.get('decisions',{}).get(key,'auto')
        if before!=body.status:
            s.setdefault('interaction_decision_audit',[]).append(dict(key=key,before=before,after=body.status,
                meaning='keep_close_interaction' if body.status=='confirmed' else 'dismiss_unrelated' if body.status=='rejected' else 'unreviewed',
                saved=datetime.now(timezone.utc).isoformat()))
        s.setdefault('decisions',{})[key] = body.status
        return refresh(jid, s)


@app.get('/api/quality/summary')
def quality_summary():return quality.aggregate(DATA)


@app.get('/api/jobs/{jid}/quality')
def quality_scorecard(jid: str,session_id: Optional[str]=None):
    try:return quality.scorecard(jdir(jid),load(jid),session_id)
    except ValueError as exc:raise HTTPException(422,str(exc))


@app.get("/api/jobs/{jid}/export/{fmt}")
def export(jid: str, fmt: Literal["json", "csv"]):
    from . import invalid_marks
    s = load(jid)
    a = repository.analyze(s)
    exposures={str(t['id']):tag for t in s['tracks'] if (tag:=invalid_marks.reference_exposure(jid,t))}
    if fmt == "json":
        keep = [invalid_marks.filtered_track(jid,t) for t in s["tracks"] if not t["deleted"] and not t.get("suppressed")]
        keep = [{**t,'manual_reference_provenance':exposures[str(t['id'])],'independent_manual_reference':False}
                if str(t['id']) in exposures else t for t in keep]
        return {"video": s["name"], "meta": s["meta"], "calibration": s["calibration"], "regions": s.get("regions", []),
                "tracks": keep, "speeds": a["speeds"], "computed_speeds":a["computed_speeds"], "trajectory_speeds":a.get("trajectory_speeds",{}),
                "review_audit":s.get("review_audit",[]), "speed_audit":s.get('speed_audit',[]), "speed_contact_audit":s.get("speed_contact_audit",[]), "speed_diagnostics":a.get("speed_diagnostics",{}), "track_merge_history":s.get("track_merge_history",[]), "clip_range":{k:s.get(k) for k in ('clip_start_s','clip_end_s','session_start')},
                "invalid_mark_registry":[{**entry,**s.get('invalid_mark_resolutions',{}).get(entry['id'],{})} for entry in invalid_marks.entries(jid)],
                "provenance": a["provenance"],
                "count_comparison":a.get("count_comparison"), "interaction_candidates": a["events"], "pixel_interactions":a.get("pixel_interactions"),"estimated_interactions":a.get("estimated_interactions"),
                "interaction_settings":s.get('interaction_settings'),"interaction_settings_audit":s.get('interaction_settings_audit',[]),
                "interaction_decision_audit":s.get('interaction_decision_audit',[]),
                "interaction_review_moments":s.get("interaction_review_moments",{}),"interaction_moment_audit":s.get("interaction_moment_audit",[]),
                "assisted_path_audit":s.get("assisted_path_audit",[]),
                "manual_encounters":s.get("manual_encounters",[]),"manual_encounter_audit":s.get("manual_encounter_audit",[]),
                "kept_interactions":[e for e in a['events'] if e['status']=='confirmed'],
                "near_misses_note":"Legacy alias for reviewer-kept interactions; not validated near misses or a near-miss count.",
                "near_misses": [e for e in a["events"] if e["status"] == "confirmed"]}
    buf = io.StringIO()
    fields = ["type", "object_id", "other_id", "other_class", "time_s", "median_mph", "fit_windows", "speed_source", "computed_mph", "speed_reason", "manual_reference_provenance", "independent_manual_reference",
              "min_center_distance_m", "assumed_footprint_clearance_m", "collision_ttc_s", "sampled_pet_s", "status", "interaction_mode", "ttc_status", "pet_status", "pet_interval_low_s", "pet_interval_high_s"]
    w = csv.DictWriter(buf, fieldnames=fields)
    w.writeheader()
    for tid, sp in a["speeds"].items():
        w.writerow(dict(type="speed", object_id=tid, median_mph=sp["median_mph"], fit_windows=sp["samples"], status=sp["status"], speed_source=sp.get("source","computed"), computed_mph=sp.get("computed_mph",sp["median_mph"]), speed_reason=sp.get("reason",sp.get("assumption","")),
            manual_reference_provenance=exposures.get(tid),independent_manual_reference=False if tid in exposures else None))
    for tid in exposures.keys()-a["speeds"].keys():
        w.writerow(dict(type="reference_provenance",object_id=tid,manual_reference_provenance=exposures[tid],independent_manual_reference=False))
    for e in a["events"]:
        m = e["metrics"]
        w.writerow(dict(type="interaction_candidate", object_id=e["cyclist_id"], other_id=e["other_id"],
            other_class=e["other_cls"], time_s=e["time_s"], min_center_distance_m=e["min_dist_m"],
            assumed_footprint_clearance_m=m.get("min_sampled_clearance_m"), collision_ttc_s=e.get("min_ttc_s"),
            sampled_pet_s=m.get("sampled_occupancy_pet_s"), status=e["status"], interaction_mode=e.get('mode','calibrated'),
            ttc_status=m.get('ttc',{}).get('status'),pet_status=m.get('pet',{}).get('status'),
            pet_interval_low_s=(m.get('pet',{}).get('interval_s') or [None,None])[0],
            pet_interval_high_s=(m.get('pet',{}).get('interval_s') or [None,None])[1]))
    return PlainTextResponse(buf.getvalue(), media_type="text/csv")


# Independent evaluation uses its own append-only storage, never assisted tracks.
class IndependentPlan(BaseModel):
    annotator: str = Field(min_length=1,max_length=100)
    seed: int = 20261117
    per_stratum: int = Field(default=2,ge=1,le=20)
    used_for_training: Literal['unknown','yes','no'] = 'unknown'
    classes: list[Literal['cyclist','person']] = Field(default_factory=lambda:['cyclist','person'],min_length=1)

class IndependentLabel(BaseModel):
    objects: list[dict] = Field(default_factory=list,max_length=1000)
    complete: bool
    reason: str = Field(default='',max_length=2000)
    prior_exposure: Literal['unknown','yes','no'] = 'unknown'

@app.get('/api/jobs/{jid}/independent')
def independent_sessions(jid: str):
    root=jdir(jid)/'research/independent'
    return [json.loads(p.read_text()) for p in sorted(root.glob('*/design.json'))]

@app.post('/api/jobs/{jid}/independent')
def independent_plan(jid: str, body: IndependentPlan):
    with lock:
        s=load(jid)
        if s.get('research_purpose')=='timing_line_inspection':raise HTTPException(409,'These purposeful inspection stills are separate from independent detection evaluation')
        if s['status']!='ready':raise HTTPException(409,'Wait for processing to finish')
        try:return independent.plan(jdir(jid),s['meta'],body.annotator,body.seed,body.per_stratum,body.used_for_training,classes=body.classes)
        except ValueError as e:raise HTTPException(422,str(e))

@app.get('/api/jobs/{jid}/independent/{sid}')
def independent_get(jid: str,sid: str):
    try:return independent.read_session(jdir(jid),sid)
    except (ValueError,FileNotFoundError):raise HTTPException(404,'Independent session not found')

@app.put('/api/jobs/{jid}/independent/{sid}/frames/{frame}')
def independent_label(jid: str,sid: str,frame: int,body: IndependentLabel):
    with lock:
        session=independent_get(jid,sid)
        try:return independent.label(jdir(jid),session['design'],frame,body.objects,body.complete,body.reason,body.prior_exposure)
        except (ValueError,KeyError,TypeError) as e:raise HTTPException(422,str(e))

@app.get('/api/jobs/{jid}/independent/{sid}/frames/{frame}.png')
def independent_frame(jid: str,sid: str,frame: int):
    design=independent_get(jid,sid)['design']
    if frame not in {r['frame'] for r in design['frames']}:raise HTTPException(404,'Frame not sampled')
    folder=jdir(jid);path=folder/'research/frames'/f'{frame}.png'
    with lock:
        if not path.exists():
            path.parent.mkdir(exist_ok=True,parents=True)
            result=subprocess.run(['ffmpeg','-v','error','-i',str(folder/'video.mp4'),'-vf',f'select=eq(n\\,{frame})','-frames:v','1',str(path)],capture_output=True)
            if result.returncode or not path.exists():raise HTTPException(500,'Unable to decode sampled frame')
    return FileResponse(path,media_type='image/png')


# Read-only, curated clean clips generated from saved manual observations.
def cyclist_clip_run(run_id=None):
    root=repository.ROOT/'vision3/best/test_colonial/exp_results/scale_validation'
    if run_id is not None:
        if not run_id.replace('_','').isalnum() or len(run_id)>40:raise HTTPException(404,'Clip collection not found')
        candidates=[root/run_id]
    else:candidates=sorted(root.glob('*'),reverse=True)
    for folder in candidates:
        if (folder/'cyclist_clip_index.csv').is_file() and (folder/'_SUCCESS').is_file() and (folder/'clips').is_dir():
            return folder,json.loads((folder/'requests.json').read_text())
    return None,[]

def timing_visibility_reviews():
    path=repository.ROOT/'reports/timing_lines/visibility_review_20261117.json'
    if not path.exists():return {}
    review=json.loads(path.read_text())
    return {r['site']:{**r,'review_date':review['review_date'],'reviewer':review['reviewer'],'scope':review['scope']} for r in review['sites']}


@app.get('/api/research/cyclist-clips')
def cyclist_clips():
    folder,rows=cyclist_clip_run()
    reviews=timing_visibility_reviews()
    rows=[{**r,'line_visibility_review':reviews.get(r.get('site'))} for r in rows]
    return dict(run_id=folder.name if folder else None,clips=sorted(rows,key=lambda r:('pleasant' not in r['source_clip'],r['clip_id'])))

@app.get('/api/research/cyclist-clips/{run_id}/{clip_id}')
def cyclist_clip_video(run_id: str,clip_id: str):
    folder,rows=cyclist_clip_run(run_id)
    if not folder or clip_id not in {r['clip_id'] for r in rows}:raise HTTPException(404,'Crossing clip not found')
    return FileResponse(folder/'clips'/(clip_id+'.mp4'),media_type='video/mp4')


@app.get('/api/research/timing-line-frames')
def timing_line_frames():
    root=repository.ROOT/'vision3/best/test_colonial/exp_results/scale_validation'
    for folder in sorted(root.glob('*'),reverse=True):
        if (folder/'timing_frame_index.json').is_file() and (folder/'_SUCCESS').is_file():
            entries=json.loads((folder/'timing_frame_index.json').read_text())
            reviews=timing_visibility_reviews()
            return dict(run_id=folder.name,entries=[{**{k:v for k,v in row.items() if k not in ('state','design','video','archive','archive_member')},'line_visibility_review':reviews.get(row.get('site'))} for row in entries])
    return dict(run_id=None,entries=[])


@app.get('/api/research/gate-review')
def gate_review_collection():
    from . import gates
    try:folder,data=gates.collection(repository.ROOT)
    except FileNotFoundError:return dict(run_id=None,clips=[])
    except ValueError as e:raise HTTPException(409,str(e))
    rows=[]
    for row in data['clips']:
        summary={k:row[k] for k in ('clip_id','site','source_clip')}
        summary['encounters']=gates.latest(folder,row)
        rows.append(summary)
    return dict(run_id=data['run_id'],clips=rows,method=data['method'])

@app.get('/api/research/gate-review/{run_id}/{clip_id}')
def gate_review_clip(run_id: str,clip_id: str):
    from . import gates
    try:folder,row=gates.clip(repository.ROOT,run_id,clip_id)
    except (ValueError,FileNotFoundError) as e:raise HTTPException(404,str(e))
    return {**{k:v for k,v in row.items() if k not in ('video_path','source_video')},'encounters':gates.latest(folder,row)}

@app.put('/api/research/gate-review/{run_id}/{clip_id}')
def gate_review_save(run_id: str,clip_id: str,body: dict):
    from . import gates
    try:
        folder,row=gates.clip(repository.ROOT,run_id,clip_id)
        with lock:return gates.save(folder,row,body)
    except (ValueError,TypeError,KeyError,FileNotFoundError) as e:raise HTTPException(422,str(e))

@app.get('/api/research/gate-review/{run_id}/{clip_id}/frames/{frame}.png')
def gate_review_frame(run_id: str,clip_id: str,frame: int):
    from . import gates
    try:folder,row=gates.clip(repository.ROOT,run_id,clip_id)
    except (ValueError,FileNotFoundError) as e:raise HTTPException(404,str(e))
    if not 0<=frame<row['frames']:raise HTTPException(404,'Frame outside clip')
    path=DATA.parent/'gate-review-frames'/run_id/clip_id/(str(frame)+'.png')
    with lock:
        if not path.exists():
            path.parent.mkdir(parents=True,exist_ok=True)
            source=Path(row['video_path']);source=source if source.is_absolute() else repository.ROOT/source
            if SHARED and not source.is_file():
                source=DATA.parent/'study-media'/source.parent.parent.name/source.name
                if not source.is_file() or independent.sha(source)!=row['video_sha256']:
                    raise HTTPException(503,'Gate clip unavailable or changed.')
            result=subprocess.run(['ffmpeg','-v','error','-i',str(source),'-vf',f'select=eq(n\\,{frame})','-frames:v','1',str(path)],capture_output=True)
            if result.returncode or not path.exists():raise HTTPException(500,'Cannot decode review frame')
    return FileResponse(path,media_type='image/png')


# Optional single-port hosting on an allocated HiPerGator compute node.
if os.getenv('CYCLESCOPE_SERVE_FRONTEND') == '1':
    from fastapi.staticfiles import StaticFiles
    frontend=Path(__file__).resolve().parents[1]/'frontend/dist'
    if not (frontend/'index.html').is_file():
        raise RuntimeError('Build the frontend before starting: cd cyclescope/frontend && npm run build')
    app.mount('/',StaticFiles(directory=frontend,html=True),name='frontend')


from . import ground_planes


@app.get('/api/jobs/{jid}/ground-planes')
def approved_planes(jid: str):
    state = load(jid)
    return ground_planes.read(ground_planes.store_path(DATA, state))


@app.post('/api/jobs/{jid}/ground-planes')
def approve_plane(jid: str, body: ground_planes.Approval):
    from . import speed_methods
    state = load(jid)
    if state.get('research_label_only') or speed_methods.partition(jid) == 'test':
        raise HTTPException(403, 'Select a development reference picture.')
    if SHARED and shared_storage.request_version.get()['expected'] != state.revision:
        raise HTTPException(409, 'Reload the camera before approving.')
    return ground_planes.approve(ground_planes.store_path(DATA, state), state,
                                 gate_speed.config(repository.ROOT, state), body)


@app.get('/api/frame-width')
def frame_width():
    return json.loads((repository.ROOT/'experiments/frame_width/summary.json').read_bytes())


@app.get('/api/jobs/{jid}/interval-recovery/{tid}')
def interval_recovery(jid: str, tid: str, recalculate: bool=False):
    from . import interval_tracking, speed_methods
    if speed_methods.partition(jid) == 'test':
        raise HTTPException(403, 'Reserved video')
    case = next((c for c in interval_tracking.cases()
                 if c['video']==jid and c['track']==tid), None)
    if not case:
        raise HTTPException(404, 'Not an interval review case')
    try:
        return interval_tracking.preview(jdir(jid), case, recalculate)
    except (OSError, RuntimeError, KeyError, StopIteration, ValueError, IndexError) as exc:
        raise HTTPException(422, 'Check the video, cyclist and both crossing marks before retrying.') from exc


def draft_folder(jid, key):
    import hashlib
    jdir(jid)
    if not key or len(key)>160:
        raise HTTPException(422,'Invalid draft key')
    return DATA.parent/'homography-drafts'/jid/hashlib.sha256(key.encode()).hexdigest()


@app.get('/api/jobs/{jid}/homography-draft')
def read_plane_draft(jid: str, key: str):
    folder=draft_folder(jid,key)
    latest=max(folder.glob('[0-9]*.json'),default=None)
    return json.loads(latest.read_bytes()) if latest else {'revision':0,'draft':None}


@app.put('/api/jobs/{jid}/homography-draft')
def save_plane_draft(jid: str,key: str,body: dict):
    folder=draft_folder(jid,key)
    if not isinstance(body.get('draft'),dict) or len(json.dumps(body))>32768:
        raise HTTPException(422,'Invalid calibration draft')
    folder.mkdir(parents=True,exist_ok=True)
    guard=folder/'.saving'
    try:
        guard.mkdir()
    except FileExistsError:
        raise HTTPException(409,'Another calibration draft is being saved.')
    tmp=guard/'pending'
    try:
        old=read_plane_draft(jid,key)
        if old['revision']!=body.get('revision'):
            raise HTTPException(409,'Draft changed. Reload and compare before saving.')
        revision=old['revision']+1
        record=dict(key=key,revision=revision,draft=body['draft'],saved=datetime.now(timezone.utc).isoformat())
        tmp.write_text(json.dumps(record,allow_nan=False))
        tmp.rename(folder/f'{revision:012d}.json')
        return record
    finally:
        tmp.unlink(missing_ok=True)
        guard.rmdir()
