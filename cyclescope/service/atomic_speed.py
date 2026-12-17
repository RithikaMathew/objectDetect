"""Present atomic gate estimates without altering saved research and review records."""
from collections import defaultdict
from functools import lru_cache

from . import invalid_marks, live_speed, speed_methods as legacy
from .speed_registry import ATOMIC, REGISTRY

R3=legacy.RESEARCH/'round3'


@lru_cache(maxsize=1)
def recorded():
    """Index genuine out-of-fold components by rider and physical line."""
    records={r['id']:r for r in legacy.read(R3/'physical_marks.json')
             if r['split']=='development' and legacy.partition(r['video'])=='development'
             and not r['duplicate_line'] and r['line'] is not None and not invalid_marks.reference_entry(r)}
    source=legacy.read(R3/'b1_predictions.json')
    lookup=defaultdict(lambda:defaultdict(dict))
    def add(name,points,fold=None):
        for identifier,hit in points.items():
            row=records.get(int(identifier))
            if row and (fold is None or row['fold']==fold) and hit.get('frame') is not None:
                lookup[row['video'],str(row['track'])][name][str(row['line']+1)]=hit
    for name,original in [('logistic','classifier_a'),('line_strip','line_strip'),('pose','pose_b')]:
        add(name,source.get(original,{}))
    add('ridge',{k:v for k,v in source.get('hybrid',{}).items() if v.get('hybrid_source')=='residual'})
    seed=legacy.read(legacy.RESEARCH/'speed_method_comparison/design.json').get('cnn_seed')
    for path in sorted((R3/'cnn/outputs').glob('*.json')):
        data=legacy.read(path)
        unit=data['unit']
        if (unit['size'],unit['fraction'],unit['seed'])==(128,1.,seed):
            add('resnet18',data['val'],unit['fold'])
    return lookup


def geometry(track,meta,gate,pts,order):
    results={}
    if not track.get('source') or not gate or len(order)!=2:
        return results
    for method,allow_gap,corrections in [('original_box',False,False),('track_based',True,True)]:
        hits,notes,reason=live_speed.estimate(track,meta,gate,pts,allow_gap=allow_gap,corrections=corrections)
        results[method]=({str(order.index(slot)+1):{**hit,'review_reason':notes.get(slot)}
                          for slot,hit in hits.items()},notes,reason)
    return results


def comparison(state,track,gate,folder=None,live=None):
    vid,tid=state['id'],str(track['id'])
    meta=state['meta']
    gate=gate or {}
    lines=gate.get('lines',[])
    order=legacy.physical_order(lines) if len(lines)==2 else [0,1]
    distance=gate.get('distance_feet')
    split=legacy.partition(vid)
    protocol=legacy.manual_first(state)
    review=state.get('speed_method_review',{}).get(tid,{})
    exposure=invalid_marks.reference_exposure(vid,track)
    manual=legacy.manual_points(state,track,gate)
    legacy.attach_manual_pts(manual,meta,folder)
    elapsed,mph,clock=legacy.pair_clock(manual,meta,distance)
    independent=bool(not gate.get('pair_id') and mph is not None and split=='development' and not exposure
        and not review.get('edited_after_reveal') and not review.get('accepted_from')
        and {(p['line'],p['frame'],tuple(p['point'])) for p in manual}==legacy.development_references().get((vid,tid),set()))
    status='Independent development reference' if independent else (
        'Incomplete manual marks' if mph is None else 'Manual review · independence unverified')
    if exposure and mph is not None:
        status='Manual Speed'
    results=[dict(id='manual',**REGISTRY['manual'],crossings=manual,mph=mph,elapsed_s=elapsed,
        clock=clock,reference_eligible=independent,annotation_status=status,reason=status,
        line_notes=legacy.crossing_notes('manual',manual,track,{},False,True,split),provenance='Saved annotations')]
    methods=live.get('methods',{}) if live and split!='test' and not protocol else {}
    saved={}
    direction_approved=None
    if split=='test' and not gate.get('pair_id'):
        frozen=legacy.read(R3/'gate_c/final_independent_predictions.json').get(vid,{}).get(tid,{})
        saved={'direction_shift':frozen}
    elif split=='development' and not live_speed.corrected(track) and not protocol and not gate.get('pair_id'):
        rider=legacy.read(legacy.RESEARCH/'speed_review_checkpoint/development_website_predictions.json').get('videos',{}).get(vid,{}).get(tid,{})
        direction_approved=rider.get('accepted',False)
        saved={**recorded().get((vid,tid),{}),'direction_shift':rider.get('frozen',{}),
               'original_box':rider.get('original_box',{})}
    # Historical out-of-fold estimates belong to a different evaluation.
    # Keep them visible separately, never as inputs to current recovery.
    history={}
    if split!='test' and not protocol:
        history=saved
        saved={}
    local={}
    if not protocol and split!='test' and len(lines)==2 and any(len(methods.get(k,{}))<2 for k in ('track_based','original_box')):
        local=geometry(track,meta,gate,legacy.playback_pts(meta,folder),order)
    # Preserve baseline crossings. Display-only positions are additional evidence.
    displayed={}
    recovered={}
    enabled=not protocol and split!='test' and len(lines)==2 and meta.get('fps') and meta.get('frames')
    if enabled:
        from . import speed_recovery
        displayed=live_speed.display_path(state,track)
        baseline={}
        for key in ATOMIC:
            generated=methods.get(key,local.get(key,({},None,None))[0])
            historic=saved.get(key,{})
            baseline[key]=historic if historic and len(historic)>=len(generated) else generated
        recovered=speed_recovery.proposals(state,track,gate,folder,baseline,live)
    unavailable=[]
    automatic_frames={p['line']:p['frame'] for p in manual}
    for key in ATOMIC:
        if protocol or split=='test' and (gate.get('pair_id') or key!='direction_shift'):
            unavailable.append(dict(id=key,**REGISTRY[key],reason='Locked by manual-first protocol' if protocol else 'Unavailable on holdout'))
            continue
        local_hits,local_notes,local_reason=local.get(key,({}, {}, None))
        archived_hits=saved.get(key,{})
        generated=methods.get(key,local_hits)
        archived=bool(archived_hits) and len(archived_hits)>=len(generated)
        hits=recovered.get(key,archived_hits if archived else generated)
        filled=any(h.get('recovery') for h in hits.values())
        points=[]
        line_notes=dict(local_notes)
        warnings=[]
        for line,hit in hits.items():
            number=int(line)
            slot=order[number-1]
            point=hit.get('point')
            projected=point is None and len(lines)==2
            if projected:
                point=legacy.projected_point(track,meta,lines[slot],hit['frame'])
            reference=automatic_frames.get(number)
            points.append(dict(line=number,slot=slot,frame=hit['frame'],pts=hit.get('pts'),
                display_projection=projected,difference_frames=hit['frame']-reference if reference is not None else None,
                **{field:hit[field] for field in ('origin','confidence','assistance','basis','recovery','stagnant_boxes') if field in hit},
                **legacy.contact_point(point)))
            if hit.get('review_reason'):
                warning=legacy.REASONS.get(hit['review_reason'],hit['review_reason'])
                warnings.append(warning)
                line_notes[slot]=warning
            elif point is None:
                line_notes[slot]='Crossing frame saved without drawable coordinates.'
        elapsed,estimate,estimate_clock=legacy.pair_clock(points,meta,distance)
        if estimate is None:
            if len(points)==2:
                reason='Save the timing gate distance.' if not distance else 'Crossing times are too close to calculate speed.'
            elif local_reason:
                reason=local_reason
            elif key in methods and key in ('logistic','resnet18','line_strip'):
                reason='The classifier did not return a supported before/after transition on every line.'
            elif key=='pose' and key in methods:
                reason='The pose model did not return a usable tire-contact crossing on every line.'
            elif key=='direction_shift' and key in methods:
                reason='No usable direction-shift crossing on every line after track and detector support checks.'
            elif key=='ridge' and (track.get('keys') or track.get('source')=='manual'):
                reason='The live Ridge model excludes manual corrections.'
            elif key=='ridge' and key in methods:
                reason='No compatible direction-shift prior and rider crop on every line.'
                if any(h.get('source')=='low_confidence_redetection' for h in methods.get('direction_shift',{}).values()):
                    reason='Direction Shift used RT-DETR redetection. The current ridge model requires the original geometric prior.'
            elif points:
                reason='Only one crossing was found.'
            else:
                reason='No saved crossing prediction.'
        else:
            reason=' · '.join(dict.fromkeys(warnings))
        for slot in (0,1):
            if any(p['slot']==slot for p in points):
                continue
            if key=='original_box' and slot in line_notes:
                line_notes[slot]=line_notes[slot].replace('Use Inferred trajectory.','Use Track-Based Speed.')
            line_notes.setdefault(slot,reason or 'No crossing returned on this line.')
        corrected=live_speed.corrected(track)
        source='Original detector boxes' if key=='original_box' or not corrected else 'Track includes manual correction boxes'
        if corrected and key=='track_based':
            source='Human-assisted trajectory (includes available inferred boxes)'
        if archived:
            source='Historical input track'
        same_clock=estimate_clock=='playback PTS'
        _,reference_speed,_=legacy.pair_clock(manual,meta,distance,not same_clock)
        reused=any(hit.get('reused_legacy_direction') for hit in hits.values())
        live_box_source=(live.get('details',{}).get(key,{}) if live else {}).get('box_source')
        if filled:
            live_box_source='Current trajectory · missing crossings recovered'
        elif displayed and key=='track_based':
            live_box_source='Current trajectory with inferred positions. Check estimated crossings.'
        result=dict(id=key,**REGISTRY[key],crossings=points,mph=estimate,elapsed_s=elapsed,clock=estimate_clock,
            recovered=filled,
            assistance='human-assisted' if any(p.get('assistance')=='human-assisted' for p in points) else 'automatic',
            confidence=min((p['confidence'] for p in points if 'confidence' in p),
                           key=('low','medium','high').index,default=None) if estimate is not None else None,
            accepted=not filled and key=='direction_shift' and estimate is not None and (direction_approved if archived and direction_approved is not None else not warnings),
            reason=reason,line_notes=line_notes,
            reference_eligible=False,box_source=live_box_source or source,
            provenance=('Recovery only · original crossings retained' if filled else 'Recorded frozen holdout result' if split=='test' else 'Saved development prediction' if archived else 'Reused compatible frozen cache' if reused else 'Generated from current track'),
            difference_mph=estimate-reference_speed if estimate is not None and reference_speed is not None else None)
        if (live or {}).get('cached_images') and key in methods:
            result['cached_images']=True
            result['provenance']='Matching cached image predictions · fresh video pending'
        if history.get(key):
            prior=list(history[key].values())
            _,historic_mph,_=legacy.pair_clock(prior,meta,distance)
            result['historical']={'mph':historic_mph,'frames':{str(k):v['frame'] for k,v in history[key].items()}}
        results.append(result)
    review_box_crossings=[]
    if split=='development' and not live_speed.corrected(track) and not protocol and len(lines)==2 and not gate.get('pair_id'):
        experiment=legacy.read(legacy.RESEARCH/'live_deployment/atomic_failure_audit.json')
        recorded_boxes=experiment.get('review_box_candidates',{}).get(vid,{}).get(tid,{})
        original=next(result for result in results if result['id']=='original_box')
        existing={p['line'] for p in original['crossings']}
        for physical,cue in recorded_boxes.items():
            number=int(physical)
            slot=order[number-1]
            if number not in existing and cue['line_geometry']==lines[slot]:
                review_box_crossings.append(dict(frame=cue['frame'],slot=slot,point=cue['point']))
    summary=state.get('analysis',{}).get('speeds',{}).get(tid) or {}
    if summary.get('timing_pair_id')!=gate.get('pair_id'):
        summary={}
    override=state.get('speed_overrides',{}).get(tid)
    current=dict(mph=override['mph'],source='reviewed_override') if override else dict(mph=summary.get('median_mph'),source=summary.get('source'))
    if protocol and not review.get('revealed_at') and current['source']!='reviewed_gate_contacts':
        current=dict(mph=None,source=None)
    return dict(methods=results,review_box_crossings=review_box_crossings,unavailable_methods=unavailable,distance_feet=distance,
        distance_source=gate.get('distance_basis') or gate.get('assumption'), current=current,
        manual_first=protocol,withheld=protocol and not review.get('revealed_at'),
        manual_reference_exposure=exposure,manual_reference_independent=independent)
