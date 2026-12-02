import json,hashlib,collections
from pathlib import Path
import numpy as np
from cyclescope.service import pixel_interactions as p
path=Path('cyclescope/data/jobs/16f2efafd3/state.json');raw=path.read_bytes();state=json.loads(raw);times=json.loads((path.parent/'interaction_frame_times.json').read_text())['times'];a=state['analysis'];zone=np.asarray(a['pixel_interactions']['zone']['polygon_px'],np.float32);cell=a['pixel_interactions']['cell_size_px'];tracks={t['id']:t for t in state['tracks']};cache={}
for tid in {e['cyclist_id'] for e in a['events']}|{e['other_id'] for e in a['events']}:
 rows,rejected=p.samples(tracks[tid],times,zone);cache[tid]=(rows,p.motion(rows),rejected)
records=[]
for e in a['events']:
 x,xm,nx=cache[e['cyclist_id']];y,ym,ny=cache[e['other_id']];xx={r['frame']:r for r in x};yy={r['frame']:r for r in y};common=xx.keys()&yy.keys()
 ttc,pet=p.evaluate_pair(x,y,zone,cell)
 records.append(dict(key=e['key'],subject_cls=e['subject_cls'],other_cls=e['other_cls'],observed_points=[len(x),len(y)],excluded_points=[nx,ny],
  span_s=[x[-1]['t']-x[0]['t'],y[-1]['t']-y[0]['t']],continuous_runs=[len({r['run'] for r in x}),len({r['run'] for r in y})],
  usable_velocity_fits=[len(xm),len(ym)],simultaneous_observed_frames=len(common),simultaneous_fit_frames=len(xm.keys()&ym.keys()),
  min_same_frame_center_separation_px=min((float(np.linalg.norm(xx[f]['xy']-yy[f]['xy'])) for f in common),default=None),
  ttc_status=ttc['status'],ttc_value_s=ttc['value_s'],ttc_rejection=ttc.get('eligibility',{}).get('code'),
  pet_status=pet['status'],pet_value_s=pet['value_s'],pet_simultaneous_occupancy=pet.get('simultaneous_occupancy'),
  raw_metrics_match_saved=(ttc==e['metrics']['ttc'] and pet==e['metrics']['pet']),
  anchor_frame=e['frame'],anchor_has_both_display_boxes=all(any(b[0]==e['frame'] for b in tracks[tid]['boxes']) for tid in [e['cyclist_id'],e['other_id']]),
  three_seconds_before_anchor_has_both_boxes=all(any(b[0]==max(0,e['frame']-round(state['meta']['fps']*3)) for b in tracks[tid]['boxes']) for tid in [e['cyclist_id'],e['other_id']])))
assert path.read_bytes()==raw
out=dict(job_id=state['id'],source_sha256=hashlib.sha256(raw).hexdigest(),mode='existing kernels; cached timestamps; no writes to source',
 number_of_pairs=len(records),all_raw_metrics_match_saved=all(r['raw_metrics_match_saved'] for r in records),
 ttc_status_counts=dict(collections.Counter(r['ttc_status'] for r in records)),
 pairs_with_fewer_than_four_vehicle_observations=sum(r['observed_points'][1]<4 for r in records),
 missing_both_boxes_at_anchor=sum(not r['anchor_has_both_display_boxes'] for r in records),
 missing_both_boxes_at_context_jump=sum(not r['three_seconds_before_anchor_has_both_boxes'] for r in records),pairs=records)
Path('/tmp/cyclescope_pair_audit_20261124.json').write_text(json.dumps(out,indent=2));print(json.dumps({k:v for k,v in out.items() if k!='pairs'},indent=2))
for r in records:
 if r['ttc_status'] in ('insufficient_data','calculated'):print({k:r[k] for k in ['key','observed_points','usable_velocity_fits','simultaneous_fit_frames','ttc_status','ttc_value_s']})
