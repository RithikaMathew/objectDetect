"""Source-linked workbook hour counts versus current active cyclist tracks."""
import hashlib
import json
import math
from functools import lru_cache
from pathlib import Path

QUARTER_SHORTFALL_TOLERANCE_S=2.0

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
        quarter=data.get('schema')=='positive_quarters_v1'
        if quarter:
            matches=[r for r in data['intervals'] if r.get('source_path')==remote.get('path') and r.get('interval_start')==remote.get('interval_start') and r.get('interval_end')==remote.get('interval_end')]
        else:
            matches=[r for r in data['hours'] if r.get('source_path')==remote.get('path') and r.get('hour')==remote.get('hour')]
        if len(matches)!=1:raise ValueError('No unique source-and-interval match in the count manifest')
        row=matches[0];expected=int(row['study_bicycles']);minutes=15 if quarter else 60
        if expected<0 or row.get('study_interval_count')!=(1 if quarter else 4):raise ValueError('Complete nonnegative interval count unavailable')
        if quarter:
            from datetime import datetime
            span=(datetime.fromisoformat(row['interval_end'])-datetime.fromisoformat(row['interval_start'])).total_seconds()
            if span!=900 or row.get('source_window')!=remote.get('source_window'):raise ValueError('Quarter-hour source selection mismatch')
        out.update(expected_cyclists=expected,interval_start=row['interval_start'] if quarter else row['hour'],interval_minutes=minutes,workbook_sources=[p for p in data.get('source_sha256',{}) if p.lower().endswith(('.xls','.xlsx'))],clock_alignment=remote.get('clock_alignment','unverified'))
        duration=(state.get('meta') or {}).get('selected_duration_s')
        if duration is None and state.get('clip_end_s') is not None:duration=state['clip_end_s']-state.get('clip_start_s',0)
        duration=float(duration) if duration is not None else None
        truncated=float(((state.get('meta') or {}).get('source_window') or {}).get('truncated_end_s',0))
        if duration is not None and (not math.isfinite(duration) or duration<=0):raise ValueError('Video duration is invalid; Excel count exists but coverage cannot be checked.')
        if not math.isfinite(truncated) or truncated<0:raise ValueError('Video coverage metadata is invalid; Excel count exists but coverage cannot be checked.')
        shortfall=max(0.,minutes*60-duration,truncated) if duration is not None else None
        tolerance=QUARTER_SHORTFALL_TOLERANCE_S if quarter else 60
        out.update(coverage_shortfall_s=shortfall,coverage_tolerance_s=tolerance,coverage_warning=None)
        out['comparable']=state.get('status')=='ready' and float(state.get('clip_start_s') or 0)==0 and duration is not None and shortfall<=tolerance and duration-minutes*60<=(1 if quarter else 60)
        out['difference']=len(cyclists)-expected if out['comparable'] else None
        label='15-minute interval' if quarter else 'hour'
        if out['comparable']:
            out['reason']=f'Excel {label} matched by source file and nominal recording time; camera clock alignment remains unverified.'
            if shortfall>0:
                out['coverage_warning']=f'Video coverage is {shortfall:.3f} seconds short of the Excel {label}. Compared within the {tolerance:g}-second coverage tolerance; an event in the missing time could affect the count. Counts are not prorated.'
        elif state.get('status')!='ready':out['reason']='Excel count available; video processing is not complete.'
        elif duration is None:out['reason']='Excel count available; video duration is unknown, so coverage cannot be checked.'
        elif float(state.get('clip_start_s') or 0)!=0:out['reason']='Excel count available; this video starts inside the study interval, so the full-interval count difference is withheld.'
        elif shortfall>tolerance:out['reason']=f'Excel count available; video coverage is {shortfall:.3f} seconds short of the {label}, exceeding the {tolerance:g}-second tolerance. Count difference is withheld.'
        else:out['reason']=f'Excel count available; video duration exceeds the matched {label}. Count difference is withheld.'

    except (OSError,ValueError,KeyError,TypeError) as exc:out['reason']=str(exc)
    return out
