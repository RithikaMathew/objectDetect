"""Append-only human research annotations; never detector or calibration edits."""
from datetime import datetime, timezone
import json
import math
from . import team_paths
from pathlib import Path
import random
import re
import subprocess
import uuid
from .independent import exclusive, sha


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,160}', value):
        raise ValueError('Invalid identifier')
    return value


def event(folder, value):
    folder.mkdir(parents=True, exist_ok=True)
    result = {**value, 'saved': datetime.now(timezone.utc).isoformat(), 'id': uuid.uuid4().hex}
    exclusive(folder / (result['id'] + '.json'), result)
    return result


def events(folder):
    return sorted((json.loads(p.read_text()) for p in folder.glob('[!.]*.json')), key=lambda r: (r['saved'], r['id']))


def audit(root, run=None):
    base = Path(root) / 'reports/timing_lines/facility_media'
    paths = [base / identifier(run)] if run else sorted(base.glob('*'), reverse=True)
    for folder in paths:
        if (folder / 'audit.json').is_file():
            receipt = json.loads((folder / ('_FAILED' if (folder / '_FAILED').exists() else '_SUCCESS')).read_text())
            if sha(folder / 'audit.json') != receipt['output_hashes']['audit.json']:
                raise ValueError('Facility inventory hash mismatch')
            return folder, json.loads((folder / 'audit.json').read_text())
    raise FileNotFoundError('Run tools.audit_facility_media first')


def facility_catalog(root, run=None, session='primary'):
    identifier(session)
    folder, data = audit(root, run)
    rows = data['riders']
    repeat = set(random.Random(20261118).sample(sorted(r['encounter_id'] for r in rows), max(1, math.ceil(len(rows) / 5))))
    labels = events(team_paths.sessions(folder/'labels','facility_media/'+folder.name+'/labels') / session)
    latest = {r['encounter_id']: r for r in labels}
    clean = []
    for r in rows:
        if session != 'primary' and r['encounter_id'] not in repeat:
            continue
        clean.append({k: r[k] for k in ('encounter_id', 'stream', 'site', 'source_clip', 'media_status',
                     'contact_proxy', 'samples', 'reference_facilities')} | {'label': latest.get(r['encounter_id'])})
    return dict(run_id=folder.name, session=session, riders=clean, repeat_seed=20261118,
                repeat_rule='Fixed 20% of all identities, selected before labeling; use a new session for repeats or a second annotator.',
                note='Speeds and previous-session answers hidden. No labels are inferred from media availability.')


def save_facility(root, run, session, value):
    folder, data = audit(root, run); identifier(session)
    rider = next((r for r in data['riders'] if r['encounter_id'] == value.get('encounter_id')), None)
    if not rider: raise ValueError('Unknown rider')
    if session != 'primary':
        allowed = {r['encounter_id'] for r in facility_catalog(root, run, session)['riders']}
        if rider['encounter_id'] not in allowed: raise ValueError('Rider outside repeat design')
    annotator = str(value.get('annotator', '')).strip()
    allow_draft=value.get('allow_draft') is True
    missing=[]
    if not annotator and not allow_draft:missing.append('Annotator required')
    choice = value.get('in_timed_facility')
    if choice not in ('yes','no','ambiguous','cannot_see','',None):raise ValueError('Invalid facility judgment')
    if not choice:missing.append('Choose Yes, No, Ambiguous or Cannot see')
    actual = str(value.get('actual_facility', '')).strip()
    if choice == 'yes' and actual not in rider['reference_facilities']:
        missing.append('Choose the matching actual facility')
    viewed = value.get('viewed_samples', [])
    if not isinstance(viewed, list) or any(type(i) is not int or not 0 <= i < len(rider['samples']) or
                                          not rider['samples'][i]['local_media'] for i in viewed):
        raise ValueError('Only available sample frames can be recorded as viewed')
    if not allow_draft and choice in ('yes', 'no') and (rider['media_status'] != 'available' or set(viewed) != set(range(len(rider['samples'])))):
        missing.append('View all evidence samples; partial/missing media needs Ambiguous or Cannot see')
    if missing and not allow_draft:raise ValueError('; '.join(missing))
    complete=not missing
    return event(team_paths.sessions(folder/'labels','facility_media/'+folder.name+'/labels') / session, dict(encounter_id=rider['encounter_id'], session=session,
        annotator=annotator, blind_to_speed=value.get('blind_to_speed') if type(value.get('blind_to_speed')) is bool else None,
        speeds_hidden_in_interface=True,blinding_basis='Review interface hides speeds; prior reviewer exposure not assessed',
        in_timed_facility=choice, actual_facility=actual,
        facility_status={'yes':'matched', 'no':'excluded', 'ambiguous':'ambiguous', 'cannot_see':'unknown'}[choice] if complete else 'unknown',
        record_status='complete' if complete else 'draft',completion_requirements=missing,
        review_coverage='all_samples_viewed' if set(viewed)==set(range(len(rider['samples']))) else 'partial_or_unrecorded',
        completion_basis='facility_selections' if allow_draft else 'legacy_full_review_requirements',
        reason=str(value.get('reason','')).strip(), viewed_samples=sorted(set(viewed)),
        evidence=[rider['samples'][i] for i in sorted(set(viewed))], contact_proxy=rider['contact_proxy'],
        source_inventory_sha256=sha(folder / 'audit.json'), polygon_crosscheck='not_performed'))


def clip_catalog(root):
    base = Path(root) / 'vision3/best/test_colonial/exp_results/scale_validation'
    for folder in sorted(base.glob('*'), reverse=True):
        if (folder / 'requests.json').exists() and (folder / 'cyclist_clip_index.csv').exists() and (folder / '_SUCCESS').exists():
            rows = json.loads((folder / 'requests.json').read_text())
            return folder, rows
    raise FileNotFoundError('No extracted cyclist clips')


def media_clip(root, run, clip_id):
    identifier(run); identifier(clip_id)
    folder = Path(root) / 'vision3/best/test_colonial/exp_results/scale_validation' / run
    rows = json.loads((folder / 'requests.json').read_text())
    row = next((r for r in rows if r['clip_id'] == clip_id), None)
    if not row: raise ValueError('Unknown source clip')
    path = folder / 'clips' / (clip_id + '.mp4')
    expected = json.loads((folder / '_SUCCESS').read_text())['hashes'][path.name]
    if not path.is_file():
        path=team_paths.shared(Path('study-media')/run/path.name,path)
    if sha(path) != expected: raise ValueError('Source clip hash mismatch')
    return path, row


def timeline(path):
    probe = json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0',
        '-show_frames','-show_entries','stream=width,height:frame=best_effort_timestamp_time','-of','json',str(path)], text=True))
    return dict(width=probe['streams'][0]['width'], height=probe['streams'][0]['height'],
                pts_s=[float(f['best_effort_timestamp_time']) for f in probe['frames']])


def frame(path, index, destination):
    destination.parent.mkdir(parents=True, exist_ok=True)
    if not destination.exists():
        result = subprocess.run(['ffmpeg','-v','error','-i',str(path),'-vf',f'select=eq(n\\,{index})',
                                 '-frames:v','1',str(destination)], capture_output=True)
        if result.returncode or not destination.exists(): raise ValueError('Cannot decode source frame')
    return destination


def finite(value):
    if type(value) not in (int, float) or not math.isfinite(value): raise ValueError('Finite number required')
    return float(value)


def point(p, meta):
    if not isinstance(p, list) or len(p) != 2: raise ValueError('Two image coordinates required')
    x, y = map(finite, p)
    if not 0 <= x < meta['width'] or not 0 <= y < meta['height']: raise ValueError('Point outside frame')
    return [x, y]


def gate(value, meta):
    key = {k: str(value.get(k, 'unknown')).strip() or 'unknown' for k in
           ('site','camera_session','facility','lane','direction','gate_id')}
    identifier(key['gate_id'])
    lines = []
    for line in value.get('lines', []):
        points = [point(p, meta) for p in line.get('points', [])]
        if len(points) != 2 or math.dist(*points) < 3: raise ValueError('Each line needs two distinct endpoints')
        lines.append(dict(id=identifier(line['id']), points=points))
    if len(lines) < 2 or len({r['id'] for r in lines}) != len(lines): raise ValueError('At least two uniquely named lines required')
    if len({tuple(sorted(map(tuple, r['points']))) for r in lines}) != len(lines): raise ValueError('Duplicate gate lines')
    identity = value.get('line_identity', 'unknown'); geometry = value.get('geometric_consistency','not_tested')
    if identity not in ('unknown','supported','confirmed_by_source') or geometry not in ('not_tested','consistent','inconsistent'):
        raise ValueError('Invalid gate evidence status')
    identity_source=str(value.get('line_identity_source','')).strip()
    geometry_method=str(value.get('geometry_method','')).strip()
    if identity!='unknown' and not identity_source: raise ValueError('Line-identity evidence required')
    if geometry!='not_tested' and not geometry_method: raise ValueError('Document the relative-geometry test')
    distances = []
    for i, raw in enumerate(value.get('distances', [])):
        feet = raw.get('feet')
        if feet in ('', None): distances.append(None); continue
        feet = finite(feet)
        if feet <= 0: raise ValueError('Distance must be positive')
        status = raw.get('measurement_status', 'method_undocumented')
        entry = raw.get('entry_status', 'asserted_by_source')
        if status not in ('unknown','method_undocumented','measured_by_source_method_documented','independently_measured_by_us'):
            raise ValueError('Invalid measurement status')
        if entry not in ('unknown','asserted_by_source','entry_confirmed_by_source'): raise ValueError('Invalid entry status')
        source = str(raw.get('source','')).strip(); method = str(raw.get('method','')).strip()
        if not source: raise ValueError('Distance source required')
        if status in ('measured_by_source_method_documented','independently_measured_by_us') and not method:
            raise ValueError('Document the measurement method')
        uncertainty = raw.get('uncertainty_ft')
        uncertainty = None if uncertainty in ('', None) else finite(uncertainty)
        if uncertainty is not None and not 0 <= uncertainty < feet: raise ValueError('Invalid distance uncertainty')
        distances.append(dict(feet=feet, source=source, method=method, entry_status=entry,
                              measurement_status=status, uncertainty_ft=uncertainty))
    if len(distances) != len(lines)-1: raise ValueError('Provide a distance entry (or blank) per consecutive line pair')
    return {**key, 'lines':lines, 'distances':distances, 'line_identity':identity, 'geometric_consistency':geometry,
            'line_identity_source':identity_source,'geometry_method':geometry_method}


def crossing(value, line, meta):
    before, after = value.get('frame_before'), value.get('frame_after')
    pts = meta['pts_s']
    if any(type(f) is not int or not 0 <= f < len(pts) for f in (before, after)) or after <= before:
        raise ValueError('Ordered valid frame bracket required')
    if pts[after]<=pts[before]:raise ValueError('Crossing requires increasing decoded timestamps')
    a, b = [point(value[k], meta) for k in ('contact_xy_before','contact_xy_after')]
    p, q = line['points']; dx, dy = q[0]-p[0], q[1]-p[1]
    signed = lambda v: dx*(v[1]-p[1])-dy*(v[0]-p[0])
    d0, d1 = signed(a), signed(b)
    if d0*d1 > 0 or abs(d1-d0) < 1e-9: raise ValueError('Contact points must straddle the line')
    u = -d0/(d1-d0); hit = [a[j]+u*(b[j]-a[j]) for j in (0,1)]
    along = ((hit[0]-p[0])*dx+(hit[1]-p[1])*dy)/(dx*dx+dy*dy)
    if not 0 <= along <= 1: raise ValueError('Crossing lies beyond the marked line segment')
    return dict(line=line['id'], frame_before=before, frame_after=after, t_before=pts[before], t_after=pts[after],
        bracket_gap_frames=after-before, quality='precise' if after-before == 1 else 'coarse',
        contact_xy_before=a, contact_xy_after=b, t_cross=pts[before]+u*(pts[after]-pts[before]), occluded=False)


def passage(value, definition, meta):
    reference = value.get('reference_point')
    if reference not in ('front','rear'): raise ValueError('Choose front or rear for the entire passage')
    status = value.get('status', 'valid')
    if status not in ('valid','occluded','cannot_determine','stopped','left_lane','uturn'): raise ValueError('Invalid passage status')
    crossings = []
    for raw in value.get('crossings', []):
        line = next((r for r in definition['lines'] if r['id'] == raw.get('line')), None)
        if not line: raise ValueError('Unknown crossing line')
        try:
            crossings.append(crossing(raw, line, meta))
        except ValueError as exc:
            raise ValueError(f"{line['id']} line (frames {raw.get('frame_before')}–{raw.get('frame_after')}): {exc}") from exc
    if len({r['line'] for r in crossings}) != len(crossings): raise ValueError('Duplicate line crossing')
    order = {r['id']:i for i,r in enumerate(definition['lines'])}
    crossings.sort(key=lambda r:order[r['line']])
    if any(b['t_cross'] <= a['t_cross'] for a,b in zip(crossings,crossings[1:])): raise ValueError('Times must increase in gate travel order')
    if status == 'valid' and len(crossings) < 2: raise ValueError('Valid passages require two visible crossings')
    precise = len(crossings) >= 2 and all(r['quality']=='precise' for r in crossings)
    segments = []
    for a,b in zip(crossings,crossings[1:]):
        if order[b['line']] != order[a['line']]+1: continue
        distance = definition['distances'][order[a['line']]]; dt=b['t_cross']-a['t_cross']
        mph = distance['feet']/dt*(15/22) if distance and status=='valid' else None
        segments.append(dict(from_line=a['line'], to_line=b['line'], delta_s=dt, speed_mph=mph,
            distance=distance, speed_basis='unavailable_distance' if distance is None else
            'measured_distance' if distance['measurement_status'] in ('measured_by_source_method_documented','independently_measured_by_us')
            else 'conditional_on_asserted_distance',
            worst_case_two_frame_time_error_s=sum(meta['pts_s'][r['frame_before']+1]-meta['pts_s'][r['frame_before']] for r in (a,b)),
            combined_bracket_width_s=sum(r['t_after']-r['t_before'] for r in (a,b)),
            primary_eligible=precise and status=='valid' and value.get('saw_draft') is not True))
    return dict(passage_id=identifier(value['passage_id']), rider_cluster=identifier(value['rider_cluster']),
        reference_point=reference, user_type=str(value.get('user_type','cyclist')), status=status,
        flags=str(value.get('flags','')), crossings=crossings, segments=segments,
        primary_eligible=precise and status=='valid' and value.get('saw_draft') is not True,
        saw_draft=value.get('saw_draft') is True,saw_proposals=value.get('saw_proposals') is True)


def protocol_folder(root, run, clip_id):
    return team_paths.sessions(Path(root)/'reports/timing_lines/protocol','protocol')/identifier(run)/identifier(clip_id)



def workbook_distance(root, definition):
    """Owner-authorized assumption: source zone equals the visible full timing gate.

    Never choose among conflicting source distances or divide a full zone across
    multiple segments. Preserve original measurements and calibration outputs.
    """
    import csv
    path=Path(root)/'vision3/best/test_colonial/exp_results/speed_reference_readiness_20261023/all_reference_records.csv'
    if not path.exists():return dict(status='source_unavailable',candidates_feet=[])
    aliases={'Rinehart':'Rinehart/CST','WORT':'West Orange/Park'}
    site=aliases.get(definition.get('site'),definition.get('site'))
    rows=[r for r in csv.DictReader(path.open()) if r['street']==site and r['facility']==definition.get('facility')]
    direction=definition.get('direction','unknown')
    if direction not in ('unknown','',None):
        directions={'N':'North','S':'South','E':'East','W':'West'}
        rows=[r for r in rows if not r['direction'] or directions.get(r['direction'],r['direction']).lower()==directions.get(direction,direction).lower()]
    values=sorted({float(r['zone_length_feet']) for r in rows if r['zone_length_feet']})
    result=dict(status='assumed_workbook_zone_equals_visible_lines' if len(values)==1 else 'ambiguous_distance' if values else 'no_matching_reference',
        candidates_feet=values,source=str(path.relative_to(root)),source_sha256=sha(path),
        assumption='Owner instruction: Excel zone length is assumed to equal separation of the visible timing lines; not independently surveyed.')
    if len(definition.get('lines',[]))!=2:result['status']='requires_full_zone_boundary_selection'
    if result['status']=='assumed_workbook_zone_equals_visible_lines':result['feet']=values[0]
    return result


def protocol_read(root, run, clip_id, session):
    identifier(session)
    rows=events(protocol_folder(root,run,clip_id)/session)
    # Only the selected annotation session is exposed; old drafts are never loaded.
    def annotated(r):
        value=dict(r['value'],annotator=r['annotator'],ts=r['saved'],source_video_sha256=r['source_video_sha256'])
        if r['kind']=='passage':
            assumption=workbook_distance(root,value['gate_definition'])
            value['workbook_distance_assumption']=assumption
            value['segments']=[dict(seg,workbook_assumed_speed_mph=(assumption['feet']/seg['delta_s']*15/22
                if 'feet' in assumption and value['status']=='valid' else None)) for seg in value['segments']]
        return value
    return dict(gates={r['value']['gate_id']:annotated(r) for r in rows if r['kind']=='gate'},
                passages={r['value']['passage_id']:annotated(r) for r in rows if r['kind']=='passage'},
                scans=[annotated(r) for r in rows if r['kind']=='scan'],
                clocks=[annotated(r) for r in rows if r['kind']=='clock'])


def protocol_save(root, run, clip_id, session, body, meta, source_sha):
    identifier(session)
    annotator=str(body.get('annotator','')).strip()
    if not annotator: raise ValueError('Annotator required')
    simplified = (body.get('value_source') == 'simplified_human_review' and
                  body.get('reference_speeds_hidden_in_interface') is True)
    if body.get('blind_to_reference_speeds') is not True and not simplified:
        raise ValueError('Reference-speed blinding declaration required')
    if simplified and body.get('kind') == 'passage' and body.get('value', {}).get('saw_draft') is not True:
        raise ValueError('Unrecorded prior exposure must be excluded from independent primary analysis')
    kind=body.get('kind'); raw=body.get('value',{})
    existing=protocol_read(root,run,clip_id,session)
    if kind=='gate':
        value=gate(raw,meta)
        # A changed gate must use a new ID once passages reference it.
        if any(p['gate_id']==value['gate_id'] for p in existing['passages'].values()):
            raise ValueError('Gate already has passages; create a new gate ID to change its definition')
    elif kind=='passage':
        definition=existing['gates'].get(raw.get('gate_id'))
        if not definition: raise ValueError('Save the gate first')
        value={**passage(raw,definition,meta),'gate_id':definition['gate_id'],'gate_definition':definition}
        previous=existing['passages'].get(value['passage_id'])
        value['duplicate_flag']=bool(previous)
        value['potential_duplicate_ids']=[p['passage_id'] for p in existing['passages'].values()
            if p['passage_id']!=value['passage_id'] and p['gate_id']==value['gate_id'] and p['rider_cluster']==value['rider_cluster']]
    elif kind=='scan':
        a,b=finite(raw.get('start_s')),finite(raw.get('end_s'))
        if not 0<=a<b<=meta['pts_s'][-1]: raise ValueError('Scan interval outside clip')
        value=dict(start_s=a,end_s=b,proposals_visible=raw.get('proposals_visible') is True)
    elif kind=='clock':
        index=raw.get('frame')
        if type(index) is not int or not 0<=index<len(meta['pts_s']): raise ValueError('Invalid clock frame')
        clock=raw.get('camera_clock')
        try: parsed=datetime.fromisoformat(clock)
        except (ValueError,TypeError): raise ValueError('Enter full camera date and time as YYYY-MM-DDTHH:MM:SS')
        if parsed.tzinfo is not None: raise ValueError('Enter the camera wall clock without an assumed timezone')
        value=dict(frame=index,pts_s=meta['pts_s'][index],camera_clock=parsed.isoformat(),
                   note=str(raw.get('note','')), readable=True)
    else: raise ValueError('Unknown annotation type')
    return event(protocol_folder(root,run,clip_id)/session,dict(kind=kind,value=value,session=session,
        annotator=annotator,source_video_sha256=source_sha,blind_to_reference_speeds=None if simplified else body.get('blind_to_reference_speeds') is True,
        prior_exposure='unrecorded' if simplified else 'declared_blind',
        reference_speeds_hidden_in_interface=body.get('reference_speeds_hidden_in_interface') is True))


def continuity(readings):
    rows=sorted(readings,key=lambda r:r['pts_s']); intervals=[]
    for a,b in zip(rows,rows[1:]):
        if a['pts_s']==b['pts_s']: continue
        delta=(datetime.fromisoformat(b['camera_clock'])-datetime.fromisoformat(a['camera_clock'])).total_seconds()
        playback=b['pts_s']-a['pts_s']; difference=delta-playback
        intervals.append(dict(start_pts_s=a['pts_s'],end_pts_s=b['pts_s'],camera_delta_s=delta,
                              playback_delta_s=playback,difference_s=difference,flag=abs(difference)>2))
    return dict(status='unverified' if not intervals else 'jump_flagged' if any(r['flag'] for r in intervals)
                else 'sampled_clock_consistent_not_proof_of_continuity', intervals=intervals,
                tolerance_s=2, note='Two-second tolerance allows whole-second display readings. Unsampled cuts remain possible.')
