"""Small, cached library summaries; no track arrays sent to the library."""
import json
from . import count_comparison, invalid_marks
import re
import threading
import tempfile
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
    stat=path.stat()
    token=(stat.st_mtime_ns,stat.st_size)
    with _guard:
        entry=_cache.get(str(path))
        if entry and entry[0]==token:
            return dict(entry[1])
    folder=path.parent.parent.parent/'library-summary-cache'
    cache=folder/f'{path.parent.name}.json'
    version=[token[0],token[1],Path(__file__).stat().st_mtime_ns,
             invalid_marks.REGISTRY.stat().st_mtime_ns]
    try:
        stored=json.loads(cache.read_text())
        if stored['version']==version and stored['source']==str(path):
            with _guard:
                _cache[str(path)]=(token,stored['summary'])
            return dict(stored['summary'])
    except (OSError,ValueError,KeyError):
        pass
    state=json.loads(path.read_text())
    row=summary(state)
    row.update(modified_at=stat.st_mtime,uploaded_at=path.parent.stat().st_birthtime
               if hasattr(stat,'st_birthtime') else path.parent.stat().st_mtime)
    current=path.stat()
    if (current.st_mtime_ns,current.st_size)==token:
        with _guard:
            _cache[str(path)]=(token,row)
        try:
            folder.mkdir(exist_ok=True)
            with tempfile.NamedTemporaryFile(mode='w',dir=folder,delete=False) as stream:
                json.dump(dict(version=version,source=str(path),summary=row),stream)
            Path(stream.name).replace(cache)
        except OSError:
            pass
    return dict(row)


def header_status(path):
    """Read top-level status before the large track arrays in normal job files."""
    with Path(path).open('rb') as stream:
        header=stream.read(4096).decode('utf-8',errors='ignore')
    decoder=json.JSONDecoder()
    header=header.lstrip()
    if not header.startswith('{'):
        return None
    header=header[1:].lstrip()
    try:
        while header:
            key,end=decoder.raw_decode(header)
            field=header[end:].lstrip()
            if not field.startswith(':'):
                return None
            field=field[1:].lstrip()
            if key=='tracks':
                return None
            value,end=decoder.raw_decode(field)
            if key=='status':
                return value if isinstance(value,str) else None
            remainder=field[end:].lstrip()
            if not remainder.startswith(','):
                return None
            header=remainder[1:].lstrip()
    except ValueError:
        return None
    return None


def team_rows(data):
    """The immutable seed plus per-video changes avoids downloading all review JSON."""
    folder=data.parent/'team-list'
    rows=json.loads((folder/'seed.json').read_bytes())
    dirty=set()
    for entry in folder.iterdir():
        if entry.name.startswith('.') or len(entry.stem)!=10 or not entry.stem.isalnum():
            continue
        if entry.suffix=='.json':
            rows[entry.stem]=json.loads(entry.read_bytes())
        elif entry.suffix=='.pending':
            dirty.add(entry.stem)
    for jid in dirty:
        path=data/jid/'state.json'
        if path.is_file():
            rows[jid]=read(path)
    return sorted(rows.values(),key=lambda row:row['modified_at'],reverse=True)
