import pytest

from cyclescope.service import speed_methods, speed_warnings


GATE={'lines': [[[0,0],[0,20]], [[50,0],[50,20]]], 'distance_feet':25}


def test_save_warnings_are_advisory_and_independent():
    one={'frame':100,'point':[0,10]}
    two={'frame':101,'point':[1,11]}
    result=speed_warnings.assess({'0_crossing':one,'1_crossing':two},{'fps':30},GATE,2.5)
    assert {x['code'] for x in result['issues']}=={
        'same_physical_line','short_elapsed','pair_speed_outside_range','saved_speed_outside_range'}
    assert result['pair_elapsed_s']==pytest.approx(1/30)
    assert result['pair_mph']>35
    two['frame']=100
    tied=speed_warnings.assess({'0_crossing':one,'1_crossing':two},{'fps':30},GATE)
    assert 'zero_elapsed' in {x['code'] for x in tied['issues']}
    assert tied['pair_mph'] is None


def test_mixed_gate_speed_never_becomes_manual_reference(monkeypatch):
    monkeypatch.setattr(speed_methods,'partition',lambda video:'development')
    monkeypatch.setattr(speed_methods,'read',lambda path:{})
    monkeypatch.setattr(speed_methods,'development_references',lambda:{})
    state={'id':'abc123def4','meta':{'fps':30},
           'analysis':{'speeds':{'4':{'source':'mixed_gate_contacts','median_mph':13.78}}}}
    track={'id':4,'speed_contacts':{'0_crossing':{'frame':50,'point':[0,10]}}}
    result=speed_methods.comparison(state,track,GATE)
    manual=next(m for m in result['methods'] if m['id']=='manual')
    assert manual['mph'] is None and not manual['reference_eligible']
    assert len(manual['crossings'])==1
    track['speed_contacts']['1_crossing']={'frame':90,'point':[50,10]}
    manual=speed_methods.comparison(state,track,GATE)['methods'][0]
    assert manual['mph']>0 and not manual['reference_eligible']


def test_baxter_automatic_points_and_mixed_speeds_remain_withheld(monkeypatch):
    monkeypatch.setattr(speed_methods,'partition',lambda video:None)
    state={'id':'abc123def4','camera_view_name':'Baxter','meta':{'fps':30}}
    auto={'speeds':{'4':{'source':'mixed_gate_contacts','median_mph':13.78}},
          'speed_diagnostics':{'4':{'suggested_crossings':{'0_crossing':{'frame':4}}}}}
    assert not speed_methods.mask_automatic(state,auto)['speeds']
    assert not speed_methods.mask_automatic(state,auto)['speed_diagnostics']
    report=speed_methods.comparison(state,{'id':4},GATE)
    assert report['withheld']
    assert [m['id'] for m in report['methods']]==['manual','frozen']
    assert not report['methods'][1]['crossings']


def test_saved_speed_warnings_are_cyclist_only():
    state={'meta':{'fps':30},'speed_overrides':{'4':{'mph':50}}}
    assert not speed_warnings.for_track(state,{'id':4,'cls':'car'},GATE)
    assert speed_warnings.for_track(state,{'id':4,'cls':'cyclist'},GATE)[0]['code']=='saved_speed_outside_range'


def test_exposed_manual_pair_keeps_speed_without_reference_eligibility(monkeypatch):
    from cyclescope.service import invalid_marks
    monkeypatch.setattr(speed_methods,'partition',lambda video:'development')
    monkeypatch.setattr(speed_methods,'read',lambda path:{})
    monkeypatch.setattr(speed_methods,'development_references',lambda:{('abc123def4','4'):{
        (1,50,(0,10)),(2,90,(50,10))}})
    monkeypatch.setattr(invalid_marks,'reference_exposure',lambda video,track:'re-reviewed with automatic estimate visible')
    state={'id':'abc123def4','meta':{'fps':30}}
    track={'id':4,'speed_contacts':{'0_crossing':{'frame':50,'point':[0,10]},'1_crossing':{'frame':90,'point':[50,10]}}}
    result=speed_methods.comparison(state,track,GATE)
    assert result['methods'][0]['mph']>0
    assert not result['methods'][0]['reference_eligible']
    assert result['manual_reference_exposure']=='re-reviewed with automatic estimate visible'


def test_primary_method_metrics_do_not_drop_abstentions():
    from cyclescope.service import speed_method_results as results
    rows=[
        {'video':'a','reference':10,'methods':{'ensemble':{'mph':11,'accepted':True}}},
        {'video':'b','reference':20,'methods':{'ensemble':{'mph':None,'accepted':False}}},
    ]
    r=results.summaries(rows,('ensemble',),draws=20)['ensemble']
    assert (r['eligible'],r['predicted'],r['without_speed'],r['needs_review'])==(2,1,1,1)
    assert r['metrics']['difference_from_manual_mean']['value']==-4
    assert r['metrics']['bias']['value']==1
    assert r['metrics']['acceptance']['value']==.5


def test_live_crossing_allow_short_gap_but_no_extrapolation():
    from cyclescope.service import live_speed
    def box(f,x):
        return {'frame':f+1,'foot_x':x,'foot_y':10,'box_w':20,'coasted':0}
    track={'source':'repository','observations':[box(0,-10),box(3,12),box(12,40),box(16,60)]}
    hits,notes,_=live_speed.estimate(track,{'fps':30},GATE,[],allow_gap=True)
    assert sorted(hits)==[0,1]
    assert 'Interpolated' in notes[0]
    assert hits[0]['point']==[0,10]
    assert hits[1]['point']==[50,10]
    strict,_,_=live_speed.estimate(track,{'fps':30},GATE,[],allow_gap=False)
    assert not strict
    track['observations'][-1]['frame']=100
    clean,notes,_=live_speed.estimate(track,{'fps':30},GATE,[],allow_gap=True)
    assert sorted(clean)==[0]
    assert 'closer' in notes[1]


def test_live_job_protects_holdout_and_baxter(monkeypatch):
    from cyclescope.service import speed_method_jobs
    track={'id':4,'cls':'cyclist'}
    monkeypatch.setattr(speed_methods,'partition',lambda video:'test')
    assert not speed_method_jobs.can_run({'id':'test-video'},track,GATE)
    monkeypatch.setattr(speed_methods,'partition',lambda video:None)
    assert not speed_method_jobs.can_run({'id':'baxter-video','camera_view_name':'Baxter'},track,GATE)
    assert speed_method_jobs.can_run({'id':'new-video','camera_view_name':'Other Path'},track,GATE)


def test_live_results_fill_missing_methods_without_replacing_saved_results(monkeypatch):
    monkeypatch.setattr(speed_methods,'partition',lambda video:'development')
    monkeypatch.setattr(speed_methods,'development_references',lambda:{})
    saved={'videos':{'video':{'4':{'frozen':{'1':{'frame':10,'point':[0,10]}}}}}}
    monkeypatch.setattr(speed_methods,'read',lambda path:saved if path.name=='development_website_predictions.json' else {})
    state={'id':'video','meta':{'fps':30}}
    track={'id':4}
    live={'artifacts':{'model':'abc'},'methods':{
        'frozen':{'1':{'frame':12,'point':[0,10]}},
        'hybrid':{'1':{'frame':13,'point':[0,10]},'2':{'frame':43,'point':[50,10]}}}}
    result=speed_methods.comparison(state,track,GATE,live_result=live)
    by_id={m['id']:m for m in result['methods']}
    assert by_id['frozen']['crossings'][0]['frame']==10
    assert by_id['hybrid']['mph']>0 and by_id['hybrid']['provenance']=='Generated on this video'


def test_projected_crossing_handles_observation_values_saved_as_strings():
    track={'source':'repository','observations':[
        {'frame':'11','foot_x':'2','foot_y':'4','box_w':'10','coasted':'0'},
        {'frame':'13','foot_x':'6','foot_y':'8','box_w':'10','coasted':'0'},
    ]}
    assert speed_methods.projected_point(track,{'fps':30},[(0,0),(0,10)],11)==[0,6]


def test_blind_pair_is_separate_and_requires_two_physical_lines(tmp_path,monkeypatch):
    from cyclescope.service import blind_speed_review
    monkeypatch.setattr(speed_methods,'partition',lambda video:'development')
    state={'id':'abc123def4','name':'Test','meta':{'fps':30,'frames':200,'width':100,'height':30}}
    track={'id':4,'source':'repository','boxes':[[50,0,0,20,20],[90,40,0,60,20]],
           'speed_contacts':{'0_crossing':{'frame':60,'point':[0,10]}}}
    clip=blind_speed_review.clip_info(tmp_path,state,track,GATE)
    assert 'speed_contacts' not in clip
    pair=[{'frame':50,'point':[0,10]},{'frame':90,'point':[50,10]}]
    with pytest.raises(ValueError,match='not seen'):
        blind_speed_review.save(tmp_path,state,track,GATE,'Reviewer',False,pair)
    with pytest.raises(ValueError,match='Line 2'):
        blind_speed_review.save(tmp_path,state,track,GATE,'Reviewer',True,[pair[0],{'frame':90,'point':[0,10]}])
    saved=blind_speed_review.save(tmp_path,state,track,GATE,'Reviewer',True,pair)
    assert saved['saved'] and len(blind_speed_review.saved(tmp_path,4))==1
    assert track['speed_contacts']['0_crossing']['frame']==60
    with pytest.raises(ValueError,match='already saved'):
        blind_speed_review.save(tmp_path,state,track,GATE,'Reviewer',True,pair)
