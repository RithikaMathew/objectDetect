"""Offline, opt-in experiments. Never imported by production analysis.

Keep raw observations and legacy results; no experiment is a validated estimator.
"""
from collections import defaultdict, Counter
from bisect import bisect_left, bisect_right
import numpy as np
from . import pixel_interactions as p

VERSION='pet_episodes_experimental_v1'


def pet_episodes(a,b,cell,zone):
    """Group neighboring-cell occupancy evidence with overlapping passage spans.

    Components require the same actor order and observed runs, and overlap in BOTH
    actors' occupancy time intervals. This avoids counting a wide footprint once per
    cell. Transitive components are diagnostic passage hypotheses, not physical zones.
    Uncertain components are retained and never skipped to force a global number.
    """
    ca,cb=p.occupancy(a,cell,zone),p.occupancy(b,cell,zone)
    lookup=[{r['frame']:r for r in rows} for rows in (a,b)]
    records=[];by_cell=defaultdict(list)
    for key in sorted(ca.keys()&cb.keys()):
        for aa in ca[key]:
            for bb in cb[key]:
                order=0 if aa[0]['t']<=bb[0]['t'] else 1
                first,second=(aa,bb) if order==0 else (bb,aa)
                if second[0]['t']-first[-1]['t']>p.PET_WINDOW:continue
                simultaneous=first[-1]['t']>=second[0]['t']
                after=lookup[order].get(first[-1]['frame']+1)
                before=lookup[1-order].get(second[0]['frame']-1)
                complete=bool(after and before and after['run']==first[-1]['run'] and before['run']==second[0]['run'])
                interval=None;value=None
                if simultaneous:status='simultaneous_image_overlap'
                elif not complete:status='missing_boundary_observations'
                else:
                    interval=[before['t']-after['t'],second[0]['t']-first[-1]['t']]
                    status='uncertain_ordering' if interval[0]<0 else 'sequential_pet'
                    if interval[0]>=0:value=sum(interval)/2
                rec=dict(cell=list(key),order=order,runs=[aa[0]['run'],bb[0]['run']],
                    spans=[[aa[0]['t'],aa[-1]['t']],[bb[0]['t'],bb[-1]['t']]],
                    status=status,value_s=value,interval_s=interval,
                    entry_frame=second[0]['frame'],exit_frame=first[-1]['frame'])
                by_cell[key].append(len(records));records.append(rec)
    parent=list(range(len(records)))
    def find(i):
        while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
        return i
    for key,indices in by_cell.items():
        for i in indices:
            r=records[i]
            for dx in (-1,0,1):
                for dy in (-1,0,1):
                    for j in by_cell.get((key[0]+dx,key[1]+dy),[]):
                        if j>=i:continue
                        s=records[j]
                        if r['order']!=s['order'] or r['runs']!=s['runs']:continue
                        if all(max(x[0],y[0])<=min(x[1],y[1])+1e-9 for x,y in zip(r['spans'],s['spans'])):
                            parent[find(i)]=find(j)
    groups=defaultdict(list)
    for i,r in enumerate(records):groups[find(i)].append(r)
    episodes=[]
    for rr in groups.values():
        supported=[r for r in rr if r['status']=='sequential_pet']
        uncertain=[r for r in rr if r['status'] in ('uncertain_ordering','missing_boundary_observations')]
        simultaneous=any(r['status']=='simultaneous_image_overlap' for r in rr)
        best=min(supported,key=lambda r:(r['value_s'],r['cell'])) if supported else None
        episodes.append(dict(status='simultaneous_image_overlap' if simultaneous else 'uncertain' if uncertain else 'sequential_pet',
            cells=len(rr),cell_status_counts=dict(Counter(r['status'] for r in rr)),
            supported_min_s=best['value_s'] if best else None,
            supported_interval_s=best['interval_s'] if best else None,
            frame=best['entry_frame'] if best else min(r['entry_frame'] for r in rr),
            evidence=rr))
    episodes.sort(key=lambda e:(e['frame'],e['status'],e['evidence'][0]['cell']))
    uncertain=any(e['cell_status_counts'].get(k,0) for e in episodes for k in ('uncertain_ordering','missing_boundary_observations'))
    values=[e['supported_min_s'] for e in episodes if e['supported_min_s'] is not None]
    return dict(calculation_version=VERSION,production_enabled=False,episodes=episodes,
        shared_cell_evidence=len(records),episode_count=len(episodes),
        status='no_shared_occupancy' if not episodes else 'uncertain' if uncertain else 'simultaneous_image_overlap' if any(e['status']=='simultaneous_image_overlap' for e in episodes) else 'sequential_pet',
        supported_min_s=min(values) if values else None,
        global_value_s=None if uncertain or any(e['status']=='simultaneous_image_overlap' for e in episodes) else min(values,default=None),
        warning='Experimental image occupancy episodes, not physical conflicts. Supported minima do not override unresolved ordering or missing boundaries.')


def calibrated_pair_experiment(c,v,vehicle_kind,axis,H,subject_kind='cyclist'):
    """Opt-in sequential PET eligibility fix; leaves pair_metrics() unchanged.

    Real invocation requires an already valid ground-plane calibration. Tests may
    use synthetic metric coordinates; that does not calibrate real video.
    """
    from .repository import pair_metrics
    from clearance_metrics import dimensions
    legacy=pair_metrics(c,v,vehicle_kind,axis,H,subject_kind=subject_kind)
    basis=np.column_stack((axis,[-axis[1],axis[0]]))
    prepared=[]
    for rows,kind in ((c,subject_kind),(v,vehicle_kind)):
        length,width=dimensions(kind,.8);rr=[];run=0
        for r in sorted(rows,key=lambda r:r['frame']):
            if not r.get('inside',False):continue
            if rr and (r['frame']!=rr[-1]['frame']+1 or r['t']-rr[-1]['t']>p.MAX_GAP):run+=1
            if rr and r['t']<=rr[-1]['t']:raise ValueError('Nonmonotonic calibrated observation timestamps')
            rr.append(dict(frame=r['frame'],t=r['t'],xy=np.asarray(r['xy'])@basis,half=np.array([length,width])/2,run=run,zone=True))
        prepared.append(rr)
    if not all(prepared):return dict(calculation_version='calibrated_pet_eligibility_experimental_v1',legacy=legacy,pet=None,reason='No observed in-hull samples')
    points=np.array([r['xy'] for rr in prepared for r in rr]);extent=max(max(dimensions(subject_kind,.8)),max(dimensions(vehicle_kind,.8)))+1
    lo=points.min(axis=0)-extent;hi=points.max(axis=0)+extent
    zone=np.array([[lo[0],lo[1]],[hi[0],lo[1]],[hi[0],hi[1]],[lo[0],hi[1]]],np.float32)
    pet=pet_episodes(*prepared,.5,zone)
    pet['coordinate_units']='metres_from_supplied_calibration';pet['warning']='Experimental sampled occupancy using existing assumed metric dimensions; not independent physical validation.'
    return dict(calculation_version='calibrated_pet_eligibility_experimental_v1',production_enabled=False,legacy=legacy,pet=pet,
        simultaneous_fit_required_for_pet=False)


def variants(rows):
    """One-factor-at-a-time derived proxies. No interpolation, no new eligibility."""
    yield 'baseline',rows
    for factor in (.75,1.25):
        yield f'footprint_{factor}',[{**r,'half':r['half']*factor} for r in rows]
    # Bottom centre shifted upward by 5% box height; a sensitivity proxy, not a
    # learned/validated contact point or a front-wheel estimate.
    yield 'contact_up_5pct_height',[{**r,'xy':r['xy']-np.array([0,r['half'][1]*2/.15*.05])} for r in rows]
    smoothed=[]
    times=[r['t'] for r in rows]
    for r in rows:
        near=[q for q in rows[bisect_left(times,r['t']-.15):bisect_right(times,r['t']+.15)] if q['run']==r['run']]
        if len(near)<3:smoothed.append(r);continue
        t=np.array([q['t']-r['t'] for q in near]);xy=np.array([q['xy'] for q in near])
        fit=np.linalg.lstsq(np.column_stack((np.ones(len(t)),t)),xy,rcond=None)[0]
        smoothed.append({**r,'xy':fit[0],'derived_origin':'offline_local_linear_smoothed'})
    yield 'offline_local_linear_smoothed',smoothed


def two_observation_motion(rows):
    """Deliberately noisy short-track sensitivity, NEVER production eligible.

    Two consecutive observations only; no missing-frame bridging or reconstruction.
    Tests sensitivity to the existing minimum support, not a validated replacement.
    """
    out={}
    for a,b in zip(rows,rows[1:]):
        dt=b['t']-a['t']
        if b['frame']!=a['frame']+1 or a['run']!=b['run'] or not 0<dt<=p.MAX_GAP:continue
        out[b['frame']]={**b,'velocity':(b['xy']-a['xy'])/dt,'fit_rmse_px':0.,
            'derived_origin':'experimental_two_observation_secant','uncertainty_validated':False}
    return out
