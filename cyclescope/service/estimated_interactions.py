"""Explicit reconstructed-image timing layer; original metric inputs are never changed."""
import numpy as np
from . import assisted_path,pixel_interactions as p,gate_speed


def secant_motion(rows):
    """Retrospective two-position derivative; not the observed-data OLS estimator."""
    out={}
    for i,r in enumerate(rows):
        if i and rows[i-1]['run']==r['run']:a,b=rows[i-1],r
        elif i+1<len(rows) and rows[i+1]['run']==r['run']:a,b=r,rows[i+1]
        else:continue
        dt=b['t']-a['t']
        if dt<=0:continue
        out[r['frame']]={**r,'velocity':(b['xy']-a['xy'])/dt,'fit_rmse_px':0.}
    return out


def corrected_tracks(state,times):
    """Only accepted, still visible tracker samples and explicit manual keys.
    Keep gaps as gaps. Discard superseded tracking boxes from earlier edits.
    """
    for t in state['tracks']:
        if not p.windows.visible(t) or t['cls']!='cyclist' or not t.get('keys'):continue
        visible={int(f):box for f,*box in t.get('boxes',[])}
        boxes={int(f):box for f,*box in t.get('tracking_boxes',[]) if visible.get(int(f))==box}
        boxes.update({int(f):box for f,box in t['keys'].items()})
        rows={}
        for f,(x,y,u,v) in sorted(boxes.items()):
            if 0<=f<len(times) and u>x and v>y and np.isfinite([x,y,u,v]).all():
                rows[f]=dict(frame=f+1,foot_x=(x+u)/2,foot_y=v,box_w=u-x,box_h=v-y,
                             coasted=0,point_source='estimated_corrected_path')
        if len(rows)>=2:
            yield {**t,'source':'estimated_corrected_path','observations':list(rows.values())}


def analyze(root,state,*,include_corrections=True):
    times=p.frame_times(root,state);meta=state['meta'];tracks=[];support={};paths={}
    corrections=list(corrected_tracks(state,times)) if include_corrections else []
    window_state={**state,'tracks':state['tracks']+corrections}
    selected,skipped=p.windows.select(window_state,times,p.PET_WINDOW,continuation=.5)
    for t in selected:
        if t.get('source')=='estimated_corrected_path':continue
        if t.get('deleted') or t.get('suppressed'):continue
        if t['cls'] not in ('cyclist','person','car','truck','bus','vehicle','other_vehicle'):continue
        try:proposal=assisted_path.infer(t,times,meta['width'],meta['height'])
        except (ValueError,KeyError,TypeError) as exc:
            support[str(t['id'])]=dict(status='insufficient_anchors',reason=str(exc));continue
        paths[str(t['id'])]=proposal
        rows={int(r['frame']):dict(r) for r in gate_speed.observed(t)
              if not any(str(r.get(k,0)).lower() in ('1','true','yes') for k in ('coasted','predicted','interpolated'))}
        for point in proposal['points']:
            x1,y1,x2,y2=point['box'];rows[point['frame']+1]=dict(frame=point['frame']+1,
                foot_x=(x1+x2)/2,foot_y=y2,box_w=x2-x1,box_h=y2-y1,coasted=0,
                point_source='reconstructed_'+point['kind'])
        # Private derived tracks, exclusively passed to the estimated calculation.
        derived={**t,'source':'reconstructed_estimate','observations':list(rows.values())}
        tracks.append(derived)
        support[str(t['id'])]=dict(status='reconstructed',anchor_count=len(proposal['anchor_frames']),
            inferred_points=len(proposal['points']),skipped_gaps=proposal['skipped_gaps'],extrapolate_s=proposal['extrapolate_s'])
    derived_state={**state,'tracks':tracks}
    events,info=p.analyze(root,derived_state,motion_estimator=secant_motion)
    if 'screening' in info:
        info['screening']['counts']['vehicles_skipped']+=skipped
        info['screening']['counts']['insufficient_anchors']=sum(x['status']=='insufficient_anchors' for x in support.values())
    corrected_keys=set()
    types=(state.get('interaction_settings') or {}).get('pair_types',p.interaction_settings.DEFAULT_TYPES)
    if corrections and 'cyclist_vehicle' in types:
        extra={**state,'tracks':corrections+[t for t in tracks if t['cls'] in p.interaction_settings.VEHICLES],
               'interaction_settings':{**(state.get('interaction_settings') or {}),'pair_types':['cyclist_vehicle']}}
        candidates,summary=p.analyze(root,extra,motion_estimator=secant_motion)
        summary.pop('review_diagnostics',None)
        existing={e['key'] for e in events}
        for e in candidates:
            if e['key'] not in existing:
                corrected_keys.add(e['key'])
                events.append(e)
        summary['additional_pairs']=len(corrected_keys)
        info['corrected_screen']=summary
    info.pop('review_diagnostics',None)
    info['assisted_paths']=paths
    for e in events:
        e.pop('review_diagnostics',None)
        for kind in ('ttc','pet'):
            metric=e['metrics'][kind]
            metric.pop('fit_rmse_px',None)
            metric['reason']='Reconstructed estimate: '+metric['reason'].replace('observed','reconstructed').replace('Observed','Reconstructed')
            if metric.get('eligibility'):
                metric['eligibility']['reason']=metric['eligibility']['reason'].replace('observed','reconstructed').replace('Observed','Reconstructed')
        e['metrics']['estimate_provenance']=dict(method='assisted_anchor_image_timing_v1',
            motion='Retrospective two-position secant velocity on timestamped reconstructed paths',
            footprint='Same image footprint/grid kernels as original; no physical calibration',
            max_anchor_gap_s=2.,continuation_s=.5,independently_validated=False,
            warning='Assumes linear image motion between anchors. Zero interpolation residual is not accuracy or confidence. No geometry uncertainty interval is established.')
        if e['key'] in corrected_keys:
            e['metrics']['estimate_provenance'].update(method='corrected_tracker_image_timing_v1',
                motion='Timestamped manual keys and retained tracker positions. No additional cyclist gap filling.')
    info['tracks']=support
    return events,info


def attach(root,state,out):
    """Add estimates to existing candidates; keep original metrics and review decisions."""
    try:events,info=analyze(root,state)
    except (ValueError,KeyError,TypeError,IndexError) as exc:
        out['estimated_interactions']=dict(status='not_performed',reason=str(exc));return
    out['assisted_paths']=info.pop('assisted_paths',{})
    out['estimated_interactions']=info
    existing={e['key']:e for e in out['events']}
    for e in events:
        if e['key'] in existing:target=existing[e['key']]
        else:
            target={**e,'metrics':{k:dict(status='insufficient_data',value_s=None,reason='Candidate identified only by reconstructed trajectories; no supported observation-only timing.') for k in ('ttc','pet')},'estimate_only':True}
            out['events'].append(target)
        target['estimated_metrics']=e['metrics']
        target['estimated_frame']=e['frame'];target['estimated_time_s']=e['time_s']
