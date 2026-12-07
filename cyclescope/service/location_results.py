"""Read-only summaries of explicitly finished location reviews."""
import csv
import json
import threading
from collections import Counter
from datetime import datetime
from statistics import mean, median
from pathlib import Path
from . import camera_regions, coverage, gate_speed, library, current_speed_comparison, quality, site_inventory

_cache = {}
_guard = threading.RLock()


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


def video_result(root, path):
    stat = path.stat()
    region_file = camera_regions.path(root)
    region_revision = region_file.stat().st_mtime_ns if region_file.exists() else None
    token = (stat.st_mtime_ns, stat.st_size, str(root), region_revision)
    with _guard:
        old = _cache.get(str(path))
        if old and old[0] == token:
            return old[1]
    state = json.loads(path.read_text())
    active = [t for t in state.get('tracks', []) if not t.get('deleted') and not t.get('suppressed')]
    cyclists = [t for t in active if t['cls']=='cyclist']
    score = quality.scorecard(path.parent, state)
    excel = library.summary(state)['count_comparison']
    row = dict(id=state['id'], name=state.get('name', state['id']),
               counts=dict(cyclist=len(cyclists)),
               segments=cyclist_segments(root,state,cyclists),
               cyclist_review=score.get('counts',{}).get('cyclist',{}),
               speeds=current_speed_comparison.summarize(root, state),
               excel=excel, interval_start=excel.get('interval_start'),
               decisions=dict(Counter(state.get('decisions', {}).values())),
               interactions_pending=bool(state.get('analysis', {}).get('interactions_pending', True)),
               quality=score.get('review_scores'), quality_reason=score.get('baseline_reason', score.get('pending_reason')),
               model_key=score.get('model_key'),
               review_classes=(state.get('review_completion') or {}).get('classes', []))
    with _guard:
        _cache[str(path)] = (token, row)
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


def collect(root, data, location, time_of_day='all', segment=None):
    paths=[]; ready=0; pending=0; reviewed=0
    for path in sorted(Path(data).glob('*/state.json')):
        brief=library.read(path)
        if brief['location'] != location or brief.get('research_label_only'):
            continue
        if brief['status'] != 'ready':
            pending += 1
            continue
        ready += 1
        if brief['review_complete']:
            reviewed+=1
            if matches_time_of_day(brief,time_of_day):paths.append(path)
    rows=[video_result(root, path) for path in paths]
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
    from . import location_speed_inventory
    speed_inventory=location_speed_inventory.collect(root,data,rows,summary['included_ids'],segment)
    return dict(segments=[dict(name=name, cyclists=count) for name,count in sorted(segment_counts.items())],
                cyclist_agreement=agreement, selected_segment=segment,location=location,gis_sites=gis_sites(root,location), reviewed=reviewed, filtered_reviewed=len(rows), ready=ready, processing_or_failed=pending,
                aggregate=summary, speed_references=references(root,location), speed_inventory=speed_inventory,
                videos=rows, scope='Aggregates include complete source-linked study intervals without overlapping times. Counts sum reviewed identities; riders spanning adjacent clips can still appear twice.',
                quality_note='Assisted pipeline agreement with your edits, not independent detector accuracy or mAP.')


def segment_result(row, segment):
    ids=set(row['segments'].get(segment, []))
    measurements=[measurement for measurement in row['speeds']['measurements'] if measurement['track_id'] in ids]
    speeds=dict(measurements=measurements, mean_mph=mean(m['mph'] for m in measurements) if measurements else None,
                speed_sample=len(measurements), without_speed=len(ids)-len(measurements),
                missing_details={tid:reason for tid,reason in row['speeds'].get('missing_details',{}).items() if int(tid) in ids},
                sources=dict(Counter(m['source'] for m in measurements)))
    return {**row, 'counts': {'cyclist': len(ids)}, 'speeds': speeds}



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
    current=sum(row['counts'].get('cyclist',0) for row in selected)
    expected=sum(row['excel']['expected_cyclists'] for row in selected)
    return dict(included_ids=[r['id'] for r in selected],excluded=excluded,
                coverage_warnings=[dict(id=r['id'],message=r['excel']['coverage_warning']) for r in selected if r['excel'].get('coverage_warning')],
                videos=len(selected),hours=sum(r['excel']['interval_minutes']/60 for r in selected),
                cyclists=current if selected else None,excel_cyclists=expected if selected else None,
                count_difference=current-expected if selected else None,
                pedestrians=sum(r['counts'].get('person',0) for r in selected) if selected else None,
                mean_mph=mean(values) if values else None,median_mph=median(values) if values else None,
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
