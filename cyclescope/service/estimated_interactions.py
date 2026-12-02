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


def analyze(root,state):
    times=p.frame_times(root,state);meta=state['meta'];tracks=[];support={};paths={}
    for t in state['tracks']:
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
