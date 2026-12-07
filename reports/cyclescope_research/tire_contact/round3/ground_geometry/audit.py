"""Ground-plane evidence audit using frozen development camera geometry only."""
import csv
import json
import sys
from collections import Counter,defaultdict
from pathlib import Path

import cv2
import numpy as np

HERE=Path(__file__).resolve().parent
ROUND=HERE.parent
REPO=HERE.parents[4]
sys.path[:0]=[str(REPO),str(ROUND)]
from dev_guard import load,check,log
from cyclescope.service.gate_speed import config

NAMES={
    'Pleasant Hill Path':('s08_pleasant_hill_path','Pleasant Hill'),
    'Rinehart Path':('s09_rinehart_path','Rinehart/CST'),
    'West Orange Path':('s11_west_orange_path','West Orange/Park'),
}
FT_PER_M=1/.3048


def read(p):
    return json.loads(p.read_text())


def world(matrix,point):
    q=matrix@np.array([*point,1.])
    if not np.isfinite(q).all() or abs(q[2])<1e-8:
        raise ValueError('Invalid projection')
    return q[:2]/q[2]


def horizontal(line,y):
    a,b=np.asarray(line)
    return [float(a[0]+(y-a[1])*(b[0]-a[0])/(b[1]-a[1])),float(y)]


def main():
    allowed,_=load()
    export=REPO/'manual/analysis/final_batch_export.json'
    workbook=REPO/'vision3/best/test_colonial/exp_results/speed_reference_readiness_20261023/all_reference_records.csv'
    snapshots=REPO/'vision3/best/test_colonial/exp_results/scale_validation/20261118T021129Z_68a1ca5f/remote_inputs/calibrations'
    registered=REPO/'cyclescope/config/timing_gates.json'
    sources={site:(HERE/'west_orange_calibration.json' if camera.startswith('s11') else snapshots/f'{camera}.json')
             for site,(camera,_) in NAMES.items()}
    models=read(export)['calibrations']
    with workbook.open() as stream:
        refs=list(csv.DictReader(stream))
    grouped=defaultdict(Counter)
    for video,item in allowed.items():
        check(video,allowed)
        site=item['site']
        if site not in NAMES:
            continue
        path=REPO/item['playback_path']
        state=read(path.with_name('state.json'))
        gate=config(REPO,state)
        if not gate:
            grouped[site]['missing_gate']+=1
            continue
        identity=dict(id=gate.get('id'),lines=gate['lines'],distance_ft=gate['distance_feet'],
                      size=[state['meta']['width'],state['meta']['height']])
        grouped[site][json.dumps(identity,sort_keys=True)]+=1
    data={}
    for site,(camera,alias) in NAMES.items():
        groups=grouped[site]
        if len(groups)!=1 or 'missing_gate' in groups:
            raise ValueError(f'Unresolved development geometry groups for {site}')
        gate,count=next(iter(groups.items()))
        gate=json.loads(gate)
        cal=read(sources[site])
        h=np.asarray(cal['H'],float)
        assert np.allclose(h,models[camera]['calibration']['H'],rtol=0,atol=1e-12)
        assert np.linalg.matrix_rank(h)==3
        hull=np.asarray(cal['hull'],np.float32).reshape(-1,1,2)
        ylow=max(min(a[1],b[1]) for a,b in gate['lines'])
        yhigh=min(max(a[1],b[1]) for a,b in gate['lines'])
        model_distances=[]
        for fraction in (0.,.25,.5,.75,1.):
            y=ylow+fraction*(yhigh-ylow)
            pp=[horizontal(line,y) for line in gate['lines']]
            feet=float(np.linalg.norm(world(h,pp[1])-world(h,pp[0]))*FT_PER_M)
            model_distances.append(dict(relative_overlap_depth=fraction,image_y=y,points=pp,raw_ft=feet,
                inside_hull=[cv2.pointPolygonTest(hull,tuple(p),False)>=0 for p in pp]))
        known=gate['distance_ft']
        anchor=model_distances[2]['raw_ft']
        scale=known/anchor
        for row in model_distances:
            row['scaled_ft']=row['raw_ft']*scale
            row['pct_vs_gate_nominal']=100*(row['scaled_ft']/known-1)
        endpoints=[tuple(p) for seg in gate['lines'] for p in seg]
        site_refs=[r for r in refs if r['street']==alias]
        data[site]=dict(camera=camera,development_videos=count,gate=gate,
            original_learned_gate_ft=anchor,original_learned_gate_error_pct=100*(anchor/known-1),
            scale_factor=scale,fitted_gate_ft=anchor*scale,fitted_gate_error_pct=100*(anchor*scale/known-1),
            diagnostic_gate_sections=model_distances,
            original_support_hull_y_range=[float(hull[:,:,1].min()),float(hull[:,:,1].max())],
            gate_y_range=[min(p[1] for p in endpoints),max(p[1] for p in endpoints)],
            gate_endpoints_inside_hull=sum(cv2.pointPolygonTest(hull,p,False)>=0 for p in endpoints),
            gate_endpoints_total=len(endpoints),car_tracks=cal.get('car_tracks'),car_boxes=cal.get('car_boxes'),
            workbook_zone_lengths={f:dict(Counter(r['zone_length_feet'] for r in site_refs if r['facility']==f))
                                   for f in sorted({r['facility'] for r in site_refs})},
            matrix_det=float(np.linalg.det(h)),calibration_record=str(sources[site].relative_to(REPO)),
            independent_path_distance=None,independent_path_distance_error_pct=None,
            validation='Road-trained homography exists; path-scale validation blocked by no independent surveyed same-plane endpoints and extrapolation beyond the learned support hull.')
    out=HERE/'audit.json'
    out.write_text(json.dumps(data,indent=2)+'\n')
    log('ground_geometry_development_audit',dict(seed=20261204,holdout_used=False,independent_error_threshold_pct=10,
        gate_anchor='midpoint of shared vertical span; same image-row intersects both segments'),
        [export,workbook,registered,*sources.values(),out])
    for site,d in data.items():
        print(site,d['development_videos'],d['original_learned_gate_ft'],d['original_learned_gate_error_pct'],
              d['scale_factor'],[(r['relative_overlap_depth'],r['pct_vs_gate_nominal']) for r in d['diagnostic_gate_sections']],
              d['original_support_hull_y_range'],d['gate_y_range'])


if __name__=='__main__':
    main()
