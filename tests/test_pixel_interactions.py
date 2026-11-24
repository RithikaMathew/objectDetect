import copy
import numpy as np
import pytest
from cyclescope.service import pixel_interactions as p, repository

ZONE=np.asarray([[0,0],[100,0],[100,100],[0,100]],np.float32)


def rows(points,start=0,dt=.05):
 return [dict(frame=start+i,t=(start+i)*dt,xy=np.array(xy,float),half=np.array([2.,2.]),zone=True,run=0) for i,xy in enumerate(points)]


def test_crossing_predicts_overlap_and_footprint_sensitivity():
 a=rows([(10+2*i,50) for i in range(6)])
 b=rows([(50,10+2*i) for i in range(6)])
 ttc,pet=p.evaluate_pair(a,b,ZONE,2.)
 assert ttc['status']=='calculated' and 0<ttc['value_s']<5
 assert len(ttc['footprint_sensitivity_s'])==3
 assert ttc['footprint_sensitivity_s'][0]>=ttc['value_s']>=ttc['footprint_sensitivity_s'][2]


def test_parallel_laterally_separated_is_not_a_collision():
 a=rows([(10+i,20) for i in range(8)])
 b=rows([(10+i,70) for i in range(8)])
 ttc,pet=p.evaluate_pair(a,b,ZONE,2.)
 assert ttc['status']=='no_predicted_collision' and ttc['value_s'] is None
 assert pet['status']=='no_shared_occupancy'


def test_sequential_pet_without_any_simultaneous_frames():
 a=rows([(10+5*i,50) for i in range(15)])
 b=rows([(10+5*i,50) for i in range(15)],start=40)
 ttc,pet=p.evaluate_pair(a,b,ZONE,2.)
 assert ttc['status']=='no_temporal_overlap'
 assert pet['status']=='calculated' and pet['value_s']>1
 assert pet['interval_s'][0]<=pet['value_s']<=pet['interval_s'][1]
 assert not pet['simultaneous_occupancy']


def test_truncated_pet_boundaries_do_not_invent_exit_or_entry():
 a=rows([(50,50)]);b=rows([(50,50)],start=20)
 ttc,pet=p.evaluate_pair(a,b,ZONE,2.)
 assert pet['status']=='insufficient_data' and pet['value_s'] is None
 assert ttc['status']=='no_temporal_overlap'


def test_observed_overlap_reports_zero_not_missing():
 a=rows([(40+i,50) for i in range(8)])
 ttc,pet=p.evaluate_pair(a,copy.deepcopy(a),ZONE,2.)
 assert ttc['status']=='calculated' and ttc['value_s']==0
 assert pet['status']=='calculated' and pet['value_s']==0


def test_diverging_paths_and_prediction_outside_zone():
 a=rows([(10-i,20) for i in range(6)])
 b=rows([(80+i,80) for i in range(6)])
 assert p.evaluate_pair(a,b,ZONE,2.)[0]['status']=='no_predicted_collision'
 aa=dict(xy=np.array([120.,50]),velocity=np.array([10.,0]),half=np.array([2.,2.]))
 bb=dict(xy=np.array([150.,50]),velocity=np.array([-10.,0]),half=np.array([2.,2.]))
 assert p.swept(aa,bb,1.,ZONE) is None


def test_pts_not_fps_and_coasted_or_missing_frames_split_motion():
 track=dict(source='repository',observations=[dict(frame=i+1,foot_x=20+i,foot_y=50,box_w=4,box_h=20,coasted=int(i==3)) for i in range(8)])
 times=[0,.04,.12,.16,.21,.25,.30,.36]
 rr,rejected=p.samples(track,times,ZONE)
 assert rr[2]['t']==.12 and rejected==1
 assert rr[2]['run']!=rr[3]['run']
 assert 4 not in p.motion(rr)  # only one real observation since the missing frame
 assert all(r['frame']!=3 for r in rr)


def state():
 def track(tid,cls,ys):
  return dict(id=tid,cls=cls,source='repository',deleted=False,boxes=[],observations=[dict(frame=i+1,foot_x=30+2*i,foot_y=ys,box_w=4,box_h=20,coasted=0) for i in range(10)])
 return dict(id='fixture123',meta=dict(width=100,height=100,fps=999,frames=10,frame_timestamps_s=[i*.05 for i in range(10)]),
  timing_gate=dict(id='test',image_size=[100,100],distance_feet=25,assumption='owner confirmed zone distance',provenance={},lines=[[[10,10],[10,90]],[[90,10],[90,90]]]),tracks=[track(1,'cyclist',30),track(2,'car',30)])


def test_zone_only_no_metres_and_distance_does_not_change_pixel_metrics(tmp_path):
 s=state();before=copy.deepcopy(s)
 events,info=p.analyze(tmp_path,s)
 assert info['status']=='evaluated' and events
 assert events[0]['metrics']['coordinate_units']=='pixels' and events[0]['min_dist_m'] is None
 s['timing_gate']['distance_feet']=25000
 assert p.analyze(tmp_path,s)[0]==events
 s=before;s['tracks'][0]['observations']=[{**r,'foot_x':2} for r in s['tracks'][0]['observations']]
 assert p.analyze(tmp_path,s)[0]==[]


def test_missing_or_invalid_pts_and_gate_have_explicit_status(tmp_path):
 s=state();s['meta']['frame_timestamps_s']=[0,0]
 events,info=p.analyze(tmp_path,s)
 assert not events and info['status']=='insufficient_data' and 'timestamps' in info['reason']
 s.pop('timing_gate');assert 'timing lines' in p.analyze(tmp_path,s)[1]['reason']


def test_calibrated_branch_unchanged_and_fallback_does_not_supply_speed(monkeypatch,tmp_path):
 s=state();monkeypatch.setattr(repository,'ROOT',tmp_path)
 result=repository.analyze(s)
 assert not result['calibrated'] and result['events'][0]['mode']=='pixel_approximate'
 assert result['trajectory_speeds']=={}
 # Calibrated branch must never invoke the fallback.
 s['calibration']=dict(image_points=[[0,0],[100,0],[100,100],[0,100]],world_points_metres=[[0,0],[10,0],[10,10],[0,10]])
 monkeypatch.setattr(p,'analyze',lambda *a:pytest.fail('Calibrated branch invoked pixel fallback'))
 result=repository.analyze(s)
 assert result['calibrated'] and 'pixel_interactions' not in result
 assert result['provenance']['interactions']=='clearance_metrics.pair_metrics'


def test_real_pts_cache_sorts_packet_display_order_and_never_uses_fps(tmp_path,monkeypatch):
 import json
 from types import SimpleNamespace
 video=tmp_path/'video.mp4';video.write_bytes(b'synthetic')
 calls=[]
 def probe(args,**kwargs):
  calls.append(args)
  return SimpleNamespace(stdout=json.dumps(dict(streams=[dict(codec_name='h264',nb_frames='3')],packets=[dict(pts_time='4.00'),dict(pts_time='4.12'),dict(pts_time='4.04')])))
 monkeypatch.setattr(p.subprocess,'run',probe)
 st=video.stat();times=p._decoded_times(str(video),st.st_size,st.st_mtime_ns)
 assert times==pytest.approx([0,.04,.12])
 assert '-show_packets' in calls[0]
 assert (tmp_path/'interaction_frame_times.json').exists()


def test_invalid_calibration_uses_fallback_and_speed_formula_unchanged(tmp_path,monkeypatch):
 from cyclescope.service import gate_speed
 s=state();s['calibration']=dict(image_points=[[i,0]for i in range(4)],world_points_metres=[[i,0]for i in range(4)])
 # Explicit reviewer crossing points isolate the unchanged speed calculation.
 s['tracks'][0]['speed_contacts']={'0_crossing':dict(frame=1,point=[10,30]),'1_crossing':dict(frame=8,point=[90,30])}
 monkeypatch.setattr(repository,'ROOT',tmp_path)
 expected=gate_speed.estimate(s['tracks'][0],s['meta'],gate_speed.config(tmp_path,s))[0]
 result=repository.analyze(s)
 assert not result['calibrated'] and result['pixel_interactions']['calibration_rejection']
 assert result['speeds']['1']==expected


def test_missing_frame_in_pet_boundary_remains_insufficient():
 a=rows([(10+5*i,50)for i in range(15)])
 b=rows([(10+5*i,50)for i in range(15)],start=40)
 # An isolated shared-cell observation cannot establish either boundary.
 a=[a[7]];b=[b[7]]
 assert p.pet_result(a,b,2.,ZONE)['status']=='insufficient_data'


def test_temporal_bucket_neighbors_without_shared_space_are_excluded(tmp_path):
 s=state()
 for r in s['tracks'][1]['observations']:r['foot_y']=70
 audit=[];events,info=p.analyze(tmp_path,s,audit=audit)
 assert events==[] and info['pairs_evaluated']==1 and info['candidate_pairs']==0
 assert not audit[0]['included']
 assert audit[0]['pet']['eligibility']['code']=='no_shared_conflict_area'
 assert audit[0]['ttc']['eligibility']['code']=='no_predicted_collision'


def test_sequential_pet_is_a_candidate_without_temporal_overlap(tmp_path):
 s=state();s['meta']['frame_timestamps_s']=[i*.05 for i in range(100)]
 s['meta']['frames']=100
 for r in s['tracks'][1]['observations']:r['frame']+=40
 events,info=p.analyze(tmp_path,s)
 assert len(events)==1 and info['pet_eligible_pairs']==1 and info['ttc_eligible_pairs']==0
 assert events[0]['metrics']['ttc']['status']=='no_temporal_overlap'
 assert events[0]['metrics']['pet']['status']=='calculated'
 assert events[0]['frame']>=40 and events[0]['time_s']>=2


def test_shared_area_outside_ten_seconds_is_not_a_pet_candidate():
 a=rows([(10+5*i,50)for i in range(15)])
 b=rows([(10+5*i,50)for i in range(15)],start=400)
 ttc,pet=p.evaluate_pair(a,b,ZONE,2.)
 assert not pet['eligibility']['eligible']
 assert pet['eligibility']['code']=='shared_area_outside_window'
 assert ttc['status']=='no_temporal_overlap'


def test_plausible_following_envelopes_can_have_no_predicted_collision():
 a=rows([(10+i,50)for i in range(8)])
 b=rows([(30+i,50)for i in range(8)])
 ttc,_=p.evaluate_pair(a,b,ZONE,2.)
 assert not ttc['eligibility']['eligible'] and ttc['status']=='no_predicted_collision'
 assert ttc['eligible_samples']>0


def test_continuity_review_does_not_relax_short_gaps():
 track=dict(source='repository',observations=[dict(frame=f,foot_x=20+f,foot_y=50,box_w=4,box_h=20,coasted=0)for f in (1,2,4,5,6)])
 rr,_=p.samples(track,[i/30 for i in range(10)],ZONE)
 assert rr[1]['run']!=rr[2]['run'] and not p.motion(rr)
 assert p.HORIZON==5 and p.PET_WINDOW==10 and p.MAX_GAP==.20


def test_get_job_recalculates_old_saved_candidates(tmp_path,monkeypatch):
 from cyclescope.service import main
 s=state();s['status']='ready';s['analysis']={'events':[{'key':'3-1249'}]}
 for r in s['tracks'][1]['observations']:r['foot_y']=70
 monkeypatch.setattr(main,'load',lambda jid:copy.deepcopy(s))
 monkeypatch.setattr(repository,'ROOT',tmp_path)
 out=main.get_job('fixture123')
 assert out['analysis']['events']==[]
 assert out['analysis']['pixel_interactions']['implementation']=='pixel_pairing_v2'
 assert s['analysis']['events'][0]['key']=='3-1249'
