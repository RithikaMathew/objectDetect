"""Fresh per-video cyclist gate speeds; historical exports are kept separate."""
import csv,json,math,re,threading
from collections import Counter
from pathlib import Path
from . import gate_speed,invalid_marks,library
_cache={}
_guard=threading.RLock()


def normalized(value):return re.sub(r'[^a-z0-9]','',value.lower())


def summarize(root,state):
    tracks=[t for t in state.get('tracks',[]) if t['cls']=='cyclist' and not t.get('deleted') and not t.get('suppressed')]
    # Reuse production gate-speed formulas, never stale saved analysis or interaction inference.
    subset={**state,'tracks':tracks};out=dict(speeds={},speed_status={})
    gate_speed.apply(root,subset,out)
    values=[];sources=Counter();missing=Counter();measurements=[];missing_details={}
    for t in tracks:
        tid=str(t['id']);speed=out['speeds'].get(tid);override=state.get('speed_overrides',{}).get(tid)
        if override is not None:speed=dict(median_mph=override['mph'],source='reviewed_override')
        value=speed.get('median_mph') if speed else None
        if isinstance(value,(int,float)) and math.isfinite(value) and value>=0:
            values.append(value);sources[speed['source']]+=1
            measurement=dict(track_id=t['id'],mph=value,source=speed['source'])
            exposure=invalid_marks.reference_exposure(state['id'],t)
            if exposure:
                measurement.update(manual_reference_provenance=exposure,independent_manual_reference=False)
            measurements.append(measurement)
        else:
            detail=out['speed_diagnostics'].get(tid,{})
            missing[detail.get('code','unavailable')]+=1
            missing_details[tid]=detail.get('reason') or out['speed_status'].get(tid,'No usable crossing speed')
    return dict(id=state['id'],name=state['name'],review_complete=library.summary(state)['review_complete'],
        active_cyclist_tracks=len(tracks),speed_sample=len(values),mean_mph=sum(values)/len(values) if values else None,
        sources=dict(sources),missing_reasons=dict(missing),missing_details=missing_details,without_speed=len(tracks)-len(values),measurements=measurements,
        clip_start_s=state.get('clip_start_s'),clip_end_s=state.get('clip_end_s'),
        source_video=state.get('remote_source',{}).get('path'),
        method='Current production gate-speed calculation plus saved speed overrides; cyclist tracks only. No assisted-path mph or historical export values.')


def collect(root,data,location):
    root,data=Path(root),Path(data);aliases={normalized(location)}
    mapping=root/'manual/analysis/recording_durations.csv'
    if mapping.exists():
        with mapping.open() as f:
            for r in csv.DictReader(f):
                if aliases & {normalized(r['location']),normalized(r['camera'])}:
                    aliases.update((normalized(r['location']),normalized(r['camera'])))
    jobs=[]
    for path in sorted(data.glob('*/state.json')):
        brief=library.read(path)
        if normalized(brief['location']) not in aliases or brief['status']!='ready' or brief.get('research_label_only'):continue
        stat=path.stat();key=(str(path),stat.st_mtime_ns,stat.st_size,str(root))
        with _guard:row=_cache.get(key)
        if row is None:
            row=summarize(root,json.loads(path.read_text()))
            with _guard:
                # Retain only the latest version of each job.
                for k in list(_cache):
                    if k[0]==str(path):_cache.pop(k)
                _cache[key]=row
        jobs.append(row)
    jobs.sort(key=lambda r:(-sum(r['sources'].get(k,0) for k in ('reviewed_gate_contacts','reviewed_override')),-r['speed_sample'],r['name']))
    return dict(location=location,jobs=jobs,n_definition='Number of active cyclist track IDs with a usable crossing speed or explicit speed override, not hours or all detected cyclists.',
        scope='Per video; no pooled site mean because uploaded clips/hours can overlap and contain the same riders.',
        updated_from='Current state files; cached summaries invalidate whenever saved annotations change.')
