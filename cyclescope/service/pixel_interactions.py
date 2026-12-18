"""Exploratory image-plane interactions. No pixel-to-metre conversion.

Footprints are box-width x bottom-15%-of-box-height proxies, not physical surfaces.
The monitoring region is the image-clipped strip between the extended timing lines.
"""
import json
import math
import os
import subprocess
import threading
from collections import defaultdict
from functools import lru_cache
from . import team_paths
from pathlib import Path

import cv2
import numpy as np
from . import gate_speed, interaction_settings, interaction_windows as windows

HORIZON = 5.0
MAX_GAP = .20
PET_WINDOW = 10.0
_timestamp_lock = threading.Lock()


@lru_cache(maxsize=8)
def _decoded_times(path, size, mtime):
    """Cache presentation timestamps in display order; never infer VFR timing from FPS."""
    video=Path(path);cache=video.with_name('interaction_frame_times.json' if video.name=='video.mp4' else video.name+'.pts.json')
    identity=[size,mtime]
    with _timestamp_lock:
        if cache.exists():
            try:
                saved=json.loads(cache.read_text())
                if saved['identity']==identity:return saved['times']
            except (ValueError,KeyError):pass
        try:
            # MP4 H.264/HEVC samples are access units. Sorted packet PTS map to
            # display order, avoiding a full multi-hour decode on every first review.
            result=subprocess.run(['ffprobe','-v','error','-select_streams','v:0','-show_packets','-show_streams',
                '-show_entries','stream=codec_name,nb_frames:packet=pts_time','-of','json',path],capture_output=True,text=True,timeout=60,check=True)
            probe=json.loads(result.stdout);stream=probe['streams'][0]
            times=sorted(float(r['pts_time']) for r in probe['packets'])
            if stream['codec_name'] not in ('h264','hevc','mpeg4','av1') or int(stream.get('nb_frames',0))!=len(times):
                result=subprocess.run(['ffprobe','-v','error','-select_streams','v:0','-show_frames',
                    '-show_entries','frame=best_effort_timestamp_time','-of','json',path],capture_output=True,text=True,timeout=180,check=True)
                times=[float(r['best_effort_timestamp_time']) for r in json.loads(result.stdout)['frames']]
            if not times or not all(math.isfinite(t) for t in times) or any(b<=a for a,b in zip(times,times[1:])):return ()
            start=times[0];times=[t-start for t in times]
            tmp=cache.with_suffix(f'.{os.getpid()}.tmp');tmp.write_text(json.dumps(dict(identity=identity,times=times)));tmp.replace(cache)
            return times
        except (OSError,ValueError,KeyError,IndexError,subprocess.SubprocessError):return ()


def frame_times(root,state):
    supplied=state.get('meta',{}).get('frame_timestamps_s')
    if supplied is not None:return supplied
    jid=str(state.get('id',''))
    if not jid.isalnum():return ()
    video=team_paths.shared('jobs', os.getenv('DATA_DIR',str(Path(root)/'cyclescope/data/jobs')))/jid/'video.mp4'
    try:
        st=video.stat();return _decoded_times(str(video),st.st_size,st.st_mtime_ns)
    except OSError:
        from .video_cache import local_clip
        local=local_clip(video.parent,state)
        if not local:return ()
        st=local.stat()
        return _decoded_times(str(local),st.st_size,st.st_mtime_ns)


def zone_polygon(lines,width,height):
    """Clip image by the inward half-plane of each line, oriented toward the other."""
    poly=[[0.,0.],[float(width),0.],[float(width),float(height)],[0.,float(height)]]
    if len(lines)!=2:raise ValueError('Two timing lines are required')
    for i,(a,b) in enumerate(lines):
        dx,dy=b[0]-a[0],b[1]-a[1]
        if math.hypot(dx,dy)<1:raise ValueError('Timing line is degenerate')
        other=np.mean(lines[1-i],axis=0)
        side=lambda p:dx*(p[1]-a[1])-dy*(p[0]-a[0])
        ref=side(other)
        if abs(ref)<1e-6:raise ValueError('Timing lines do not define a usable zone')
        signed=lambda p:side(p)*(1 if ref>0 else -1)
        clipped=[]
        for p,q in zip(poly,poly[1:]+poly[:1]):
            sp,sq=signed(p),signed(q)
            if sp>=0:clipped.append(p)
            if (sp>=0)!=(sq>=0):
                u=sp/(sp-sq);clipped.append([p[j]+u*(q[j]-p[j]) for j in (0,1)])
        poly=clipped
    if len(poly)<3:raise ValueError('Monitoring zone is empty')
    return np.asarray(poly,np.float32)


def intersects(rect,zone):
    x0,y0,x1,y1=rect
    if x1<=x0 or y1<=y0:return False
    area,_=cv2.intersectConvexConvex(np.asarray([[x0,y0],[x1,y0],[x1,y1],[x0,y1]],np.float32),zone)
    return area>0


def samples(track,times,zone):
    result=[];rejected=0;last=-math.inf
    ordered=[]
    for r in gate_speed.observed(track):
        try:ordered.append((int(r['frame']),r))
        except (ValueError,TypeError,KeyError):rejected+=1
    for _,r in sorted(ordered,key=lambda item:item[0]):
        try:
            if int(r.get('coasted',0)) or any(str(r.get(k,'')).lower() in ('1','true','yes') for k in ('predicted','interpolated')):
                rejected+=1;continue
            frame=int(r['frame'])-1
            t=float(times[frame]) if 0<=frame<len(times) else float('nan')
            x,y,w,h=[float(r[k]) for k in ('foot_x','foot_y','box_w','box_h')]
            if not all(math.isfinite(v) for v in (t,x,y,w,h)) or w<=0 or h<=0 or t<=last:
                rejected+=1;continue
            last=t
            half=np.array([w/2,h*.15/2])
            result.append(dict(frame=frame,t=t,xy=np.array([x,y]),half=half,
                zone=intersects([x-half[0],y-half[1],x+half[0],y+half[1]],zone)))
        except (ValueError,TypeError,KeyError,IndexError):rejected+=1
    # Split at missing frames as well as time gaps. Do not bridge occlusions.
    run=0
    for i,r in enumerate(result):
        if i and (r['frame']!=result[i-1]['frame']+1 or r['t']-result[i-1]['t']>MAX_GAP):run+=1
        r['run']=run
    return result,rejected


def motion(rows):
    out={};runs=defaultdict(list)
    for r in rows:runs[r['run']].append(r)
    for rr in runs.values():
        for i,r in enumerate(rr):
            # Causal local fit: no future or predicted observations.
            nearby=[]
            for j in range(i,-1,-1):
                prev=rr[j]
                if r['t']-prev['t']>.5:break
                nearby.append(prev)
            if len(nearby)<3 or nearby[0]['t']-nearby[-1]['t']<.10:continue
            t=np.array([p['t']-r['t'] for p in nearby]);xy=np.array([p['xy'] for p in nearby])
            fit=np.linalg.lstsq(np.column_stack([np.ones(len(t)),t]),xy,rcond=None)[0]
            residual=float(np.sqrt(np.mean((xy-(fit[0]+t[:,None]*fit[1]))**2)))
            out[r['frame']]={**r,'velocity':fit[1],'fit_rmse_px':residual}
    return out


def swept(a,b,scale,zone):
    rel=b['xy']-a['xy'];vel=b['velocity']-a['velocity'];half=(a['half']+b['half'])*scale
    enter,leave=0.,HORIZON
    for p,v,h in zip(rel,vel,half):
        if abs(v)<1e-9:
            if abs(p)>h:return None
        else:
            lo,hi=sorted(((-h-p)/v,(h-p)/v));enter=max(enter,lo);leave=min(leave,hi)
            if enter>leave:return None
    # Test the overlap just after first contact (a touching boundary has zero area).
    tau=min(leave,enter+1e-5)
    pa=a['xy']+a['velocity']*tau;pb=b['xy']+b['velocity']*tau
    low=np.maximum(pa-a['half']*scale,pb-b['half']*scale)
    high=np.minimum(pa+a['half']*scale,pb+b['half']*scale)
    if intersects([*low,*high],zone):return float(enter)
    # An overlap can begin outside the strip and move into it. Sample only this
    # rare case; retain its 50 ms prediction-zone sampling uncertainty.
    for tau in np.arange(enter+.05,leave+1e-6,.05):
        pa=a['xy']+a['velocity']*tau;pb=b['xy']+b['velocity']*tau
        low=np.maximum(pa-a['half']*scale,pb-b['half']*scale)
        high=np.minimum(pa+a['half']*scale,pb+b['half']*scale)
        if intersects([*low,*high],zone):return float(tau)
    return None


def occupancy(rows,cell,zone):
    cells=defaultdict(list)
    for r in rows:
        if not r['zone']:continue
        low=np.floor((r['xy']-r['half'])/cell).astype(int);high=np.floor((r['xy']+r['half'])/cell).astype(int)
        if np.prod(high-low+1)>4096:continue
        for x in range(low[0],high[0]+1):
            for y in range(low[1],high[1]+1):
                # Shared cell must intersect the zone; rasterization is conservative.
                if intersects([x*cell,y*cell,(x+1)*cell,(y+1)*cell],zone):cells[x,y].append(r)
    out={}
    for key,rr in cells.items():
        spans=[]
        for r in rr:
            if spans and r['run']==spans[-1][-1]['run'] and r['frame']==spans[-1][-1]['frame']+1:spans[-1].append(r)
            else:spans.append([r])
        out[key]=spans
    return out


def pet_result(a,b,cell,zone,cached=None):
    ca,cb=cached if cached is not None else (occupancy(a,cell,zone),occupancy(b,cell,zone))
    lookup_a={r['frame']:r for r in a};lookup_b={r['frame']:r for r in b}
    best=None;uncertain=False;shared=False
    for key in ca.keys()&cb.keys():
        shared=True
        for aa in ca[key]:
            for bb in cb[key]:
                first,second,lf,ls=(aa,bb,lookup_a,lookup_b) if aa[0]['t']<=bb[0]['t'] else (bb,aa,lookup_b,lookup_a)
                if first[-1]['t']>=second[0]['t']:
                    candidate=dict(value_s=0.,interval_s=[0.,0.],frame=second[0]['frame'],time_s=second[0]['t'],cell=list(key),simultaneous_occupancy=True)
                else:
                    gap=second[0]['t']-first[-1]['t']
                    if gap>PET_WINDOW:continue
                    exit_after=lf.get(first[-1]['frame']+1);entry_before=ls.get(second[0]['frame']-1)
                    if not exit_after or not entry_before or exit_after['run']!=first[-1]['run'] or entry_before['run']!=second[0]['run']:
                        uncertain=True;continue
                    lo=entry_before['t']-exit_after['t'];hi=gap
                    candidate=dict(value_s=(max(0.,lo)+hi)/2,interval_s=[lo,hi],frame=second[0]['frame'],time_s=second[0]['t'],cell=list(key),simultaneous_occupancy=False)
                if best is None or candidate['value_s']<best['value_s']:best=candidate
    if best:
        if not best['simultaneous_occupancy'] and best['interval_s'][0]<0:
            return dict(status='insufficient_data',**{**best,'value_s':None},reason='Entry/exit sampling intervals overlap; occupancy ordering is uncertain.')
        return dict(status='calculated',**best,reason='Approximate shared-cell occupancy timing; interval includes frame sampling, not geometry error.')
    return dict(status='insufficient_data' if uncertain else 'no_shared_occupancy',value_s=None,
        reason='Shared-cell entry/exit is truncated or hidden by missing observations.' if uncertain else f'No supported shared-cell occupancy within {PET_WINDOW:g} seconds.',shared_cells=shared)


def ttc_support(a,b,am,bm,zone):
    """Candidate support using existing five-second in-zone footprint predictions.

    Envelopes are a coarse prefilter; actual simultaneous future overlap is
    required for a TTC-only candidate. No new pixel distance threshold, enlarged
    footprint, interpolated sample or relaxed fit.
    """
    if min(a[-1]['t'],b[-1]['t'])<max(a[0]['t'],b[0]['t']):
        return dict(eligible=False,code='no_temporal_overlap',reason='No temporal overlap between observed tracks; TTC cannot compare different times.')
    common=sorted(am.keys()&bm.keys())
    if not common:
        return dict(eligible=False,code='insufficient_velocity_fits',reason='Observed time ranges overlap, but there are no simultaneous usable velocity fits. Fits require real continuous observations spanning 0.10 seconds.')
    for frame in common:
        aa,bb=am[frame],bm[frame]
        if abs(aa['t']-bb['t'])>1e-6:continue
        envelopes=[]
        for r in (aa,bb):
            end=r['xy']+r['velocity']*HORIZON
            envelopes.append((np.minimum(r['xy'],end)-r['half'],np.maximum(r['xy'],end)+r['half']))
        low=np.maximum(envelopes[0][0],envelopes[1][0]);high=np.minimum(envelopes[0][1],envelopes[1][1])
        if intersects([*low,*high],zone) and swept(aa,bb,1.,zone) is not None:
            return dict(eligible=True,code='predicted_in_zone_overlap',frame=frame,time_s=aa['t'],reason='Simultaneous observed velocity fits predict footprint overlap inside the monitoring zone within five seconds.')
    return dict(eligible=False,code='no_predicted_collision',reason='Usable simultaneous observations do not predict in-zone footprint overlap within five seconds. This comparison is not a TTC candidate.')


def pet_support(ca,cb):
    """Independent sequential PET eligibility; simultaneous observations unnecessary."""
    shared=ca.keys()&cb.keys()
    if not shared:
        return dict(eligible=False,code='no_shared_conflict_area',reason='No shared occupied pixel conflict cells inside the monitoring zone.')
    # Sort for stable event anchors across processes (cell sets have no time order).
    best=None
    for key in sorted(shared):
        for aa in ca[key]:
            for bb in cb[key]:
                gap=max(0.,bb[0]['t']-aa[-1]['t'],aa[0]['t']-bb[-1]['t'])
                if gap>PET_WINDOW:continue
                later=aa[0] if aa[0]['t']>=bb[0]['t'] else bb[0]
                support=dict(eligible=True,code='shared_occupancy_within_window',cell=list(key),frame=later['frame'],time_s=later['t'],separation_s=gap,
                    reason='Observed footprints occupy shared in-zone pixel cells within the existing 10-second window; entry/exit completeness is assessed separately.')
                if best is None or support['time_s']<best['time_s']:best=support
    return best or dict(eligible=False,code='shared_area_outside_window',reason='Shared occupied pixel cells exist, but passages are separated by more than 10 seconds.')


def evaluate_pair(a,b,zone,cell,prepared=None):
    am,bm=(prepared[0][0],prepared[1][0]) if prepared else (motion(a),motion(b));common=sorted(am.keys()&bm.keys());hits=[];eligible=0
    for frame in common:
        aa,bb=am[frame],bm[frame]
        if abs(aa['t']-bb['t'])>1e-6:continue
        eligible+=1
        value=swept(aa,bb,1.,zone)
        if value is not None:hits.append((value,frame,aa,bb))
    if hits:
        value,frame,aa,bb=min(hits,key=lambda h:h[0])
        sensitivity=[swept(aa,bb,s,zone) for s in (.75,1.,1.25)]
        ttc=dict(status='calculated',value_s=value,frame=frame,time_s=aa['t'],
            footprint_sensitivity_s=sensitivity,fit_rmse_px=max(aa['fit_rmse_px'],bb['fit_rmse_px']),
            reason='Approximate constant pixel-velocity footprint overlap inside the monitoring zone; five-second horizon.')
    else:
        ttc=dict(status='no_predicted_collision' if eligible else 'insufficient_data',value_s=None,
            reason='No predicted footprint overlap in the zone within five seconds at eligible observed times.' if eligible else 'No simultaneous continuous observed velocity fits; need three samples spanning 0.10 seconds.')
    ttc['eligible_samples']=eligible
    ttc['sampling_gap_max_s']=max((y['t']-x['t'] for rr in (a,b) for x,y in zip(rr,rr[1:]) if x['run']==y['run']),default=None)
    ttc['discontinuous_runs']=[len({r['run'] for r in rr}) for rr in (a,b)]
    ca,cb=(prepared[0][1],prepared[1][1]) if prepared else (occupancy(a,cell,zone),occupancy(b,cell,zone))
    ts=ttc_support(a,b,am,bm,zone)
    if ttc['status']=='calculated':
        # A calculated in-zone overlap is itself sufficient spatial support.
        ts.update(eligible=True,code='predicted_in_zone_overlap',frame=ttc['frame'],time_s=ttc['time_s'])
    elif ts['code']=='no_temporal_overlap':
        ttc.update(status='no_temporal_overlap',reason=ts['reason'])
    elif not ts['eligible']:
        ttc['reason']=ts['reason']
    ttc['eligibility']=ts
    pet=pet_result(a,b,cell,zone,(ca,cb));ps=pet_support(ca,cb);pet['eligibility']=ps
    if not ps['eligible']:pet['reason']=ps['reason']
    return ttc,pet


def analyze(root,state,*,audit=None,motion_estimator=None):
    meta=state.get('meta') or {};gate=gate_speed.config(root,state)
    base=dict(implementation='pixel_pairing_v2',mode='pixel_approximate',status='not_performed',zone=None,
        warning='Image-plane estimates, not calibrated TTC/PET or proof of physical conflict. Perspective, contact proxies and footprint assumptions remain unvalidated.',
        horizon_s=HORIZON,maximum_observation_gap_s=MAX_GAP,pet_search_window_s=PET_WINDOW,prediction_zone_sampling_s=.05,
        footprint='Detected box width × bottom 15% of box height, centered at bottom-contact proxy; fixed during each prediction. Sensitivity uses 75%/125% size.',
        timestamp_source='video_presentation_timestamps_in_display_order',pairs_evaluated=0)
    settings=state.get('interaction_settings') or {}
    pair_types=settings.get('pair_types',list(interaction_settings.DEFAULT_TYPES))
    base['pair_types']=pair_types
    try:
        zone=interaction_settings.review_zone(gate,settings,meta['width'],meta['height'])
    except (ValueError,KeyError,TypeError) as exc:return [],{**base,'reason':str(exc)}
    base['zone']=dict(polygon_px=zone.tolist(),gate_id=(gate or {}).get('id'),reference_distance_feet=(gate or {}).get('distance_feet'),
        definition='Image-only review area (whole image by default); no timing lines or physical scale.' if not gate else 'User conflict outline clipped to the yellow-line strip.' if settings.get('conflict_polygon_px') else 'Image-clipped region between extended yellow lines; includes adjacent road/grass. Reference distance is not used for pixel metric conversion.',
        source=('user_image_roi' if settings.get('conflict_polygon_px') else 'default_whole_image') if not gate else 'user_conflict_polygon' if settings.get('conflict_polygon_px') else 'extended_timing_lines')
    try:times=[float(t) for t in frame_times(root,state)]
    except (ValueError,TypeError):times=[]
    if not times or not all(math.isfinite(float(t)) for t in times) or any(float(b)<=float(a) for a,b in zip(times,times[1:])):
        return [],{**base,'reason':'Decoded frame timestamps unavailable or nonmonotonic; FPS-derived timing is not substituted.'}
    cell=max(2.,min(meta['width'],meta['height'])/60);base['cell_size_px']=cell
    subjects=[];vehicles=[];rejected=0
    timing={}
    selected,skipped=windows.select(state,times,PET_WINDOW,diagnostics=timing)
    screen=dict(vehicles_skipped=skipped,vehicles_processed=0,without_samples=0,subjects_outside_zone=0)
    base['screening']=dict(counts=screen,intervals={},timing=timing)
    for track in selected:
        if track.get('deleted') or track.get('suppressed') or track['cls'] not in ('cyclist','person','car','bus','truck','vehicle','other_vehicle'):continue
        rows,n=samples(track,times,zone);rejected+=n
        if not rows:
            screen['without_samples']+=1
            continue
        if track['cls']=='cyclist':
            base['screening']['intervals'][str(track['id'])]=windows.intervals(rows)
        if track['cls'] in interaction_settings.VEHICLES:screen['vehicles_processed']+=1
        # Vehicle motion outside the strip can predict entry within the horizon.
        item=(track,rows)
        (subjects if track['cls'] in ('cyclist','person') else vehicles).append(item)
    vehicles=windows.restrict_vehicles(subjects,vehicles,pair_types,PET_WINDOW)
    screen['vehicles_skipped']+=screen['vehicles_processed']-len(vehicles)
    screen['vehicles_processed']=len(vehicles)
    screen['vehicle_ids']=[v['id'] for v,_ in vehicles]
    events=[]
    base['ttc_status_counts']={};base['pet_status_counts']={}
    base['excluded_pair_reasons']={};base['insufficient_evidence_pairs']=0;base['candidate_pairs']=0; base['ttc_eligible_pairs']=0; base['pet_eligible_pairs']=0
    targets=vehicles+[item for item in subjects if ('cyclist_cyclist' in pair_types and item[0]['cls']=='cyclist') or ('cyclist_person' in pair_types and item[0]['cls']=='person')]
    if subjects and not targets and skipped:
        return [],{**base,'status':'evaluated','reason':'No vehicle tracks near the selected road users in time.','rejected_observations':rejected}
    if not subjects or not targets:return [],{**base,'status':'insufficient_evidence','reason':'Insufficient reliable timestamped subject/vehicle observations with valid box dimensions.','rejected_observations':rejected}
    # Temporal buckets avoid comparing every cyclist with an entire day's vehicles.
    buckets=defaultdict(set)
    for i,(_,rows) in enumerate(targets):
        for k in range(int(rows[0]['t']//PET_WINDOW)-1,int(rows[-1]['t']//PET_WINDOW)+2):buckets[k].add(i)
    prepared={}
    def prepare(rows):
        key=id(rows)
        if key not in prepared:prepared[key]=((motion_estimator or motion)(rows),occupancy(rows,cell,zone))
        return prepared[key]
    seen_pairs=set()
    for subject,a in subjects:
        if not any(r['zone'] for r in a):
            screen['subjects_outside_zone']+=1
            continue
        candidates=set()
        for k in range(int(a[0]['t']//PET_WINDOW),int(a[-1]['t']//PET_WINDOW)+1):candidates.update(buckets[k])
        for i in sorted(candidates):
            vehicle,b=targets[i]
            pair_kind=interaction_settings.pair_type(subject['cls'],vehicle['cls'])
            identity=tuple(sorted((subject['id'],vehicle['id'])))
            if subject['id']==vehicle['id'] or pair_kind not in pair_types or identity in seen_pairs:continue
            seen_pairs.add(identity)
            if not windows.near(a,b,PET_WINDOW):
                screen['outside_context']=screen.get('outside_context',0)+1
                continue
            ttc,pet=evaluate_pair(a,b,zone,cell,(prepare(a),prepare(b)));base['pairs_evaluated']+=1
            if ttc['status']=='insufficient_data' or pet['status']=='insufficient_data':base['insufficient_evidence_pairs']+=1
            te,pe=ttc['eligibility']['eligible'],pet['eligibility']['eligible']
            if audit is not None:audit.append(dict(subject_id=subject['id'],subject_cls=subject['cls'],vehicle_id=vehicle['id'],vehicle_cls=vehicle['cls'],included=te or pe,ttc=ttc,pet=pet))
            if not (te or pe):
                key=ttc['eligibility']['code']+' / '+pet['eligibility']['code']
                counts=base['excluded_pair_reasons'];counts[key]=counts.get(key,0)+1
                continue
            base['candidate_pairs']+=1;base['ttc_eligible_pairs']+=int(te);base['pet_eligible_pairs']+=int(pe)
            for kind,result in (('ttc',ttc),('pet',pet)):
                counts=base[f'{kind}_status_counts'];counts[result['status']]=counts.get(result['status'],0)+1
            replace=None
            if len(events)>=2000:
                base['output_truncated']=True
                if ttc['status']!='calculated' and pet['status']!='calculated':continue
                replace=next((i for i,e in enumerate(events) if all(e['metrics'][k]['status']!='calculated' for k in ('ttc','pet'))),None)
                if replace is None:continue
            anchor=ttc if ttc['status']=='calculated' else pet if pet['status']=='calculated' else ttc['eligibility'] if te else pet['eligibility']
            key=f"{subject['id']}-{vehicle['id']}"
            event=dict(key=key,cyclist_id=subject['id'],subject_cls=subject['cls'],other_id=vehicle['id'],other_cls=vehicle['cls'],
                frame=anchor['frame'],time_s=anchor['time_s'],min_dist_m=None,min_ttc_s=ttc['value_s'],
                calculation_version='pixel_pairing_v2_legacy_metrics',mode='pixel_approximate',severity='exploratory image-space comparison',status=state.get('decisions',{}).get(key,'auto'),
                metrics=dict(ttc=ttc,pet=pet,min_sampled_clearance_m=None,sampled_occupancy_pet_s=pet['value_s'],coordinate_units='pixels',primary_eligible=False))
            if settings:event['pair_type']=pair_kind
            if replace is None:events.append(event)
            else:events[replace]=event
    from . import interaction_review
    base['review_diagnostics']=interaction_review.annotate(events,subjects+vehicles,zone,cell,prepared)
    return events,{**base,'status':'evaluated','rejected_observations':rejected,'reason':'Only spatially and temporally supported pixel candidates are listed. No temporal overlap, insufficient observations, no predicted collision and no shared conflict area are assessed separately.'}
