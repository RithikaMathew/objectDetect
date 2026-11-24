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

from fastapi import BackgroundTasks, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, PlainTextResponse
from pydantic import BaseModel, Field

from . import repository, media, hipergator, execution, independent, review, library, gate_speed, timing_setup, manual_tracker, quality, help as project_help

DATA = Path(os.getenv("DATA_DIR", str(Path(__file__).resolve().parents[1] / "data/jobs")))
DATA.mkdir(parents=True, exist_ok=True)
lock = threading.Lock()
write_lock = threading.RLock()
shutdown = threading.Event()
WORKERS = max(1, min(4, int(os.getenv("PROCESSING_WORKERS", "2"))))
workers = ThreadPoolExecutor(max_workers=WORKERS, thread_name_prefix="cyclescope")

def enqueue(jid):
    control=execution.register(jid)
    future=workers.submit(process, jid)
    control.future=future
    future.add_done_callback(lambda f:control.done.set())
    return future

app = FastAPI(title="CycleScope")
app.add_middleware(CORSMiddleware, allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:5173").split(","),
                   allow_methods=["*"], allow_headers=["*"])

from .study_routes import router as study_router
app.include_router(study_router(repository.ROOT, DATA.parent/'research-frames'))


# ---------- storage (one folder + state.json per job; swap for a DB in production) ----------
def jdir(jid: str) -> Path:
    if not jid.isalnum() or len(jid) != 10:
        raise HTTPException(404, "Job not found")
    d = DATA / jid
    if not d.is_dir():
        raise HTTPException(404, "Job not found")
    return d


def load(jid: str) -> dict:
    state=json.loads((jdir(jid) / "state.json").read_text())
    for track in state.get('tracks',[]):
        if 'speed_contacts' in track:
            track['speed_contacts']={k:v for k,v in track['speed_contacts'].items() if k in ('0_crossing','1_crossing')}
    return state


def save(jid: str, state: dict):
    with write_lock:
        if getattr(execution.local,'control',None) and execution.local.control.stop.is_set():
            state['status']='cancelling'
        p = DATA / jid / "state.json"
        tmp = p.with_suffix(".tmp")
        tmp.write_text(json.dumps(state))
        tmp.replace(p)
        library.remember(p,state)


def refresh(jid: str, state: dict) -> dict:
    """Recompute speeds + near misses from the (possibly corrected) tracks, then persist."""
    state.pop("review_completion",None)
    state["analysis"] = repository.analyze(state)
    save(jid, state)
    # Inherited camera lines belong in every review response, without pinning them on disk.
    return {**state, "timing_gate": gate_speed.config(repository.ROOT,state)}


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
    try:
        s["status"] = "processing"
        save(jid, s)
        raw, out = d / "upload", d / "video.mp4"
        remote_source=s.get('remote_source') if s.get('processing_target')=='hipergator' else None
        if remote_source:
            # The registered source already exists on HiPerGator. Slurm reads it
            # directly; download its original video only with completed results.
            info=None;start=0;end=None
        else:
            info = s.get('source_media') or media.probe(raw)
            start,end = media.clip_range(info['duration_s'],s.get('clip_start_s',0),s.get('clip_end_s'))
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
            info=media.probe(out);end=info['duration_s']
            s.update(source_media=info,clip_start_s=0,clip_end_s=end)
        meta.update(source_offset_s=start, selected_duration_s=end-start, source_duration_s=info['duration_s'],
                    clip_camera_clock=clip_clock, clock_source=s.get('session_start_source','reviewer_supplied') if clip_clock else 'unknown')
        s.update(meta=meta, tracks=tracks, status="ready", progress=1.0)
        s["raw_snapshot"] = independent.snapshot(d,s)
        s["analysis"] = repository.analyze(s)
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






class Regions(BaseModel):
    regions: list[dict]


class SpeedOverride(BaseModel):
    mph: Optional[float] = Field(default=None, ge=0, allow_inf_nan=False)
    reason: str = ""


class EventDecision(BaseModel):
    status: Literal["auto", "confirmed", "rejected"]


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
    rows = []
    for d in sorted(DATA.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True):
        if (d / "state.json").exists():
            rows.append(library.read(d / "state.json"))
    return rows




@app.get("/api/config")
def config():
    return {"processing_workers": WORKERS, "processing_targets": ["local", "hipergator"],
            "hipergator": {"host": hipergator.settings()["host"], "user": hipergator.settings()["user"]}}


@app.on_event("startup")
def resume_remote_jobs():
    shutdown.clear()
    for directory in DATA.iterdir():
        if (directory/'state.json').exists():
            state=library.read(directory/'state.json')
            if state.get('processing_target')=='hipergator' and state.get('status') in ('queued','processing'):
                enqueue(directory.name)


@app.on_event("shutdown")
def pause_remote_polling():
    shutdown.set()


@app.get('/api/hipergator/status')
def hipergator_status():
    try:return hipergator.check()
    except ValueError as exc:raise HTTPException(422,str(exc))


@app.post('/api/jobs/{jid}/cancel-remote')
def cancel_remote(jid: str):
    state=load(jid)
    remote=state.get('remote',{})
    if state['status'] not in ('queued','processing') or not remote.get('job_id'):
        raise HTTPException(409,'No active submitted GPU job to cancel')
    try:
        if not str(remote['job_id']).isdigit():raise ValueError('Invalid Slurm job ID')
        hipergator.ssh(remote['config'],'scancel '+str(remote['job_id']))
    except Exception as exc:raise HTTPException(502,str(exc))
    return {'message':'Cancellation requested. Slurm status will update shortly.'}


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
def get_job(jid: str):
    s = load(jid)
    if s.get('status') == 'ready' and not s.get('research_label_only'):
        s['analysis'] = repository.analyze(s)
        s['timing_gate'] = gate_speed.config(repository.ROOT,s)
    return s



class VideoReview(BaseModel):
    complete: bool
    classes: list[Literal['cyclist','person']] = Field(default_factory=lambda:['cyclist','person'],min_length=1)


@app.put('/api/jobs/{jid}/review-completion')
def complete_review(jid: str, body: VideoReview):
    with lock:
        s=load(jid)
        if s.get('status')!='ready':raise HTTPException(409,'Wait until processing finishes')
        if body.complete:
            s['review_completion']={'saved':datetime.now(timezone.utc).isoformat(),'method':'owner_finished_video_review','classes':body.classes}
        else:s.pop('review_completion',None)
        save(jid,s)
        s['analysis']=repository.analyze(s)
        s['timing_gate']=gate_speed.config(repository.ROOT,s)
        return s

@app.get("/api/jobs/{jid}/video")
def get_video(jid: str):
    return FileResponse(jdir(jid) / "video.mp4", media_type="video/mp4")  # Starlette serves Range requests


def validate_regions(regions):
    import cv2
    import numpy as np
    for region in regions:
        points=np.asarray(region.get('points'),dtype=float)
        if not region.get('name') or points.ndim!=2 or points.shape[1]!=2 or len(points)<3 or not np.isfinite(points).all() or abs(cv2.contourArea(points.astype(np.float32)))<1:
            raise ValueError('Each named region needs at least three points forming a valid polygon')


@app.put("/api/jobs/{jid}/regions")
def set_regions(jid: str, body: Regions):
    try: validate_regions(body.regions)
    except (ValueError,TypeError,KeyError) as exc:raise HTTPException(422,str(exc))
    with lock:
        s=load(jid);s['regions']=body.regions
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
            try:manual_tracker.apply(s['tracks'][-1],jdir(jid)/'video.mp4',s['meta'],body.track_forward_seconds)
            except ValueError as exc:s['tracks'][-1]['tracking_proposal']={'needs_review':True,'stop_reason':str(exc),'frames':0}
        return refresh(jid, s)


@app.post("/api/jobs/{jid}/tracks/{tid}/keyframes")
def add_keyframe(jid: str, tid: int, body: KeyBox):
    with lock:
        s = load(jid)
        t = get_track(s, tid)
        if t["source"] != "manual":
            raise HTTPException(400, "Keyframes can only be added to manual objects")
        t["keys"][str(body.frame)] = body.box
        t['tracking_boxes']=[b for b in t.get('tracking_boxes',[]) if b[0]<body.frame]
        t.pop('tracking_proposal',None)
        if body.track_forward_seconds:
            try:manual_tracker.apply(t,jdir(jid)/'video.mp4',s['meta'],body.track_forward_seconds)
            except ValueError as exc:t['tracking_proposal']={'needs_review':True,'stop_reason':str(exc),'frames':0}
        manual_tracker.update_display(t,s["meta"]["fps"])
        return refresh(jid, s)



class SpeedContact(BaseModel):
    line: int = Field(ge=0,le=1)
    side: Literal['crossing']
    frame: int = Field(ge=0)
    point: list[float] = Field(min_length=2,max_length=2)
    clear: bool = False
    clear_line: bool = False


@app.put('/api/jobs/{jid}/tracks/{tid}/speed-contact')
def save_speed_contact(jid: str,tid: int,body: SpeedContact):
    import math
    with lock:
        s=load(jid);track=get_track(s,tid)
        if track['cls'] not in gate_speed.SPEED_CLASSES or track.get('deleted') or track.get('suppressed'):raise HTTPException(422,'Select an active cyclist or vehicle')
        if not gate_speed.config(repository.ROOT,s):raise HTTPException(422,'Set timing lines for this camera first')
        x,y=body.point;meta=s['meta']
        if not all(math.isfinite(v)for v in body.point) or not (0<=x<=meta['width'] and 0<=y<=meta['height']) or body.frame>=meta['frames']:
            raise HTTPException(422,'Choose a valid frame and contact point inside the image')
        before=json.loads(json.dumps(track.get('speed_contacts',{})))
        # Only the two current crossing points are active; old bracket clicks are retired.
        track['speed_contacts']={k:v for k,v in track.get('speed_contacts',{}).items() if k in ('0_crossing','1_crossing')}
        if body.clear:
            track.pop('speed_contacts',None)
        elif body.clear_line:
            track['speed_contacts'].pop(f'{body.line}_crossing',None)
        else:
            track.setdefault('speed_contacts',{})[f'{body.line}_crossing']=dict(frame=body.frame,point=body.point,saved=datetime.now(timezone.utc).isoformat())
        s.setdefault('speed_contact_audit',[]).append(dict(track_id=tid,before=before,after=track.get('speed_contacts',{}).copy(),saved=datetime.now(timezone.utc).isoformat(),source='owner_assisted_speed_contact'))
        return refresh(jid,s)


class TrackingRequest(BaseModel):
    seconds: float = Field(default=10,gt=0,le=30)
    clear: bool = False


@app.post('/api/jobs/{jid}/tracks/{tid}/follow')
def follow_manual(jid: str,tid: int,body: TrackingRequest):
    with lock:
        s=load(jid);track=get_track(s,tid)
        if track['source']!='manual' or track.get('deleted'):raise HTTPException(422,'Choose an active manually added object')
        if body.clear:
            track.pop('tracking_boxes',None);track.pop('tracking_proposal',None)
            manual_tracker.update_display(track,s['meta']['fps'])
        else:
            try:manual_tracker.apply(track,jdir(jid)/'video.mp4',s['meta'],body.seconds)
            except ValueError as exc:raise HTTPException(422,str(exc))
        return refresh(jid,s)


class TimingSetup(BaseModel):
    lines: list[list[list[float]]] = Field(default_factory=list)
    name: str = Field(default='',max_length=150)
    reuse_id: Optional[str] = None
    distance_feet: Optional[float] = None
    distance_note: str = Field(default='',max_length=500)


@app.get('/api/jobs/{jid}/timing-setup')
def timing_setup_options(jid: str):return timing_setup.options(repository.ROOT,load(jid))


@app.put('/api/jobs/{jid}/timing-setup')
def save_timing_setup(jid: str,body: TimingSetup):
    with lock:
        s=load(jid)
        try:timing_setup.save(repository.ROOT,s,body)
        except ValueError as exc:raise HTTPException(422,str(exc))
        return refresh(jid,s)


@app.patch("/api/jobs/{jid}/tracks/{tid}")
def patch_track(jid: str, tid: int, body: TrackPatch):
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
        return refresh(jid, s)




@app.post('/api/jobs/{jid}/tracks/{tid}/merge')
def merge_track(jid: str,tid: int,body: MergeTrack):
    with lock:
        s=load(jid)
        try:review.merge(s,tid,body.target_id)
        except ValueError as exc:raise HTTPException(422,str(exc))
        return refresh(jid,s)


@app.post('/api/jobs/{jid}/merges/{merge_id}/undo')
def undo_merge(jid: str,merge_id: str):
    with lock:
        s=load(jid)
        try:review.undo(s,merge_id)
        except ValueError as exc:raise HTTPException(422,str(exc))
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


@app.put("/api/jobs/{jid}/events/{key}")
def set_event(jid: str, key: str, body: EventDecision):
    with lock:
        s = load(jid)
        s["decisions"][key] = body.status
        return refresh(jid, s)


@app.get('/api/quality/summary')
def quality_summary():return quality.aggregate(DATA)


@app.get('/api/jobs/{jid}/quality')
def quality_scorecard(jid: str,session_id: Optional[str]=None):
    try:return quality.scorecard(jdir(jid),load(jid),session_id)
    except ValueError as exc:raise HTTPException(422,str(exc))


@app.get("/api/jobs/{jid}/export/{fmt}")
def export(jid: str, fmt: Literal["json", "csv"]):
    s = load(jid)
    a = repository.analyze(s)
    if fmt == "json":
        keep = [t for t in s["tracks"] if not t["deleted"] and not t.get("suppressed")]
        return {"video": s["name"], "meta": s["meta"], "calibration": s["calibration"], "regions": s.get("regions", []),
                "tracks": keep, "speeds": a["speeds"], "computed_speeds":a["computed_speeds"], "trajectory_speeds":a.get("trajectory_speeds",{}),
                "review_audit":s.get("review_audit",[]), "speed_audit":s.get('speed_audit',[]), "speed_contact_audit":s.get("speed_contact_audit",[]), "speed_diagnostics":a.get("speed_diagnostics",{}), "track_merge_history":s.get("track_merge_history",[]), "clip_range":{k:s.get(k) for k in ('clip_start_s','clip_end_s','session_start')},
                "provenance": a["provenance"],
                "count_comparison":a.get("count_comparison"), "interaction_candidates": a["events"], "pixel_interactions":a.get("pixel_interactions"),
                "near_misses": [e for e in a["events"] if e["status"] == "confirmed"]}
    buf = io.StringIO()
    fields = ["type", "object_id", "other_id", "other_class", "time_s", "median_mph", "fit_windows", "speed_source", "computed_mph", "speed_reason",
              "min_center_distance_m", "assumed_footprint_clearance_m", "collision_ttc_s", "sampled_pet_s", "status", "interaction_mode", "ttc_status", "pet_status", "pet_interval_low_s", "pet_interval_high_s"]
    w = csv.DictWriter(buf, fieldnames=fields)
    w.writeheader()
    for tid, sp in a["speeds"].items():
        w.writerow(dict(type="speed", object_id=tid, median_mph=sp["median_mph"], fit_windows=sp["samples"], status=sp["status"], speed_source=sp.get("source","computed"), computed_mph=sp.get("computed_mph",sp["median_mph"]), speed_reason=sp.get("reason",sp.get("assumption",""))))
    for e in a["events"]:
        m = e["metrics"]
        w.writerow(dict(type="interaction_candidate", object_id=e["cyclist_id"], other_id=e["other_id"],
            other_class=e["other_cls"], time_s=e["time_s"], min_center_distance_m=e["min_dist_m"],
            assumed_footprint_clearance_m=m["min_sampled_clearance_m"], collision_ttc_s=e["min_ttc_s"],
            sampled_pet_s=m["sampled_occupancy_pet_s"], status=e["status"], interaction_mode=e.get('mode','calibrated'),
            ttc_status=m.get('ttc',{}).get('status'),pet_status=m.get('pet',{}).get('status'),
            pet_interval_low_s=(m.get('pet',{}).get('interval_s') or [None,None])[0],
            pet_interval_high_s=(m.get('pet',{}).get('interval_s') or [None,None])[1]))
    return PlainTextResponse(buf.getvalue(), media_type="text/csv")


# Optional single-port hosting on an allocated HiPerGator compute node.
if os.getenv('CYCLESCOPE_SERVE_FRONTEND') == '1':
    from fastapi.staticfiles import StaticFiles
    frontend=Path(__file__).resolve().parents[1]/'frontend/dist'
    if not (frontend/'index.html').is_file():
        raise RuntimeError('Build the frontend before starting: cd cyclescope/frontend && npm run build')
    app.mount('/',StaticFiles(directory=frontend,html=True),name='frontend')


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
            result=subprocess.run(['ffmpeg','-v','error','-i',str(source),'-vf',f'select=eq(n\\,{frame})','-frames:v','1',str(path)],capture_output=True)
            if result.returncode or not path.exists():raise HTTPException(500,'Cannot decode review frame')
    return FileResponse(path,media_type='image/png')
