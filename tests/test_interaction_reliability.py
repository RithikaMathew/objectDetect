import copy
import numpy as np
import pytest
from cyclescope.service import interaction_review as r, interaction_experiments as x, pixel_interactions as p
from test_pixel_interactions import rows,ZONE


def test_support_reports_short_interrupted_tracks_and_keeps_metrics():
    a=rows([(20+i,50) for i in range(10)])
    b=rows([(30,50),(31,50)],start=3)
    ttc,pet=p.evaluate_pair(a,b,ZONE,2.)
    e=dict(cyclist_id=1,other_id=2,time_s=0,metrics=dict(ttc=ttc,pet=pet))
    original=copy.deepcopy(e['metrics'])
    r.annotate([e],[({'id':1,'cls':'person'},a),({'id':2,'cls':'car'},b)],ZONE,2.)
    d=e['review_diagnostics']['support']
    assert 'only 2 observed points' in d['ttc_explanation']
    assert d['tracks'][1]['short_track']
    assert e['metrics']==original
    b[-1]={**b[-1],'frame':8,'t':.4,'run':1}
    stats=r.track_support({'id':2,'cls':'car'},b,{})
    assert stats['missing_frames']==4 and stats['continuous_runs']==2


def test_cross_class_duplicate_is_flag_only_and_zero_not_collision():
    a=rows([(30+i,50) for i in range(8)])
    ttc,pet=p.evaluate_pair(a,a,ZONE,2.)
    e=dict(cyclist_id=1,other_id=2,time_s=pet['time_s'],metrics=dict(ttc=ttc,pet=pet))
    r.annotate([e],[({'id':1,'cls':'cyclist'},a),({'id':2,'cls':'car'},a)],ZONE,2.)
    d=e['review_diagnostics']
    assert any(f['code']=='possible_cross_class_duplicate' for f in d['flags'])
    assert not d['identities_merged'] and not d['support']['collision_verified']
    assert d['support']['ttc_zero_image_overlap']
    assert d['support']['anchors']['ttc']['time_s']==ttc['time_s']
    assert d['support']['anchors']['pet']['frame']==pet['frame']


def test_episodes_group_neighbor_cells_and_keep_sequential_passage():
    a=rows([(10+5*i,50) for i in range(15)])
    b=rows([(10+5*i,50) for i in range(15)],start=40)
    out=x.pet_episodes(a,b,2.,ZONE)
    assert out['shared_cell_evidence']>out['episode_count']>0
    assert any(e['supported_min_s'] is not None for e in out['episodes'])
    assert not out['production_enabled']


def test_uncertain_episode_does_not_mask_supported_evidence_or_force_number():
    a=rows([(70,70)]*12,dt=.1);b=rows([(90,90)]*12,dt=.1)
    for rr in (a,b):
        for q in rr:q['half']=np.array([.1,.1])
    a[1]['xy']=b[2]['xy']=np.array([3.,3.]);a[5]['xy']=b[10]['xy']=np.array([5.,5.])
    out=x.pet_episodes(a,b,2.,ZONE)
    assert out['status']=='uncertain' and out['global_value_s'] is None
    assert out['supported_min_s']==pytest.approx(.4)
    assert len(out['episodes'])==2


def test_parallel_unrelated_overlap_and_missing_observations():
    a=rows([(10+i,20) for i in range(8)])
    far=rows([(10+i,70) for i in range(8)])
    assert x.pet_episodes(a,far,2.,ZONE)['status']=='no_shared_occupancy'
    assert x.pet_episodes(a,a,2.,ZONE)['status']=='simultaneous_image_overlap'
    b=rows([(10+i,20) for i in range(8)],start=30)
    out=x.pet_episodes(a,b,2.,ZONE)
    assert out['global_value_s'] is None # truncated boundaries must remain uncertain


def test_repeated_passages_stay_distinct():
    a=rows([(50,50)]*3+[(90,90)]*3+[(50,50)]*3,dt=.1)
    b=rows([(50,50)]*3+[(80,80)]*3+[(50,50)]*3,dt=.1)
    out=x.pet_episodes(a,b,2.,ZONE)
    simultaneous=[e for e in out['episodes'] if e['status']=='simultaneous_image_overlap']
    assert len(simultaneous)==2


def test_calibrated_sequential_fix_opt_in_preserves_legacy():
    from cyclescope.service.repository import pair_metrics
    def metric(rr):
        return [{**q,'frame':q['frame']+1,'inside':True,'pixel':q['xy'],'box_w':4,'box_h':20} for q in rr]
    c=metric(rows([(10+5*i,50) for i in range(15)]))
    v=metric(rows([(10+5*i,50) for i in range(15)],start=40))
    H=np.eye(3);axis=np.array([1.,0.])
    assert pair_metrics(c,v,'car',axis,H) is None
    out=x.calibrated_pair_experiment(c,v,'car',axis,H)
    assert out['legacy'] is None and not out['simultaneous_fit_required_for_pet']
    assert any(e['supported_min_s'] is not None for e in out['pet']['episodes'])
    assert pair_metrics(c,v,'car',axis,H) is None


def test_experimental_variants_do_not_mutate_observed_rows_or_bridge_gaps():
    a=rows([(10+i,50) for i in range(8)]);a[4]['run']=1
    original=copy.deepcopy(a)
    variants=dict(x.variants(a))
    assert variants['baseline'] is a
    assert len(variants['offline_local_linear_smoothed'])==len(a)
    for old,now in zip(original,a):assert np.array_equal(old['xy'],now['xy']) and old['run']==now['run']


def test_episode_scale_invariance_when_geometry_and_cell_scale_together():
    a=rows([(10+5*i,50) for i in range(15)]);b=rows([(10+5*i,50) for i in range(15)],start=40)
    original=x.pet_episodes(a,b,2.,ZONE)
    scaled=lambda rr:[{**r,'xy':r['xy']*3,'half':r['half']*3} for r in rr]
    after=x.pet_episodes(scaled(a),scaled(b),6.,ZONE*3)
    assert after==original


def test_crossing_and_following_experiments_do_not_enable_production():
    a=rows([(10+2*i,50) for i in range(8)]);b=rows([(50,10+2*i) for i in range(8)])
    assert p.evaluate_pair(a,b,ZONE,2.)[0]['status']=='calculated'
    assert not x.pet_episodes(a,b,2.,ZONE)['production_enabled']
    # Same direction, faster follower: catch-up is a valid image prediction.
    follower=rows([(10+3*i,50) for i in range(8)])
    leader=rows([(50+i,50) for i in range(8)])
    assert p.evaluate_pair(follower,leader,ZONE,2.)[0]['status']=='calculated'
    for kind,rr in x.variants(follower):assert [r['frame'] for r in rr]==[r['frame'] for r in follower]


def test_two_point_sensitivity_is_explicit_and_never_bridges_interruption():
    a=rows([(20,50),(21,50)])
    assert not p.motion(a)
    fit=x.two_observation_motion(a)
    assert fit[1]['uncertainty_validated'] is False
    a[1]['run']=1
    assert not x.two_observation_motion(a)


def test_timestamp_endpoint_reads_without_saving_job(monkeypatch):
    from cyclescope.service import main
    state={'id':'fixture'};monkeypatch.setattr(main,'load',lambda jid:state)
    monkeypatch.setattr(p,'frame_times',lambda root,s:[0,.04,.11])
    monkeypatch.setattr(main,'save',lambda *args:pytest.fail('Read endpoint saved job'))
    assert main.interaction_frame_times('fixture')=={'times':[0,.04,.11]}
