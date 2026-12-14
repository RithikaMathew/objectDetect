import copy
from cyclescope.service import gate_speed, review


def gate():
    return dict(id='gate',lines=[[[0,0],[0,10]],[[10,0],[10,10]]],distance_feet=25,assumption='assumed',provenance={})


def track(xs,source='repository'):
    return dict(id=1,cls='cyclist',source=source,boxes=[[i,x-1,1,x+1,5]for i,x in enumerate(xs)],
        observations=[dict(frame=i+1,foot_x=x,foot_y=5,coasted=0) for i,x in enumerate(xs)])


def test_both_directions_and_finite_lines():
    for xs in ([-2.5,2.5,7.5,12.5],[12.5,7.5,2.5,-2.5]):
        t=track(xs);speed,status=gate_speed.estimate(t,{'fps':1},gate())
        assert abs(speed['median_mph']-25/2*3600/5280)<1e-8
        assert not speed['primary_eligible']
        assert speed['reference_point']=='bounding_box_bottom_center'
    t=track([-2.5,2.5,7.5,12.5])
    for r in t['observations']:r['foot_y']=15
    speed,_=gate_speed.estimate(t,{'fps':2},gate())
    assert speed['extended_lines_used'] and speed['equivalent_rate']
    assert gate_speed.crossing((-5,15),(5,15),gate()['lines'][0]) is None


def test_missing_coasted_and_repeated_crossings_are_not_invented():
    t=track([-5,5,15]);t['observations'][1]['coasted']=1
    assert gate_speed.estimate(t,{'fps':1},gate())[0] is None
    t=track([-5,5,15]);t['observations'][1]['frame']=20;t['observations'][2]['frame']=21
    assert gate_speed.estimate(t,{'fps':1},gate())[0] is None
    t=track([-5,5,-5,5,15]);speed,status=gate_speed.estimate(t,{'fps':1},gate())
    assert speed is None and 'Multiple' in status


def test_manual_display_interpolation_is_not_measurement():
    t=track([-5,5,15],source='manual');t['keys']={'0':[-6,1,-4,5],'2':[14,1,16,5]}
    assert gate_speed.estimate(t,{'fps':1},gate())[0] is None


def test_mixed_merge_preserves_real_observations_kept_overlap_and_undo():
    model=track([-5,5,15]);manual=track([100],source='manual');manual.update(id=2,keys={'1':[0,1,2,5]},boxes=[[1,0,1,2,5]])
    for source,target in ((manual,model),(model,manual)):
        s={'tracks':copy.deepcopy([source,target])};before=copy.deepcopy(s['tracks'])
        review.merge(s,source['id'],target['id']);merged=s['tracks'][1]
        assert merged['source']=='merged'
        rows=gate_speed.observed(merged);assert len(rows)==3
        assert next(r for r in rows if int(r['frame'])==2)['foot_x']==1
        review.undo(s,s['track_merge_history'][0]['id']);assert s['tracks']==before


def test_registry_scope_dimensions_and_reviewed_override_priority(tmp_path,monkeypatch):
    import json
    from cyclescope.service import repository
    folder=tmp_path/'cyclescope/config';folder.mkdir(parents=True)
    g={**gate(),'source_directory':'camera/session','image_size':[720,480]}
    (folder/'timing_gates.json').write_text(json.dumps([g]))
    s={'remote_source':{'path':'/archive/camera/session/hour.mp4'},'meta':{'width':720,'height':480,'fps':1},'tracks':[track([-2.5,2.5,7.5,12.5])], 'speed_overrides':{'1':{'mph':8,'reason':'human'}}}
    monkeypatch.setattr(repository,'ROOT',tmp_path)
    monkeypatch.setattr(repository,'_analyze',lambda s:dict(speeds={},speed_status={}))
    out=repository.analyze(s);assert out['speeds']['1']['median_mph']==8
    assert out['computed_speeds']['1']['source']=='automatic_gate'
    s['meta']['width']=1280;assert gate_speed.config(tmp_path,s) is None
    s['meta']['width']=720;s['remote_source']['path']='/archive/other/session/hour.mp4';assert gate_speed.config(tmp_path,s) is None


def test_current_speed_prefers_manual_second_pair_over_first_pair_tracking(tmp_path):
    rider = track([-2.5, 2.5, 7.5, 12.5])
    marks = {'0_crossing': dict(frame=0, point=[0, 5]),
             '1_crossing': dict(frame=3, point=[10, 5])}
    rider['timing_pair_contacts'] = {'second': marks}
    camera = dict(gate(), image_size=[720, 480], additional_pairs=[
        dict(id='second', lines=gate()['lines'], distance_feet=44)])
    state = dict(id='fixture', tracks=[rider], timing_gate=camera,
                 meta=dict(fps=1, width=720, height=480))

    def measure():
        out = dict(speeds={}, speed_status={})
        gate_speed.apply(tmp_path, state, out)
        return out['speeds']['1']

    speed = measure()
    assert speed['source'] == 'reviewed_gate_contacts'
    assert speed['timing_pair_id'] == 'second'
    assert speed['median_mph'] == 10
    marks['1_crossing']['frame'] = 1
    assert measure()['source'] == 'automatic_gate'
