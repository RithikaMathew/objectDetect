"""Proposed along-road-axis estimator. No axis or geometry is inferred silently."""
import numpy as np
from scipy.stats import theilslopes
import cv2

MPH=2.2369362921


def ara(samples, H, hull, axis, axis_source, lateral_fraction=.25, include_outside=False):
    missing=lambda why:dict(speed_mph=None,reason=why)
    if H is None or hull is None:return missing('missing_homography_or_support_hull')
    if axis is None or not axis_source:return missing('missing_shared_road_axis_with_provenance')
    u=np.asarray(axis,float)
    if u.shape!=(2,) or not np.isfinite(u).all() or np.linalg.norm(u)<1e-9:return missing('invalid_road_axis')
    u=u/np.linalg.norm(u);normal=np.array([-u[1],u[0]])
    segments=[];segment=[];outside=0
    for sample in sorted(samples,key=lambda p:p['pts_s']):
        if sample.get('coasted'):continue
        t=float(sample['pts_s']);p=np.asarray(sample['pixel'],float)
        if not np.isfinite(t) or p.shape!=(2,) or not np.isfinite(p).all():return missing('invalid_observation')
        inside=cv2.pointPolygonTest(np.asarray(hull,np.float32).reshape(-1,1,2),tuple(p),False)>=0
        outside+=not inside
        projected=np.asarray(H,float)@[*p,1]
        valid=np.isfinite(projected).all() and abs(projected[2])>1e-8 and (inside or include_outside)
        if not valid:
            if segment:segments.append(segment);segment=[]
            continue
        if segment and not 0<t-segment[-1][0]<=.5:
            segments.append(segment);segment=[]
        segment.append((t,*(projected[:2]/projected[2])))
    if segment:segments.append(segment)
    eligible=[x for x in segments if len(x)>=3 and x[-1][0]-x[0][0]>=1.5]
    if not eligible:return {**missing('no_contiguous_window_1.5s'), 'outside_samples':int(outside)}
    points=np.asarray(max(eligible,key=lambda x:x[-1][0]-x[0][0]));t=points[:,0]-points[0,0];xy=points[:,1:]
    along=xy@u;slope=float(theilslopes(along,t).slope)
    net=xy[-1]-xy[0];den=abs(float(net@u));lateral=abs(float(net@normal))
    ratio=lateral/den if den>1e-9 else None
    return dict(speed_mph=abs(slope)*MPH,signed_slope_m_s=slope,direction_sign=int(np.sign(slope)),
        endpoint_mph=den/t[-1]*MPH,window_start_s=float(points[0,0]),window_end_s=float(points[-1,0]),n_samples=len(points),
        outside_samples=int(outside),outside_policy='include_exploratory' if include_outside else 'exclude',
        lateral_to_longitudinal_ratio=ratio,lateral_flag=ratio is None or ratio>lateral_fraction,
        lateral_threshold=lateral_fraction,axis_source=axis_source,reason='conditional_on_unvalidated_geometry')


def replay_saved(folder,speed_rows):
    """Replay the original estimator with strict and explicitly transferred hulls."""
    import csv
    import json
    import sys
    from pathlib import Path
    root=Path(__file__).resolve().parents[2]
    sys.path.insert(0,str(root/'vision3/best/test_colonial/code'))
    from metric_trajectory_speed import estimate
    snapshot=Path(folder)/'remote_inputs';added=[];cache={}
    for saved in speed_rows:
        if saved['estimator']!='saved_automatic_partial_track_estimate':continue
        key=saved['clip_key'];camera=key.split('_2019-')[0]
        try:
            if key not in cache:
                directory=snapshot/'windows'/key
                log=json.loads((directory/'run_log.json').read_text())
                calibration=json.loads((snapshot/'calibrations'/(camera+'.json')).read_text())
                with (directory/'trajectories.csv').open() as f:rows=list(csv.DictReader(f))
                cache[key]=(log,calibration,rows)
            log,c,rows=cache[key]
            tid=saved['encounter_id'].rsplit('automatic_',1)[1]
            samples=[r for r in rows if r['track_id']==tid]
            hull=np.asarray(c['hull'],np.float32);H=np.asarray(c['H'])
            full=np.array([[[0,0]],[[log['resolution'][0]-1,0]],[[log['resolution'][0]-1,log['resolution'][1]-1]],[[0,log['resolution'][1]-1]]],np.float32)
            for policy,area in [('strict',hull),('exploratory_transfer',full)]:
                result=estimate(samples,log['fps'],H,area)
                value=None if result['speed_mph']=='' else result['speed_mph']
                added.append({**saved,'estimator':'legacy_replay_'+policy,'speed_mph':value,'n_samples':len([r for r in samples if not int(r.get('coasted',0))]),
                    'status':result['status'],'reason':'unvalidated_learned_map; original estimator unchanged',
                    'fit_windows':result['windows'],'measurement_frame_intervals':result['measurement_frame_intervals'],
                    'replay_difference_from_saved_mph':value-saved['speed_mph'] if value is not None and policy=='exploratory_transfer' else None,
                    'support_hull_status':policy,'source':str(snapshot/'windows'/key/'trajectories.csv'),
                    'frame_time_basis':'original_one_based_detector_frame_ids_divided_by_saved_fps'})
        except (OSError,KeyError,ValueError) as exc:
            added.append({**saved,'estimator':'legacy_replay_strict','speed_mph':None,'status':'unavailable','reason':str(exc)})
    return added
