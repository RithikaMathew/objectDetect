from pathlib import Path
import hashlib,json,collections,statistics,copy,sys
import numpy as np
from cyclescope.service import pixel_interactions as p
root=Path.cwd()
def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
source=[Path('docs/RESEARCH_BRIEFING.md'),*Path('cyclescope/service').glob('*.py'),*Path('cyclescope/frontend/src').glob('*')]
source+=[Path('vision3/best/test_colonial/code')/f for f in ('xclip_overlay_v19_colonial.py','clearance_metrics.py','run_batch4.sh')]
source=[x for x in source if x.is_file()]
saved=json.loads(Path('reports/interaction_review/20261123_scope/results.json').read_text())
statepaths=[Path('cyclescope/data/jobs')/jid/'state.json' for jid in saved]
before={str(x):sha(x) for x in source+statepaths}
records=[]
for jid,previous in saved.items():
 path=Path('cyclescope/data/jobs')/jid/'state.json';s=json.loads(path.read_text());a=s.get('analysis',{});ev=a.get('events',[])
 rec=dict(job_id=jid,name=s['name'],source_sha256=before[str(path)],matches_Nov23_state_hash=before[str(path)]==previous['source_state_sha256'],
  saved_candidates=len(ev),saved_decisions=dict(collections.Counter(s.get('decisions',{}).values())),scope=s.get('interaction_settings'),
  merge_audits=len(s.get('track_merge_history',[])),interaction_decision_audits=len(s.get('interaction_decision_audit',[])))
 # Target two representative current videos; use saved PTS cache without invoking ffprobe/cache writers.
 if jid in ('16f2efafd3','54b848d73d'):
  cache=path.parent/'interaction_frame_times.json';cached=json.loads(cache.read_text());times=cached['times']
  zone=np.asarray(a.get('pixel_interactions',{}).get('zone',{}).get('polygon_px') or previous['info']['zone']['polygon_px'],np.float32)
  targets={e['cyclist_id'] for e in ev}|{e['other_id'] for e in ev}
  # All subjects and a bounded sample of vehicle IDs used by their saved pairs.
  subjects=[t for t in s['tracks'] if t['cls'] in ('person','cyclist') and not t.get('deleted') and not t.get('suppressed')]
  vehicles=[t for t in s['tracks'] if t['id'] in targets and t['cls'] not in ('person','cyclist')][:8]
  metrics=[]
  for track in subjects+vehicles:
   rows,rejected=p.samples(track,times,zone);fits=p.motion(rows)
   intervals=collections.Counter(int(b['frame'])-int(a['frame']) for a,b in zip(rows,rows[1:]))
   gaps=[b['t']-a['t'] for a,b in zip(rows,rows[1:])]
   metrics.append(dict(id=track['id'],cls=track['cls'],source=track['source'],observed_points=len(rows),excluded_points=rejected,
    span_s=(rows[-1]['t']-rows[0]['t']) if rows else 0,continuous_runs=len({r['run'] for r in rows}),usable_fit_frames=len(fits),
    frame_interval_counts=dict(intervals),median_interval_s=statistics.median(gaps) if gaps else None,
    manual_crossing_clicks=len(track.get('speed_contacts',{}))))
  anchor_frames=sorted({e['frame'] for e in ev if e['frame']+1<len(times)})
  bad=[f for f in anchor_frames if int((times[f]+(times[f+1]-times[f])/2)*s['meta']['fps']+1e-3)!=f]
  rec.update(timestamp_source='existing cached presentation timestamps; no cache writes',
   cache_identity_matches_video=cached.get('identity')==[(path.parent/'video.mp4').stat().st_size,(path.parent/'video.mp4').stat().st_mtime_ns],
   cached_frame_count=len(times),reported_fps=s['meta']['fps'],checked_anchor_frames=len(anchor_frames),fps_midpoint_mapping_mismatches=len(bad),
   sampled_tracks=metrics,vehicle_sampling='first eight paired vehicle tracks in saved track order, diagnostic only')
 records.append(rec);print(jid,len(ev),flush=True)
 del s
# Controlled counterexamples against unchanged functions, no saved observations involved.
def rows(points):
 return [dict(frame=i,t=i*.1,xy=np.array(xy,float),half=np.array([.1,.1]),zone=True,run=0) for i,xy in enumerate(points)]
zone=np.asarray([[0,0],[100,0],[100,100],[0,100]],np.float32)
a=rows([(70,70)]*12);b=rows([(90,90)]*12)
a[1]['xy']=np.array([3.,3.]);b[2]['xy']=np.array([3.,3.]);a[5]['xy']=np.array([5.,5.]);b[10]['xy']=np.array([5.,5.])
ca=p.occupancy(a,2.,zone);cb=p.occupancy(b,2.,zone)
combined=p.pet_result(a,b,2.,zone,(ca,cb))
valid=p.pet_result(a,b,2.,zone,({(2,2):ca[(2,2)]},{(2,2):cb[(2,2)]}))
assert combined['status']=='insufficient_data' and valid['status']=='calculated'
# Coarse cell sharing without any exact rectangular overlap.
x=rows([(2.1,2.1)]);y=rows([(3.9,2.1)]);coarse=p.pet_result(x,y,8.,zone)
assert coarse.get('simultaneous_occupancy') and np.linalg.norm(x[0]['xy']-y[0]['xy'])>sum(r['half'][0] for r in (x[0],y[0]))
# Two positions following parallel paths, with enough lateral separation: absence of TTC is expected.
x=rows([(10+i,20) for i in range(8)]);y=rows([(10+i,70) for i in range(8)])
parallel=p.evaluate_pair(x,y,zone,2.)
assert parallel[0]['status']=='no_predicted_collision' and parallel[1]['status']=='no_shared_occupancy'
# A manual/model merge currently loses manual per-observation origin tags.
from cyclescope.service import review
mixed={'tracks':[dict(id=1,source='manual',cls='cyclist',keys={'1':[0,0,4,8]},boxes=[[1,0,0,4,8]]),
 dict(id=2,source='repository',cls='cyclist',boxes=[[5,0,0,4,8]],observations=[dict(frame=6,foot_x=2,foot_y=8,box_w=4,box_h=8,coasted=0)])]}
review.merge(mixed,1,2)
origins=[r.get('point_source') for r in mixed['tracks'][1]['observations']]
assert 'manual_keyframe' in origins and None in origins
result=dict(date='2026-11-24',authority='docs/RESEARCH_BRIEFING.md, confirmed by owner',mode='read-only source/saved-data inspection and synthetic current-function probes',
 source_hashes={k:v for k,v in before.items() if k not in {str(x) for x in statepaths}},by_video=records,
 synthetic_probes=dict(pet_masking=dict(combined=combined,supported_other_episode=valid),
  coarse_cell_overlap_without_rectangle_overlap=coarse,parallel_expected=dict(ttc=parallel[0]['status'],pet=parallel[1]['status']),
  mixed_merge_point_sources=origins,notes='Per-row manual tag survives merge; detector observations lack an explicit origin tag. No production merge was performed.'),
 historical_results_reference='reports/interaction_review/20261123_scope/summary.json',
 caution='Saved candidate fields are not a fresh analysis run; current review decisions may differ from the frozen report. Historical manual examples are assisted, not independently validated ground truth.')
after={str(x):sha(x) for x in source+statepaths}
result['protected_sources_and_14_states_unchanged']=before==after
assert before==after,'A protected file changed during audit; inspect concurrent edits'
Path('/tmp/cyclescope_readonly_audit_20261124.json').write_text(json.dumps(result,indent=2,default=lambda v:v.tolist() if isinstance(v,np.ndarray) else v))
print(json.dumps(dict(unchanged=result['protected_sources_and_14_states_unchanged'],saved_candidates=sum(r['saved_candidates'] for r in records),changed_state_hashes_since_previous=sum(not r['matches_Nov23_state_hash'] for r in records),pet_masking_status=combined['status'],other_episode_pet=valid['value_s']),indent=2))
