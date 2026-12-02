"""Add review diagnostics without altering raw interaction metrics or track identities.

Proximity flags are unvalidated image-space screening heuristics, never merge rules.
"""
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
import numpy as np

FRAGMENT_GAP_S = .5
NEIGHBORHOOD_S = 2.


def overlap_diagnostic(a, b, pet, cell, zone):
    """Observed overlap span at the selected shared cell; do not invent boundaries."""
    from .pixel_interactions import occupancy
    ca, cb = occupancy(a, cell, zone), occupancy(b, cell, zone)
    key = tuple(pet.get('cell', ()))
    la={r['frame']:r for r in a};lb={r['frame']:r for r in b}
    spans=[]
    for aa in ca.get(key, []):
        for bb in cb.get(key, []):
            start=max(aa[0]['t'],bb[0]['t']);end=min(aa[-1]['t'],bb[-1]['t'])
            if end<start:continue
            # Choose the simultaneous episode containing the original PET anchor.
            if not start-1e-8<=pet['time_s']<=end+1e-8:continue
            neighbors=[la.get(aa[0]['frame']-1),la.get(aa[-1]['frame']+1),
                       lb.get(bb[0]['frame']-1),lb.get(bb[-1]['frame']+1)]
            complete=all(n is not None and n['run']==r['run'] for n,r in zip(neighbors,[aa[0],aa[-1],bb[0],bb[-1]]))
            bounds=None
            if complete:
                upper=min(neighbors[1]['t'],neighbors[3]['t'])-max(neighbors[0]['t'],neighbors[2]['t'])
                bounds=[max(0.,end-start),max(0.,upper)]
            spans.append(dict(observed_span_s=max(0.,end-start),duration_bounds_s=bounds,
                              boundary_status='observed_brackets' if complete else 'truncated_or_missing',
                              start_s=start,end_s=end))
    return dict(kind='simultaneous_image_overlap',sequential_pet_applicable=False,
                scope='Selected shared pixel cell only; not whole-object overlap duration.',
                episodes=spans,reason='Simultaneous image-proxy occupancy is not a sequential PET value or evidence of a physical collision. Sampling bounds exclude perspective and footprint uncertainty.')


def fragmentation_flags(items):
    """Same-class end/start proximity, using observed samples only. Never merge."""
    ordered=sorted(items,key=lambda item:item[1][0]['t']);starts=[r[0]['t'] for _,r in ordered]
    flags=defaultdict(list)
    for track,rows in items:
        end=rows[-1]
        for other,rr in ordered[bisect_left(starts,end['t']):bisect_right(starts,end['t']+FRAGMENT_GAP_S)]:
            if other['id']==track['id'] or other['cls']!=track['cls']:continue
            first=rr[0];distance=float(np.linalg.norm(first['xy']-end['xy']))
            width=max(1.,float(end['half'][0]+first['half'][0]))
            if distance>width:continue
            evidence=dict(code='possible_fragmented_id',ids=[track['id'],other['id']],
                gap_s=float(first['t']-end['t']),separation_px=distance,threshold_px=width,
                reason='Same-class observed end/start within 0.5 seconds and one mean box width. Appearance, lane and identity are unverified; review before any manual merge.')
            flags[track['id']].append(evidence);flags[other['id']].append(evidence)
    return flags



def duplicate_flag(first_id, second_id, a, b):
    """Flag sustained observed proxy overlap, without asserting shared identity."""
    lookup={r['frame']:r for r in b};hits=[]
    for r in a:
        other=lookup.get(r['frame'])
        if other is None:continue
        low=np.maximum(r['xy']-r['half'],other['xy']-other['half'])
        high=np.minimum(r['xy']+r['half'],other['xy']+other['half'])
        intersection=float(np.prod(np.maximum(high-low,0.)))
        union=float(4*np.prod(r['half'])+4*np.prod(other['half'])-intersection)
        if union>0 and intersection/union>=.8:hits.append(r['frame'])
    if len(hits)<3:return None
    return dict(code='possible_duplicate_id',ids=[first_id,second_id],shared_observed_frames=len(hits),proxy_iou_min=.8,
                reason='Same-class IDs have at least three shared observed frames with ≥80% image-proxy overlap. Occlusion or distinct nearby users can also cause this; identity is unverified. No automatic merge.')


def stationary_flag(rows, time_s):
    nearby=[r for r in rows if abs(r['t']-time_s)<=1.]
    if len(nearby)<10 or nearby[-1]['t']-nearby[0]['t']<1 or len({r['run'] for r in nearby})!=1:return None
    spread=float(np.linalg.norm(np.ptp(np.asarray([r['xy'] for r in nearby]),axis=0)))
    width=float(np.median([r['half'][0]*2 for r in nearby]))
    if spread>width*.1:return None
    return dict(code='low_image_motion_vehicle',observed_span_s=nearby[-1]['t']-nearby[0]['t'],
        displacement_extent_px=spread,threshold_px=width*.1,
        reason='At least one continuous observed second with centre extent at most 10% of box width. Possible stationary/queued vehicle; perspective prevents a physical stopped-speed conclusion.')


def annotate(events, items, zone, cell, prepared=None):
    """Attach derived presentation/review fields; keep metrics, pairs and IDs intact."""
    from .pixel_interactions import motion
    active_ids={e[k] for e in events for k in ('cyclist_id','other_id')}
    prepared=prepared or {}
    supports={t['id']:(prepared[id(rows)][0] if id(rows) in prepared else motion(rows)) for t,rows in items if t['id'] in active_ids}
    stats={t['id']:track_support(t,rows,supports[t['id']]) for t,rows in items if t['id'] in active_ids}
    by_id={t['id']:rows for t,rows in items};classes={t['id']:t['cls'] for t,_ in items};fragments=fragmentation_flags(items)
    duplicate_cache={}
    groups=defaultdict(list)
    for e in events:groups[e['cyclist_id']].append(e)
    categories=Counter();flag_counts=Counter()
    for e in events:
        pet=e['metrics']['pet'];a=by_id[e['cyclist_id']];b=by_id[e['other_id']]
        if pet.get('simultaneous_occupancy') is True:
            presentation=overlap_diagnostic(a,b,pet,cell,zone)
        else:
            presentation=dict(kind='sequential_pet' if pet['status']=='calculated' else pet['status'],
                              sequential_pet_applicable=pet['status']=='calculated')
        categories[presentation['kind']]+=1
        flags=[];seen=set()
        for tid in (e['cyclist_id'],e['other_id']):
            for flag in fragments.get(tid,[]):
                key=tuple(flag['ids'])
                if key not in seen:flags.append(flag);seen.add(key)
        flag=duplicate_flag(e['cyclist_id'],e['other_id'],a,b)
        if flag:
            if classes[e['cyclist_id']]!=classes[e['other_id']]:
                flag.update(code='possible_cross_class_duplicate',reason='Different-class tracks have sustained ≥80% observed image-proxy overlap. Possible duplicate/class confusion, or distinct overlapping users. Review both IDs; no automatic merge, relabel or deletion.')
            flags.append(flag)
        neighbors=sorted({v['other_id'] for v in groups[e['cyclist_id']] if abs(v['time_s']-e['time_s'])<=NEIGHBORHOOD_S and classes[v['other_id']] not in ('cyclist','person')})
        for other_id in neighbors:
            if other_id==e['other_id'] or classes[other_id]!=classes[e['other_id']]:continue
            pair=tuple(sorted((other_id,e['other_id'])))
            if pair not in duplicate_cache:duplicate_cache[pair]=duplicate_flag(*pair,by_id[pair[0]],by_id[pair[1]])
            if duplicate_cache[pair]:flags.append(duplicate_cache[pair])
        if len(neighbors)>=3:flags.append(dict(code='multiple_vehicle_neighborhood',ids=neighbors,window_each_side_s=NEIGHBORHOOD_S,
            reason='Several vehicle IDs paired with this subject within ±2 seconds. May be distinct vehicles, fragmentation or a queue; no identities or events merged.'))
        stationary=stationary_flag(b,e['time_s']) if classes[e['other_id']] not in ('cyclist','person') else None
        if stationary:flags.append(stationary)
        flag_counts.update({f['code'] for f in flags})
        e['review_diagnostics']=dict(pet=presentation,flags=flags,identities_merged=False,
            support=pair_support(a,b,supports[e['cyclist_id']],supports[e['other_id']],stats[e['cyclist_id']],stats[e['other_id']],e['metrics']['ttc'],pet,cell,zone))
    return dict(implementation='interaction_review_v2',pet_categories=dict(categories),flagged_event_counts=dict(flag_counts),
        warning='Flags are unvalidated review heuristics. Original metrics, candidate pairs and tracking IDs are preserved.',
        fragment_max_gap_s=FRAGMENT_GAP_S,fragment_max_separation='One mean observed box width',
        stationary_window_each_side_s=1.,stationary_min_span_s=1.,stationary_max_width_fraction=.1)


def track_support(track, rows, fits):
    """Observed support only; diagnostics never fill gaps or change eligibility."""
    from .gate_speed import observed
    from .pixel_interactions import MAX_GAP
    runs=defaultdict(list)
    for row in rows:runs[row['run']].append(row)
    spans=[rr[-1]['t']-rr[0]['t'] for rr in runs.values()]
    gaps=[dict(after_frame=a['frame'],before_frame=b['frame'],gap_s=b['t']-a['t'],
               missing_frames=max(0,b['frame']-a['frame']-1))
          for a,b in zip(rows,rows[1:]) if b['frame']!=a['frame']+1 or b['t']-a['t']>MAX_GAP]
    excluded=Counter()
    for row in observed({**track,'source':track.get('source','repository')}):
        if str(row.get('coasted',0)).lower() in ('1','true','yes'):excluded['coasted']+=1
        elif any(str(row.get(k,'')).lower() in ('1','true','yes') for k in ('predicted','interpolated')):excluded['predicted_or_interpolated']+=1
    intervals=[b['t']-a['t'] for a,b in zip(rows,rows[1:]) if b['frame']==a['frame']+1]
    return dict(id=track['id'],cls=track['cls'],observed_points=len(rows),velocity_fits=len(fits),
        continuous_runs=len(runs),longest_run_points=max(map(len,runs.values()),default=0),
        longest_run_s=max(spans,default=0.),first_frame=rows[0]['frame'],last_frame=rows[-1]['frame'],first_time_s=rows[0]['t'],last_time_s=rows[-1]['t'],in_zone_points=sum(r['zone'] for r in rows),
        median_frame_interval_s=float(np.median(intervals)) if intervals else None,
        missing_frames=sum(g['missing_frames'] for g in gaps),gap_count=len(gaps),gap_examples=gaps[:8],
        excluded_observations=dict(excluded),short_track=len(rows)<3,
        fit_requirement='At least 3 consecutive observed samples spanning 0.10 seconds within a 0.5-second history.')


def pair_support(a,b,am,bm,sa,sb,ttc,pet,cell,zone):
    """Explain failures separately from original numerical result/provenance."""
    observed_common=set(r['frame'] for r in a)&set(r['frame'] for r in b)
    fit_common=set(am)&set(bm)
    explanations=[]
    if ttc['status']=='insufficient_data':
        for s in (sa,sb):
            prefix=f"#{s['id']} ({s['cls']})"
            if s['observed_points']<3:
                explanations.append(f"{prefix}: only {s['observed_points']} observed points; at least 3 spanning 0.10 s are required.")
            elif not s['velocity_fits']:
                explanations.append(f"{prefix}: {s['observed_points']} points across {s['continuous_runs']} continuous runs; longest run {s['longest_run_points']} points / {s['longest_run_s']:.3f} s. No run provides a usable velocity fit.")
        if not explanations:
            explanations.append(f"Both tracks have velocity fits, but none at the same observed frame ({len(observed_common)} shared observed frames).")
    else:explanations.append(ttc['reason'])
    from .pixel_interactions import occupancy, PET_WINDOW
    ca,cb=occupancy(a,cell,zone),occupancy(b,cell,zone)
    shared=len(ca.keys()&cb.keys())
    boundaries=[];boundary_counts=Counter()
    la={r['frame']:r for r in a};lb={r['frame']:r for r in b}
    for key in sorted(ca.keys()&cb.keys()):
        for aa in ca[key]:
            for bb in cb[key]:
                first,second,lf,ls=(aa,bb,la,lb) if aa[0]['t']<=bb[0]['t'] else (bb,aa,lb,la)
                if first[-1]['t']>=second[0]['t'] or second[0]['t']-first[-1]['t']>PET_WINDOW:continue
                after=lf.get(first[-1]['frame']+1);before=ls.get(second[0]['frame']-1)
                code='missing_exit_observation' if after is None or after['run']!=first[-1]['run'] else 'missing_entry_observation' if before is None or before['run']!=second[0]['run'] else 'uncertain_ordering' if before['t']<after['t'] else 'supported_boundaries'
                boundary_counts[code]+=1
                if code!='supported_boundaries' and len(boundaries)<8:boundaries.append(dict(code=code,cell=list(key),exit_frame=first[-1]['frame'],entry_frame=second[0]['frame']))
    pet_reason=pet['reason']
    if not shared:pet_reason=f"No shared occupied grid cells in the monitoring zone ({len(ca)} cells for #{sa['id']}; {len(cb)} for #{sb['id']}; cell width {cell:g} px). Separate paths or incomplete observations can cause this."
    if pet['status']=='insufficient_data' and boundary_counts:
        pet_reason+=' Shared-cell boundary evidence: '+', '.join(f'{k.replace("_"," ")}: {v}' for k,v in sorted(boundary_counts.items()))+'. Counts describe cell passages, not distinct encounters.'
    anchors={}
    for kind,result in (('ttc',ttc),('pet',pet)):
        if 'frame' in result:
            frame=result['frame'];anchors[kind]=dict(frame=frame,source_frame=frame+1,time_s=result['time_s'],
                observed_ids=[s['id'] for s,rr in ((sa,a),(sb,b)) if any(r['frame']==frame for r in rr)],
                predicted_overlap_time_s=result['time_s']+result['value_s'] if kind=='ttc' and result.get('value_s') is not None else None)
    return dict(tracks=[sa,sb],simultaneous_observed_frames=len(observed_common),simultaneous_velocity_fits=len(fit_common),
        ttc_explanation=' '.join(explanations),pet_explanation=pet_reason,shared_cells=shared,pet_boundary_counts=dict(boundary_counts),pet_boundary_examples=boundaries,anchors=anchors,
        ttc_zero_image_overlap=ttc.get('value_s')==0 and ttc['status']=='calculated',
        collision_verified=False)
