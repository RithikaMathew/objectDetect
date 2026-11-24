"""Source-linked workbook hour counts versus current active cyclist tracks."""
import hashlib
import json
from functools import lru_cache
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]


@lru_cache(maxsize=16)
def manifest(path,mtime,size):
    data=Path(path).read_bytes()
    return json.loads(data),hashlib.sha256(data).hexdigest()


def summarize(state):
    cyclists=[t for t in state.get('tracks',[]) if t.get('cls')=='cyclist' and not t.get('deleted') and not t.get('suppressed')]
    out=dict(current_cyclist_tracks=len(cyclists),reviewed_cyclist_tracks=sum(bool(t.get('reviewed'))for t in cyclists),
        manually_added_cyclist_tracks=sum(t.get('source')=='manual' for t in cyclists),expected_cyclists=None,
        difference=None,comparable=False,interval_start=None,workbook_sources=[],
        note='Current counts are active cyclist track IDs after your edits; split IDs and missed riders can still affect the total. Opened/reviewed IDs are not a completeness check.')
    remote=state.get('remote_source') or {};name=remote.get('manifest','')
    if not name:
        out['reason']='No source-linked Excel hour count is available for this video.';return out
    path=Path(name)
    if not path.is_absolute():path=ROOT/path
    if not path.exists() and 'reports/positive_cyclist_hours/' in name:path=ROOT/name[name.index('reports/positive_cyclist_hours/'):]
    try:
        if not path.resolve().is_relative_to((ROOT/'reports/positive_cyclist_hours').resolve()):raise ValueError('Unrecognized count source')
        stat=path.stat();data,digest=manifest(str(path),stat.st_mtime_ns,stat.st_size)
        if remote.get('manifest_sha256') and digest!=remote['manifest_sha256']:raise ValueError('Count manifest fingerprint does not match the saved source')
        matches=[r for r in data['hours'] if r.get('source_path')==remote.get('path') and r.get('hour')==remote.get('hour')]
        if len(matches)!=1:raise ValueError('No unique source-and-hour match in the count manifest')
        row=matches[0];expected=int(row['study_bicycles'])
        if expected<0 or row.get('study_interval_count')!=4:raise ValueError('Complete nonnegative hourly count unavailable')
        out.update(expected_cyclists=expected,interval_start=row['hour'],workbook_sources=[p for p in data.get('source_sha256',{}) if p.lower().endswith(('.xls','.xlsx'))],clock_alignment=remote.get('clock_alignment','unverified'))
        duration=(state.get('meta') or {}).get('selected_duration_s')
        if duration is None and state.get('clip_end_s') is not None:duration=state['clip_end_s']-state.get('clip_start_s',0)
        out['comparable']=state.get('status')=='ready' and float(state.get('clip_start_s') or 0)==0 and duration is not None and abs(float(duration)-3600)<=60
        out['difference']=len(cyclists)-expected if out['comparable'] else None
        out['reason']='Excel hour matched by source file and nominal recording hour; camera clock alignment remains unverified.' if out['comparable'] else 'Excel count covers the full hour; this video is incomplete, shorter, or still processing. No proportional count is invented.'
    except (OSError,ValueError,KeyError,TypeError) as exc:out['reason']=str(exc)
    return out
