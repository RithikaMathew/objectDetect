"""Read-only comparison of manual marks and separately stored research proposals."""
from functools import lru_cache
import hashlib
import json
from pathlib import Path

from . import gate_speed, invalid_marks, live_speed, speed_warnings

ROOT = Path(__file__).resolve().parents[2]
RESEARCH = ROOT/'reports/cyclescope_research/tire_contact'
REGISTRY = (
    ('manual', 'Manual', 'Two saved front-tire contact marks.', '1'),
    ('frozen', 'Frozen rule-based system', 'Geometric direction shift and lower-confidence redetection with detector-support, edge and track-gap checks. Direction shift had the best timing accuracy on shared crossings.', 'round3-final'),
    ('original_box', 'Original bounding box', 'Research baseline. The bottom-centre crossing was about five frames late on average.', 'round3-baseline'),
    ('hybrid', 'Hybrid · experimental', 'Direction shift with a 42-feature ridge correction. Uses the Before/after classifier (logistic regression, rider-box crop) as a fallback.', 'round3-hybrid'),
    ('routed', 'Routed · experimental', 'Uses direction shift where detector support and edge clearance are adequate. The Line-strip classifier (logistic regression, line-region crop) can supply a fallback crossing.', 'development-router-1'),
    ('ensemble', 'Ensemble · experimental', 'Median of available direction-shift, ResNet18 128 px, Before/after classifier (logistic regression, rider-box crop), YOLO11n-pose, and Line-strip classifier (logistic regression, line-region crop) proposals.', 'development-median-1'),
)
REASONS = {
    'unverified_detected_support':'Insufficient verified detector-box support',
    'edge_under_48px':'Crossing is within 48 px of the image edge',
    'track_gap':'Track gap exceeds the reliability threshold',
    'fitted_only':'Low-confidence fitted trajectory estimate',
}


@lru_cache(maxsize=6)
def read(path):
    try:
        return json.loads(path.read_text())
    except FileNotFoundError:
        return {}


@lru_cache(maxsize=12)
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def partition(video):
    return partitions().get(video)


@lru_cache(maxsize=1)
def partitions():
    return {r['video_id']:r['split'] for r in read(RESEARCH/'split_manifest.json').get('videos',[])}


def manual_first(state):
    return state.get('speed_review_protocol')=='manual_first' and partition(state['id']) is None


def unrevealed(state,tid):
    return manual_first(state) and not state.get('speed_method_review',{}).get(str(tid),{}).get('revealed_at')


def mask_automatic(state, analysis):
    if not manual_first(state):
        return analysis
    result={**analysis}
    for key in ('speeds','computed_speeds','trajectory_speeds','speed_status','speed_diagnostics'):
        result[key]={tid:value for tid,value in analysis.get(key,{}).items()
                     if not unrevealed(state,tid) or (key=='speeds' and value.get('source')=='reviewed_gate_contacts')}
    return result


def physical_order(lines):
    def at_height(line,y):
        (ax,ay),(bx,by)=line
        return ax+(y-ay)*(bx-ax)/(by-ay) if by!=ay else (ax+bx)/2
    lo=max(min(a[1],b[1]) for a,b in lines)
    hi=min(max(a[1],b[1]) for a,b in lines)
    return sorted(range(len(lines)),key=lambda slot:at_height(lines[slot],(lo+hi)/2))


def projected_point(track, meta, line, frame):
    # The frozen receipt saves crossing time and reliability, but no image x/y.
    # Render a display-only projection of the saved track onto the line at that time.
    anchors=live_speed.anchors(track)
    before=max((r for r in anchors if r[0]<=frame),default=None)
    after=min((r for r in anchors if r[0]>=frame),default=None)
    if before is None or after is None:
        return None
    gap=after[0]-before[0]
    if gap>12:
        return None
    t=(frame-before[0])/gap if gap else 0
    x=before[1][0]+t*(after[1][0]-before[1][0])
    y=before[1][1]+t*(after[1][1]-before[1][1])
    (ax,ay),(bx,by)=line
    u,v=bx-ax,by-ay
    scale=((x-ax)*u+(y-ay)*v)/(u*u+v*v)
    return [ax+scale*u,ay+scale*v]


def pair_clock(crossings, meta, distance, force_fps=False):
    if len(crossings)!=2:
        return None,None,None
    first,second=crossings
    if not force_fps and first.get('pts') is not None and second.get('pts') is not None:
        elapsed=abs(first['pts']-second['pts'])
        clock='playback PTS'
    else:
        elapsed=abs(first['frame']-second['frame'])/meta['fps'] if meta.get('fps') else None
        clock='saved FPS'
    usable=elapsed and meta.get('fps') and elapsed>1/meta['fps'] and distance
    return elapsed, distance*3600/(5280*elapsed) if usable else None, clock


def contact_point(point):
    return {'point':point,'x':point[0],'y':point[1]} if point else {'point':None,'x':None,'y':None}


def manual_points(state,track,gate):
    saved=invalid_marks.contacts(state['id'],track)
    lines=(gate or {}).get('lines',[])
    order=physical_order(lines) if len(lines)==2 else [0,1]
    points=[]
    for slot in (0,1):
        mark=saved.get(f'{slot}_crossing')
        if not mark:
            continue
        line=slot if mark.get('line_confirmed') else speed_warnings.physical_line(mark['point'],gate)
        # Keep explicit slot identity if it is ambiguous. Warnings never discard a saved point.
        physical=order.index(line if line is not None else slot)+1
        points.append(dict(frame=mark['frame'],line=physical,slot=slot,**contact_point(mark['point'])))
    if len(points)==2 and points[0]['line']==points[1]['line']:
        for point in points:
            point['line']=order.index(point['slot'])+1
    return sorted(points,key=lambda p:p['line'])


def manual_timing_pair(state,track,gate,folder):
    """Pick one usable pair per rider, or the most complete pair for follow-up."""
    best=(gate,track,None)
    most_marks=-1
    for pair in gate_speed.pairs(gate):
        candidate=gate_speed.pair_track(track,pair)
        points=manual_points(state,candidate,pair)
        if len(points)==2:
            attach_manual_pts(points,state['meta'],folder)
            _,mph,_=pair_clock(points,state['meta'],pair.get('distance_feet'))
            if mph is not None:
                return pair,candidate,mph
        if len(points)>most_marks:
            best=(pair,candidate,None)
            most_marks=len(points)
    return best


def playback_pts(meta,folder):
    pts=meta.get('frame_timestamps_s') or []
    if not pts and folder:
        try:
            video=(folder/'video.mp4').stat()
            cache=json.loads((folder/'interaction_frame_times.json').read_text())
            if cache.get('identity')==[video.st_size,video.st_mtime_ns]:
                pts=cache['times']
        except (OSError,ValueError,KeyError):
            pass
    return pts


def attach_manual_pts(points,meta,folder):
    pts=playback_pts(meta,folder)
    for point in points:
        if 0<=point['frame']<len(pts):
            point['pts']=pts[point['frame']]


@lru_cache(maxsize=1)
def development_references():
    groups={}
    for row in read(RESEARCH/'round3/physical_marks.json') or []:
        if row['split']=='development' and row['line'] is not None and not row['duplicate_line']:
            groups.setdefault((row['video'],str(row['track'])),set()).add(
                (row['line']+1,row['human_frame'],tuple(row['point'])))
    return groups


def crossing_notes(name,points,track,diagnostic,held,recorded,split):
    notes={}
    marks={p['slot']:p for p in points}
    for slot in (0,1):
        hit=marks.get(slot)
        if hit:
            if hit['point'] is None:
                notes[slot]='The timing was recorded without image coordinates. The saved boxes do not support drawing a dot at this frame.'
            continue
        if name=='manual':
            notes[slot]='Save the front-tire contact on this line to add its red dot.'
        elif held:
            notes[slot]='Automatic crossings are hidden during manual marking.'
        elif split=='test':
            notes[slot]='The frozen evaluation recorded no crossing on this line. You can inspect the video or use Manual for a separate saved mark.'
        elif split is None:
            notes[slot]='This video has no saved run for this method. You can mark the crossing in Manual.'
        elif not recorded:
            notes[slot]='This rider has no saved research result. You can mark the crossing in Manual.'
        elif not track.get('boxes') or diagnostic.get('observed_positions')==0:
            notes[slot]='No observed boxes are available for this rider. If the rider is visible, mark the crossing in Manual.'
        elif slot<len(diagnostic.get('gap_brackets',[])) and diagnostic['gap_brackets'][slot]:
            notes[slot]='The saved track has a detection gap here. Review the nearby frames and mark the crossing in Manual if visible.'
        elif name=='original_box':
            notes[slot]='The saved box path does not provide a usable crossing bracket on this line.'
        elif name=='ensemble':
            notes[slot]='Too few component methods returned a crossing on this line to form an estimate.'
        else:
            notes[slot]='The recorded method did not return a supported crossing on this line. Check whether the rider is visible near the stripe and mark it in Manual.'
    return notes


def automatic_preview(track,meta,gate):
    if not gate or not gate.get('distance_feet') or not track.get('boxes'):
        return None
    estimate,reason,diagnostic=gate_speed.diagnose({**track,'speed_contacts':{}},meta,gate)
    order=physical_order(gate['lines'])
    if estimate:
        hits=dict(enumerate(estimate['crossings']))
    else:
        hits={slot:hit for slot in (0,1)
              if (hit:=diagnostic.get('suggested_crossings',{}).get(f'{slot}_crossing'))}
    if not hits:
        return None
    points=[dict(frame=hit['frame'],line=order.index(slot)+1,slot=slot,**contact_point(hit.get('point')))
            for slot,hit in sorted(hits.items())]
    notes=crossing_notes('automatic_preview',points,track,diagnostic,False,True,'development')
    for slot,hit in hits.items():
        if hit.get('quality')=='coarse' or hit.get('coarse'):
            notes[slot]='Estimated across missing detector frames.'
        if hit.get('on_marked_segment') is False:
            notes[slot]=(notes.get(slot,'')+' Crossing is on the line extension.').strip()
    return dict(id='automatic_preview',name='Automatic tracking preview',version='current-gate',
                provenance='Automatic estimate',description='Uses the saved track’s box bottom center. Preview dots are separate from your manual marks.',
                crossings=points, line_notes=notes, reason=reason, accepted=False,
                mph=estimate['median_mph'] if estimate else None, elapsed_s=estimate['delta_s'] if estimate else None,
                clock='saved FPS', reference_eligible=False, difference_mph=None)


def comparison(state,track,gate,folder=None,live_result=None):
    vid,tid=state['id'],str(track['id'])
    meta=state['meta']
    split=partition(vid)
    dev=read(RESEARCH/'speed_review_checkpoint/development_website_predictions.json') if split=='development' else {}
    rider=dev.get('videos',{}).get(vid,{}).get(tid,{})
    extras_path=RESEARCH/'speed_method_comparison/website_predictions.json'
    extra=read(extras_path).get('videos',{}).get(vid,{}).get(tid,{}) if split=='development' else {}
    provenance='development (out-of-fold)' if split=='development' else 'holdout (frozen run)' if split=='test' else 'new site'
    distance=(gate or {}).get('distance_feet')
    lines=(gate or {}).get('lines',[])
    order=physical_order(lines) if len(lines)==2 else [0,1]
    manual=manual_points(state,track,gate)
    attach_manual_pts(manual,meta,folder)
    review=(state.get('speed_method_review') or {}).get(tid,{})
    by_method={'manual':manual}
    withheld=manual_first(state) and not review.get('revealed_at')
    frozen_tracks={}
    if split=='test':
        frozen_tracks=read(RESEARCH/'round3/gate_c/final_independent_predictions.json').get(vid,{})
        frozen=frozen_tracks.get(tid,{})
    else:
        frozen=rider.get('frozen',{})
    reasons={}
    live_line_notes={}
    approved={}
    proposed={'original_box':rider.get('original_box',{}),'frozen':frozen,**extra}
    calculated={}
    if live_result and split!='test' and not withheld:
        calculated={name:hits for name,hits in live_result['methods'].items()
                    if not proposed.get(name) or len(hits)>len(proposed[name])}
        proposed.update(calculated)
    for name,crosses in proposed.items():
        points=[]
        for physical,hit in sorted(crosses.items()):
            line=int(physical)
            slot=order[line-1]
            point=hit.get('point')
            projected=point is None and len(lines)==2
            if projected:
                point=projected_point(track,meta,lines[slot],hit['frame'])
            reason=hit.get('review_reason')
            if reason and not withheld:
                reasons.setdefault(name,[]).append(f'Line {line}: {REASONS.get(reason,reason)}')
            if name in calculated and point is not None and len(lines)==2 and not 0<=gate_speed.line_position(point,lines[slot])<=1:
                note='Estimated crossing lies on the line extension. Actual path distance is unknown.'
                live_line_notes.setdefault(name,{})[slot]=note
                reasons.setdefault(name,[]).append(f'Line {slot+1}: {note}')
            points.append(dict(frame=hit['frame'],pts=hit.get('pts'),line=line,slot=slot,
                               display_projection=projected or name in calculated or name in ('hybrid','routed','ensemble'),**contact_point(point)))
        if not withheld:
            by_method[name]=points
        if name in calculated:
            approved[name]=len(points)==2 and not reasons.get(name)
        elif name=='frozen':
            approved[name]=rider.get('accepted',False) if split=='development' else (
                split=='test' and len(points)==2 and not reasons.get(name))
        elif name in ('hybrid','routed','ensemble'):
            approved[name]=len(points)==2 and not reasons.get(name)
    force_fps=any(len(p)==2 and any(x.get('pts') is None for x in p) for p in by_method.values())
    _, manual_speed, _=pair_clock(manual,meta,distance,force_fps)
    exposure=invalid_marks.reference_exposure(vid,track)
    independent=manual_speed is not None and not exposure and not review.get('edited_after_reveal') and not review.get('accepted_from')
    frozen_reference=(split!='development' or
        {(p['line'],p['frame'],tuple(p['point'])) for p in manual}==development_references().get((vid,tid),set()))
    reference={p['line']:p['frame'] for p in manual}
    hashes=dev.get('hashes',{})
    results=[]
    for name,label,description,version in REGISTRY:
        if name not in ('manual','frozen') and (split=='test' or withheld):
            continue
        points=by_method.get(name,[])
        elapsed,mph,clock=pair_clock(points,meta,distance,force_fps)
        accepted=approved.get(name,False) and mph is not None
        why=reasons.get(name,[])
        if not why and name=='frozen' and split=='development' and not accepted:
            why=[rider.get('reason','No recorded development proposal')]
        if name=='original_box':
            why=['Research baseline without an automatic acceptance rule']
        if name=='manual':
            why=['Two saved manual crossing marks'] if len(points)==2 else [
                'This rider has one saved manual crossing.' if points else 'This rider has no saved manual crossing marks.']
            if independent and not frozen_reference:
                why.append('Current marks differ from the frozen development reference')
            if exposure:
                why=[exposure.capitalize() + '. Current timing is ineligible as an independent reference']
        if name!='manual' and not points and not why:
            why=['Automatic comparison locked until independent manual marks are saved' if withheld else 'No recorded proposal for this rider']
        if name in calculated and not points:
            why=['The live method found no usable crossing in this rider’s saved track window.']
        elif not points and not withheld and split!='test':
            if name=='frozen':
                why=['Run live methods to apply the frozen direction shift and lower-confidence redetection to this track.']
            elif name in ('hybrid','routed','ensemble'):
                why=['Run live methods to generate crossings for this rider.']
        if len(points)==2 and mph is None:
            if not distance:
                why=[*why,'Save the timing-line distance to calculate mph']
            elif elapsed is not None and meta.get('fps') and elapsed<=1/meta['fps']:
                why=[*why,'The crossing times are one frame apart or less. Review the selected frames']
        for point in points:
            other=reference.get(point['line'])
            point['difference_frames']=point['frame']-other if other is not None and name!='manual' else None
        source_hash=hashes.get(name)
        if name=='frozen' and not source_hash:
            source_hash=digest(RESEARCH/'round3/b2/final_evaluation_design.json')
        if name=='manual':
            source_hash=digest(Path(__file__))
        if name in ('hybrid','routed','ensemble'):
            source_hash=digest(extras_path)
        method_provenance=provenance
        if name in calculated:
            method_provenance='Generated on this video'
            version='live-research-1'
            source_hash=hashlib.sha256(json.dumps(live_result['artifacts'],sort_keys=True).encode()).hexdigest()
        if name=='manual':
            method_provenance='manual reference' if independent and frozen_reference else 'current manual'
        results.append(dict(id=name,name=label,description=description,version=version,sha256=source_hash,
            provenance=method_provenance,elapsed_s=elapsed,mph=mph,
            clock=clock,accepted=accepted,reason='; '.join(why),crossings=points,
            line_notes={**crossing_notes(name,points,track,state.get('analysis',{}).get('speed_diagnostics',{}).get(tid,{}),
                                      withheld,bool(rider) or tid in frozen_tracks or name in calculated,split),
                        **live_line_notes.get(name,{})},
            difference_mph=mph-manual_speed if independent and mph is not None and name!='manual' else None,
            reference_eligible=independent and frozen_reference if name=='manual' else False))
    if split!='test' and not withheld and track.get('source') and (track.get('boxes') or track.get('keys')):
        pts=playback_pts(meta,folder)
        definitions=[
            ('trajectory','Inferred trajectory',True,0,'Interpolates between observed boxes and saved correction boxes.'),
            ('direction_live','Direction-shift preview',True,.4,'Shifts the crossing point forward along the tracked motion. This preview uses the available track without redetection.'),
            ('original_box','Original bounding box',True,0,'Times the unshifted box bottom center. Short, supported detection gaps are interpolated and flagged for review.'),
        ]
        for method,label,allow_gap,shift,description in definitions:
            existing=next((r for r in results if r['id']==method),None)
            if existing and len(existing['crossings'])==2:
                continue
            hits,notes,failure=live_speed.estimate(track,meta,gate,pts,allow_gap=allow_gap,shift=shift)
            if existing and existing['crossings'] and len(hits)<=len(existing['crossings']):
                continue
            points=[]
            for slot,hit in hits.items():
                line=order.index(slot)+1
                other=reference.get(line)
                points.append(dict(frame=hit['frame'],pts=hit['pts'],slot=slot,line=line,
                    difference_frames=hit['frame']-other if other is not None else None,**contact_point(hit['point'])))
            force_local_fps=any(p.get('pts') is None for p in [*manual,*points])
            elapsed,mph,clock=pair_clock(points,meta,distance,force_local_fps)
            _, local_manual_mph,_=pair_clock(manual,meta,distance,force_local_fps)
            reason=failure or ('Review the estimated points at both timing lines.' if len(points)<2 else
                'The gate distance is assumed for this route; the result is an equivalent speed.' if any(h['extension'] for h in hits.values()) else
                'Review the interpolated crossing before using this speed.' if any(h['gap'] is not None for h in hits.values()) else
                'Generated from the saved track.')
            if len(points)==2 and not distance:
                reason+=' Save the gate distance to calculate mph.'
            result=dict(id=method,name=label,description=description,version='live-track-1',sha256=digest(Path(live_speed.__file__)),
                provenance='Generated on this video',crossings=points,line_notes=notes,reason=reason,accepted=False,
                mph=mph,elapsed_s=elapsed,clock=clock,reference_eligible=False,
                difference_mph=mph-local_manual_mph if independent and mph is not None and local_manual_mph is not None else None)
            if existing is None:
                results.append(result)
            else:
                existing.update(result)
    if split!='test' and not withheld:
        preview=automatic_preview(track,meta,gate)
        if preview:
            results.append(preview)
    blocked='Locked during manual review' if withheld else 'Unavailable on holdout'
    unavailable=[dict(id=name,name=label,reason=blocked) for name,label,*_ in REGISTRY[2:]] if withheld or split=='test' else []
    if withheld or split=='test':
        unavailable.append(dict(id='trajectory',name='Inferred trajectory',reason=blocked))
    return dict(methods=results,unavailable_methods=unavailable,distance_feet=distance,
        distance_source=(gate or {}).get('distance_basis') or (gate or {}).get('assumption'),
        distance_verified=bool((gate or {}).get('independently_verified')),
        manual_first=manual_first(state),withheld=withheld,edited_after_reveal=bool(review.get('edited_after_reveal')),
        manual_reference_exposure=exposure)
