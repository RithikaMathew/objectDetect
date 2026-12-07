"""Small, cached library summaries; no track arrays sent to the library."""
import json
from . import count_comparison, invalid_marks
import re
import threading
from pathlib import Path

_cache={}
_guard=threading.RLock()


def location(state):
    if state.get('camera_view_name'):return state['camera_view_name']
    source=state.get('remote_source',{}).get('path','')
    found=re.search(r'MioVision Video/([^/]+)/',source)
    if found:return found.group(1)
    name=state.get('name','')
    if name.startswith('Timing lines · '):return name.split(' · ')[1]
    if ' · ' in name:return name.split(' · ')[0]
    found=re.match(r's\d+_(.+?)_\d{4}-\d{2}-\d{2}',name)
    if found:return found.group(1).replace('_',' ').title()
    return 'Other videos'


def summary(state):
    active=[t for t in state.get('tracks',[]) if not t.get('deleted') and not t.get('suppressed')]
    invalid_pending=bool(invalid_marks.unresolved(state))
    return dict(recording_clock=(state.get('remote_source') or {}).get('interval_start') or (state.get('remote_source') or {}).get('hour') or state.get('session_start'),count_comparison=count_comparison.summarize(state),research_purpose=state.get('research_purpose'),research_label_only=state.get('research_label_only',False),
        error=state.get('error'),id=state.get('id'),name=state.get('name'),location=location(state),status=state.get('status'),progress=state.get('progress',0),
        processing_target=state.get('processing_target','local'),remote={k:state.get('remote',{}).get(k) for k in ('job_id','phase','connection_error')},
        clip_start_s=state.get('clip_start_s',0),clip_end_s=state.get('clip_end_s'),
        review_complete=bool(state.get('review_completion')) and state.get('status')=='ready' and not invalid_pending,
        invalid_mark_review_pending=invalid_pending,
        reviewed_objects=sum(bool(t.get('reviewed'))for t in active),total_objects=len(active))


def remember(path,state):
    path=Path(path)
    with _guard:
        stat=path.stat();row=summary(state);row['modified_at']=stat.st_mtime;row['uploaded_at']=getattr(path.parent.stat(),'st_birthtime',path.parent.stat().st_mtime);_cache[str(path)]=((stat.st_mtime_ns,stat.st_size),row)
        return row


def read(path):
    path=Path(path)
    with _guard:
        stat=path.stat();token=(stat.st_mtime_ns,stat.st_size);entry=_cache.get(str(path))
        if entry and entry[0]==token:return dict(entry[1])
        return remember(path,json.loads(path.read_text()))
