"""Read-only summaries of explicitly finished location reviews."""
import csv
import os
import hashlib
import tempfile
import json
import re
import threading
from collections import Counter
from datetime import datetime
from statistics import mean, median
from . import team_paths
from pathlib import Path
from . import camera_regions, coverage, gate_speed, library, current_speed_comparison, quality, site_inventory

_cache = {}
_guard = threading.RLock()
_refresh_locks = {}


def header_location(path):
    """Read the location prefix from the small state header without parsing tracks."""
    with Path(path).open('rb') as stream:
        header=stream.read(4096).decode('utf-8','ignore')
    match=re.search(r'"name"\s*:\s*("(?:\\.|[^"\\])*")',header)
    if not match:
        return None
    name=json.loads(match.group(1))
    if name.startswith('Timing lines · '):
        return name.split(' · ',1)[1]
    if ' · ' in name:
        return name.split(' · ',1)[0]
    match=re.match(r's\d+_(.+?)_\d{4}-\d{2}-\d{2}',name)
    return match.group(1).replace('_',' ').title() if match else None


def location_aliases(root,location):
    aliases={current_speed_comparison.normalized(location)}
    mapping=Path(root)/'manual/analysis/recording_durations.csv'
    if mapping.exists():
        with mapping.open() as stream:
            for row in csv.DictReader(stream):
                names={current_speed_comparison.normalized(row['location']),
                       current_speed_comparison.normalized(row['camera'])}
                if aliases & names:
                    aliases.update(names)
    return aliases


def cyclist_segments(root, state, cyclists):
    import cv2
    import numpy as np

    state = camera_regions.apply(root, state)
    regions = state.get('regions', (state.get('calibration') or {}).get('regions', [])) or []
    polygons = [(region['name'], np.asarray(region['points'], np.float32)) for region in regions]
    memberships = {name: set() for name, _ in polygons}
    for track in cyclists:
        points = [(float(row['foot_x']), float(row['foot_y']))
                  for row in gate_speed.speed_positions(track, state['meta']['fps'])
                  if not int(row.get('coasted', 0))]
        facility = track.get('facility')
        if facility and facility.casefold() not in ('unknown', 'unassigned'):
            saved_name = next((name for name in memberships if name.casefold() == facility.casefold()), facility)
            memberships.setdefault(saved_name, set()).add(track['id'])
        for name, polygon in polygons:
            if any(cv2.pointPolygonTest(polygon, point, False) >= 0 for point in points):
                memberships[name].add(track['id'])
    return {name: sorted(ids) for name, ids in memberships.items()}


def video_result(root, path, *, include_quality=True, state=None):
    stat = path.stat()
    region_file = camera_regions.path(root)
    region_revision = region_file.stat().st_mtime_ns if region_file.exists() else None
    timing=team_paths.config(root,'timing_gates.json')
    token = (stat.st_mtime_ns, stat.st_size, str(root), region_revision,
             timing.stat().st_mtime_ns if timing.exists() else None)
    with _guard:
        old = _cache.get(str(path))
        if old and old[0] == token and (not include_quality or old[2]):
            return old[1]
    state = state if state is not None else json.loads(path.read_text())
    active = [t for t in state.get('tracks', []) if not t.get('deleted') and not t.get('suppressed')]
    cyclists = [t for t in active if t['cls']=='cyclist']
    evidence=path.parent
    if os.getenv('CYCLESCOPE_ORANGE') and state.get('raw_snapshot'):
        local=Path(root)/'cyclescope/data/jobs'/path.parent.name
        if (local/state['raw_snapshot']).is_file():
            evidence=local
    score = quality.scorecard(evidence, state) if include_quality else None
    from . import speed_methods

    gate=gate_speed.config(root,state)
    manual=[]
    if gate:
        for track in cyclists:
            _,_,mph=speed_methods.manual_timing_pair(state,track,gate,path.parent)
            if mph is not None:
                manual.append(dict(track_id=track['id'],mph=mph))
    excel = library.summary(state)['count_comparison']
    row = dict(id=state['id'], name=state.get('name', state['id']),
               counts=dict(cyclist=len(cyclists)),
               segments=cyclist_segments(root,state,cyclists),manual_speeds=manual,
               cyclist_review=score.get('counts',{}).get('cyclist',{}) if score else {},
               speeds=current_speed_comparison.summarize(root, state),
               excel=excel, interval_start=excel.get('interval_start'),
               decisions=dict(Counter(state.get('decisions', {}).values())),
               interactions_pending=bool(state.get('analysis', {}).get('interactions_pending', True)),
               quality=score.get('review_scores') if score else None,
               quality_reason=score.get('baseline_reason', score.get('pending_reason')) if score else None,
               model_key=score.get('model_key') if score else None,
               review_classes=(state.get('review_completion') or {}).get('classes', []))
    with _guard:
        _cache[str(path)] = (token, row, include_quality)
    return row


def matches_time_of_day(brief, time_of_day):
    if time_of_day == 'all':return True
    value=(brief.get('count_comparison') or {}).get('interval_start')
    if not value:return False
    try:hour=datetime.fromisoformat(value.replace('Z','+00:00')).hour
    except (ValueError,TypeError):return False
    return (8<=hour<18) if time_of_day=='day' else (hour<8 or hour>=18)


def gis_sites(root, location):
    """Use the study crosswalk and keep GIS points distinct from camera positions."""
    ids = {site_id for site_id, names in coverage.STUDY_SITES.items() if location in names}
    aliases = Path(root) / coverage.ALIASES
    if aliases.exists():
        ids.update(json.loads(aliases.read_text())['aliases'].get(location, []))
    if not ids:
        return []
    return [dict(id=site['attributes']['ID'], name=site['attributes']['Name'], **site['coordinates'])
            for site in site_inventory.read_inventory(root)['sites']
            if site['attributes']['ID'] in ids and site['coordinates']]


def _indexed(data):
    return bool(os.getenv('CYCLESCOPE_ORANGE')) and Path(data)==Path(os.environ['CYCLESCOPE_ORANGE'])/'jobs' and (Path(data).parent/'team-list/seed.json').is_file()


def _selection(root,data,location):
    if _indexed(data):
        return sorted((row['id'],row) for row in library.team_rows(data) if row['location']==location)
    aliases=location_aliases(root,location)
    return [(p.parent.name,None) for p in sorted(Path(data).glob('*/state.json'))
            if (hint:=header_location(p)) is None or current_speed_comparison.normalized(hint) in aliases]


def _review_state(root,path,manifest):
    # Only immutable seed rows can use the workstation copy. Every shared
    # save writes a pending marker then publishes a per-recording summary.
    jid=path.parent.name
    index=path.parents[2]/'team-list'
    local=Path(root)/'cyclescope/data/jobs'/jid/'state.json'
    if jid in manifest and local.is_file() and not (index/(jid+'.json')).exists() and not (index/(jid+'.pending')).exists():
        raw=local.read_bytes()
        if hashlib.sha256(raw).hexdigest()==manifest[jid]['state.json']:
            return json.loads(raw)
    return json.loads(path.read_bytes())


def _queue_revision(root, data, location, include_speed_inventory):
    from . import speed_method_jobs, speed_methods

    def stamp(path):
        try:
            info=path.stat()
            return (info.st_mtime_ns,info.st_size)
        except FileNotFoundError:
            return None

    jobs=[]
    for jid,brief in _selection(root,data,location):
        folder=Path(data)/jid
        if brief is not None and not include_speed_inventory:
            jobs.append((brief,stamp(folder/'state.json')))
            continue
        jobs.append((jid,stamp(folder/'state.json'),stamp(folder/'speed-method-cache') if include_speed_inventory else None,
                     stamp(folder/'video.mp4'),stamp(folder/'interaction_frame_times.json')))
    configs=[*sorted((Path(root)/'cyclescope/config').glob('*.json')),
             *sorted(Path(__file__).parent.glob('*.py')),
             Path(root)/'manual/analysis/recording_durations.csv',
             speed_methods.RESEARCH/'split_manifest.json',
             speed_methods.RESEARCH/'round3/physical_marks.json',
             speed_methods.RESEARCH/'speed_review_checkpoint/development_website_predictions.json']
    if _indexed(data):
        configs.extend(Path(data).parent/'config'/name for name in ('timing_gates.json','camera_regions.json'))
    # Calculation state can change without producing a cache file (e.g. failed download).
    pending=None
    if include_speed_inventory:
        with speed_method_jobs._lock:
            pending=(sorted(speed_method_jobs._active), sorted(speed_method_jobs._errors))
    return hashlib.sha256(json.dumps((jobs,pending,[(str(path),stamp(path)) for path in configs],
                                      speed_method_jobs.versions() if include_speed_inventory else None),sort_keys=True).encode()).hexdigest()


def collect(root, data, location, time_of_day='all', segment=None, *,
            include_quality=True, include_speed_inventory=True,prefer_cached_overview=False,allow_stale=False,cache_only=False):
    options=dict(include_quality=include_quality,include_speed_inventory=include_speed_inventory,
                 prefer_cached_overview=prefer_cached_overview)
    if prefer_cached_overview:
        return _collect(root,data,location,time_of_day,segment,**options)
    identity=hashlib.sha256(json.dumps((location,time_of_day,segment,include_quality,include_speed_inventory)).encode()).hexdigest()
    folder=Path(data).parent/'location-queue-cache'
    if _indexed(data):
        folder=Path.home()/'.cache/cyclescope/xiangyan/location-queue-cache'
    path=folder/f'{identity}.json'
    if cache_only and not path.is_file():
        return None
    revision=_queue_revision(root,data,location,include_speed_inventory)
    try:
        cached=json.loads(path.read_text())
        if cached.get('revision')==revision:
            return cached['result']
        if allow_stale:
            saved=datetime.fromtimestamp(path.stat().st_mtime).isoformat(timespec='minutes')
            return {**cached['result'],'cached_snapshot':dict(as_of=saved,refreshing=True)}
    except (OSError,ValueError):
        pass
    if cache_only:
        return None
    with _guard:
        refresh_lock=_refresh_locks.setdefault(str(path),threading.Lock())
    with refresh_lock:
        revision=_queue_revision(root,data,location,include_speed_inventory)
        try:
            cached=json.loads(path.read_text())
            if cached.get('revision')==revision:
                return cached['result']
        except (OSError,ValueError):
            pass
        with team_paths.report_settings():
            result=_collect(root,data,location,time_of_day,segment,**options)
        if revision==_queue_revision(root,data,location,include_speed_inventory):
            try:
                folder.mkdir(exist_ok=True,parents=True)
                with tempfile.NamedTemporaryFile(mode='w',dir=folder,delete=False) as stream:
                    json.dump(dict(revision=revision,result=result),stream)
                Path(stream.name).replace(path)
            except OSError:
                pass
        return result


def _collect(root, data, location, time_of_day='all', segment=None, *,
            include_quality=True, include_speed_inventory=True,prefer_cached_overview=False):
    if (prefer_cached_overview and location=='Pleasant Hill Path' and time_of_day=='all'
            and segment is None and not include_quality and not include_speed_inventory):
        cached=cached_overview(root,location)
        if cached is not None:
            return cached
    ready=0; pending=0; reviewed=0
    rows=[]
    rider_rows=[]
    if include_speed_inventory:
        from . import location_speed_inventory
    manifest=json.loads((Path(data).parent/'initial.json').read_bytes()) if _indexed(data) else {}
    for jid,brief in _selection(root,data,location):
        path=Path(data)/jid/'state.json'
        state=None
        if brief is None:
            state=json.loads(path.read_bytes())
            brief=library.remember(path,state)
        if brief['location'] != location or brief.get('research_label_only'):
            continue
        if brief['status'] != 'ready':
            pending += 1
            continue
        ready += 1
        if brief['review_complete']:
            reviewed+=1
            if matches_time_of_day(brief,time_of_day):
                if state is None:state=_review_state(root,path,manifest)
                row=video_result(root,path,include_quality=include_quality,state=state)
                rows.append(row)
                if include_speed_inventory and row['counts']['cyclist']:
                    rider_rows.extend(location_speed_inventory.riders_for_video(root,path.parent,row,segment,state))
    segment_counts=Counter()
    region_file=camera_regions.path(root)
    if region_file.exists():
        seen_views=set()
        for entry in json.loads(region_file.read_text()):
            camera=entry['camera']
            view=tuple(camera.get('image_size', []))
            if camera.get('location')==location and view not in seen_views:
                seen_views.add(view)
                segment_counts.update({region['name']: 0 for region in entry['regions']})
    for row in rows:
        for name, ids in row['segments'].items():
            segment_counts[name] += len(ids)
    cyclist_quality = [row for row in rows if row['quality'] and 'cyclist' in row['quality']['per_class']]
    agreement = None
    if cyclist_quality:
        scores = [row['quality']['per_class']['cyclist'] for row in cyclist_quality]
        agreement = dict(quality.rate(**{key: sum(score[key] for score in scores) for key in ('tp','fp','fn')}),
                         videos=len(scores),
                         **{key: sum(row['cyclist_review'].get(key,0) for row in cyclist_quality)
                            for key in ('manually_added_active','removed','merged_away','reclassified_from','reclassified_to')})
    if segment:
        rows=[segment_result(row, segment) for row in rows]
    summary=aggregate(rows)
    if segment:
        rows=[row for row in rows if row['counts']['cyclist']]
    if include_speed_inventory:
        included=set(summary['included_ids'])
        speed_inventory=location_speed_inventory.summarize([r for r in rider_rows if r['video_id'] in included])
        # Operational review also covers partial/unmatched intervals excluded from aggregate statistics.
        exclusions={x['id']:x['reason'] for x in summary['excluded']}
        speed_inventory['review_only']=[dict(r,excluded_reason=exclusions.get(r['video_id'],'Outside aggregate intervals'))
                                        for r in rider_rows if r['video_id'] not in included]
    else:
        speed_inventory=None
    return dict(segments=[dict(name=name, cyclists=count) for name,count in sorted(segment_counts.items())],
                cyclist_agreement=agreement, selected_segment=segment,location=location,gis_sites=gis_sites(root,location), reviewed=reviewed, filtered_reviewed=len(rows), ready=ready, processing_or_failed=pending,
                aggregate=summary, speed_references=references(root,location), speed_inventory=speed_inventory,
                videos=rows, scope='Aggregates include complete source-linked study intervals without overlapping times. Counts sum reviewed identities; riders spanning adjacent clips can still appear twice.',
                quality_note='Assisted pipeline agreement with your edits, not independent detector accuracy or mAP.')


def cached_overview(root,location):
    cache_dir=Path(root)/'reports/location_review_results'
    candidates=sorted(cache_dir.glob('pleasant_hill_*.json'),key=lambda p:p.stat().st_mtime_ns)
    if not candidates:
        return None
    path=candidates[-1]
    snapshot=json.loads(path.read_text())
    if snapshot.get('location')!=location:
        return None
    snapshot_mtime=path.stat().st_mtime_ns
    changed=[]
    for video in snapshot.get('aggregate',{}).get('included_ids',[]):
        state=team_paths.shared('jobs',Path(root)/'cyclescope/data/jobs')/video/'state.json'
        if not state.is_file() or state.stat().st_mtime_ns>snapshot_mtime:
            changed.append(video)
    stamp=datetime.fromtimestamp(path.stat().st_mtime).isoformat(timespec='minutes')
    return {**snapshot,'cached_snapshot':dict(as_of=stamp,changed_video_ids=changed),
            'speed_inventory':None,'cyclist_agreement':None,'segments':[],
            'selected_segment':None,'gis_sites':[]}


def segment_result(row, segment):
    ids=set(row['segments'].get(segment, []))
    measurements=[measurement for measurement in row['speeds']['measurements'] if measurement['track_id'] in ids]
    speeds=dict(measurements=measurements, mean_mph=mean(m['mph'] for m in measurements) if measurements else None,
                speed_sample=len(measurements), without_speed=len(ids)-len(measurements),
                missing_details={tid:reason for tid,reason in row['speeds'].get('missing_details',{}).items() if int(tid) in ids},
                sources=dict(Counter(m['source'] for m in measurements)))
    return {**row, 'counts': {'cyclist': len(ids)}, 'speeds': speeds,
            'manual_speeds':[m for m in row.get('manual_speeds',[]) if m['track_id'] in ids]}



def aggregate(rows):
    """Combine comparable disjoint intervals; withhold every overlapping pair."""
    spans=[]; excluded=[]
    for row in rows:
        excel=row['excel']
        if not excel.get('comparable'):
            excluded.append(dict(id=row['id'],reason=excel.get('reason') or 'No matching Excel count interval could be established.'))
            continue
        try:
            start=datetime.fromisoformat(excel['interval_start'])
            # Normalize offsets for comparisons without mixing aware/naive clocks.
            start=start.timestamp() if start.tzinfo else (start-datetime(1970,1,1)).total_seconds()
            end=start+excel['interval_minutes']*60
            spans.append((start,end,row))
        except (ValueError,KeyError,TypeError):
            excluded.append(dict(id=row['id'],reason='Study interval time is unavailable.'))
    overlapping=set()
    for i,(start,end,row) in enumerate(spans):
        for other_start,other_end,other in spans[i+1:]:
            if start<other_end and other_start<end:
                overlapping.update((row['id'],other['id']))
    selected=[]
    for start,end,row in spans:
        if row['id'] in overlapping:
            excluded.append(dict(id=row['id'],reason='Overlaps another reviewed study interval; excluded to avoid double counting.'))
        else:selected.append(row)
    values=[m['mph'] for row in selected for m in row['speeds'].get('measurements',[])]
    manual=[m['mph'] for row in selected for m in row.get('manual_speeds',[])]
    current=sum(row['counts'].get('cyclist',0) for row in selected)
    expected=sum(row['excel']['expected_cyclists'] for row in selected)
    return dict(included_ids=[r['id'] for r in selected],excluded=excluded,
                coverage_warnings=[dict(id=r['id'],message=r['excel']['coverage_warning']) for r in selected if r['excel'].get('coverage_warning')],
                videos=len(selected),hours=sum(r['excel']['interval_minutes']/60 for r in selected),
                cyclists=current if selected else None,excel_cyclists=expected if selected else None,
                count_difference=current-expected if selected else None,
                pedestrians=sum(r['counts'].get('person',0) for r in selected) if selected else None,
                mean_mph=mean(values) if values else None,median_mph=median(values) if values else None,
                manual_mean_mph=mean(manual) if manual else None,manual_sample=len(manual),
                speed_sample=len(values),without_speed=sum(r['speeds'].get('without_speed',0) for r in selected),
                speed_sources=dict(sum((Counter(r['speeds'].get('sources',{})) for r in selected),Counter())))


def references(root,location):
    # Same exact-unit reference dataset and candidate aliases as the Overview.
    from . import repository
    from speed_site_screen import CANDIDATES
    path=Path(root)/'vision3/best/test_colonial/exp_results/speed_reference_readiness_20261023/all_reference_records.csv'
    if not path.exists():return []
    groups={};facilities={}
    with path.open() as stream:
        for record in csv.DictReader(stream):
            street=record['street']
            if location==street or location in CANDIDATES.get(street,[]):
                groups.setdefault(street,[]).append(float(record['recomputed_mph']))
                facilities.setdefault(street,set()).add(record.get('facility','Unknown'))
    return [dict(location=street,mean_mph=mean(values),sample=len(values),
                 facilities=sorted(facilities[street]),source=str(path.relative_to(root)),mapping='candidate_alias_not_verified',
                 scope='Whole workbook reference group; not matched riders or the same reviewed time intervals.')
            for street,values in sorted(groups.items())]
