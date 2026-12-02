"""Opt-in pair types and conflict outlines preserve default metric kernels."""
import copy
import numpy as np
import pytest
from cyclescope.service import interaction_settings as cfg, pixel_interactions as p
from tests.test_pixel_interactions import state


def test_default_scope_matches_explicit_legacy_scope(tmp_path):
    s=state();before=copy.deepcopy(s)
    old,info=p.analyze(tmp_path,s)
    s['interaction_settings']={'pair_types':list(cfg.DEFAULT_TYPES),'conflict_polygon_px':None}
    new,_=p.analyze(tmp_path,s)
    assert [{k:v for k,v in e.items() if k!='pair_type'} for e in new]==old
    assert before=={k:v for k,v in s.items() if k!='interaction_settings'}
    assert info['cell_size_px']==2


@pytest.mark.parametrize('partner,kind',[('cyclist','cyclist_cyclist'),('person','cyclist_person')])
def test_additional_pair_types_are_opt_in_and_not_duplicated(tmp_path,partner,kind):
    s=state();s['tracks'][1]['cls']=partner
    assert not p.analyze(tmp_path,s)[0]
    s['interaction_settings']={'pair_types':[kind]}
    events,info=p.analyze(tmp_path,s)
    assert len(events)==1 and events[0]['pair_type']==kind
    assert events[0]['cyclist_id']!=events[0]['other_id']
    assert info['pairs_evaluated']==1
    assert all(f['code'] not in ('multiple_vehicle_neighborhood','low_image_motion_vehicle') for f in events[0]['review_diagnostics']['flags'])


def test_disabled_vehicle_pair_type_excludes_vehicle_pairs(tmp_path):
    s=state();s['interaction_settings']={'pair_types':['cyclist_person']}
    assert not p.analyze(tmp_path,s)[0]


def test_polygon_clips_to_strip_and_excludes_distant_shared_path(tmp_path):
    s=state();assert p.analyze(tmp_path,s)[0]
    s['interaction_settings']={'conflict_polygon_px':[[20,60],[80,60],[80,90],[20,90]]}
    events,info=p.analyze(tmp_path,s)
    assert not events and info['zone']['source']=='user_conflict_polygon'
    strip=np.asarray([[10,0],[90,0],[90,100],[10,100]],np.float32)
    settings={'conflict_polygon_px':[[0,20],[60,20],[60,80],[0,80]]}
    zone=cfg.effective_zone(strip,settings,100,100)
    assert np.min(zone[:,0])==pytest.approx(10)
    assert np.max(zone[:,0])==pytest.approx(60)


@pytest.mark.parametrize('points',[
    [[1,1],[2,2]], [[-1,1],[10,1],[10,10]], [[1,1],[20,20],[1,20],[20,1]],
    [[1,1],[20,1],[10,10],[20,20],[1,20]], [[1,1],[float('nan'),2],[3,3]],
])
def test_invalid_polygon_rejected(points):
    with pytest.raises(ValueError):cfg.validate_polygon(points,100,100)


def test_disjoint_polygon_rejected():
    strip=np.asarray([[10,0],[90,0],[90,100],[10,100]],np.float32)
    with pytest.raises(ValueError):cfg.effective_zone(strip,{'conflict_polygon_px':[[1,1],[5,1],[5,5],[1,5]]},100,100)


def test_scope_api_audits_and_rejects_calibrated_or_invalid_without_mutating(monkeypatch):
    from cyclescope.service import main
    s=state();s['analysis']={};calls=[]
    monkeypatch.setattr(main,'load',lambda jid:s)
    monkeypatch.setattr(main,'refresh',lambda jid,value:calls.append(jid) or value)
    body=main.InteractionSettings(pair_types=['cyclist_vehicle'],conflict_polygon_px=[[20,20],[80,20],[80,80],[20,80]])
    main.set_interaction_settings('fixture',body)
    assert len(s['interaction_settings_audit'])==1 and calls==['fixture']
    before=copy.deepcopy(s)
    bad=main.InteractionSettings(pair_types=['cyclist_person'],conflict_polygon_px=[[1,1],[2,2]])
    with pytest.raises(main.HTTPException):main.set_interaction_settings('fixture',bad)
    assert s==before
    s['analysis']['calibrated']=True
    with pytest.raises(main.HTTPException):main.set_interaction_settings('fixture',body)
    assert calls==['fixture']


def test_frozen_review_sample_is_deterministic_unique_and_metric_hidden():
    from tools.audit_interaction_scope import sample_manifest
    details={'job':{'source_state_sha256':'snapshot','events':[dict(key=f'1-{i}',cyclist_id=1,subject_cls='cyclist',other_id=i,other_cls='car',frame=i,time_s=float(i),metrics={'ttc':{'value_s':i/100}}) for i in range(2,52)]}}
    first=sample_manifest(details)
    changed=copy.deepcopy(details)
    for event in changed['job']['events']:event['metrics']['ttc']['value_s']=999
    assert sample_manifest(changed)==first
    assert first['population_size']==50 and len(first['rows'])==30
    assert len({r['event_key'] for r in first['rows']})==30
    assert all('metrics' not in r and 'category' not in r and 'ttc' not in r for r in first['rows'])
    assert 'confirmed_near_miss' not in first['categories']
    assert sample_manifest({})['rows']==[]


def test_explicit_image_roi_works_without_fabricated_timing_gate(tmp_path):
    s=state();s.pop('timing_gate');before=copy.deepcopy(s)
    events,info=p.analyze(tmp_path,s)
    assert events and info['zone']['source']=='default_whole_image'
    s['interaction_settings']={'pair_types':list(cfg.DEFAULT_TYPES),'conflict_polygon_px':[[0,0],[100,0],[100,100],[0,100]]}
    events,info=p.analyze(tmp_path,s)
    assert events and info['zone']['source']=='user_image_roi'
    assert info['zone']['gate_id'] is None and info['zone']['reference_distance_feet'] is None
    assert 'timing_gate' not in s and 'calibration' not in s
    assert before=={k:v for k,v in s.items() if k!='interaction_settings'}


def test_image_roi_api_is_audited_without_gates(monkeypatch):
    from cyclescope.service import main
    s=state();s.pop('timing_gate');s['analysis']={}
    monkeypatch.setattr(main,'load',lambda jid:s)
    monkeypatch.setattr(main,'refresh',lambda jid,value:value)
    main.set_interaction_settings('fixture',main.InteractionSettings(pair_types=list(cfg.DEFAULT_TYPES),conflict_polygon_px=[[0,0],[100,0],[100,100],[0,100]]))
    assert len(s['interaction_settings_audit'])==1
    assert 'timing_gate' not in s


def test_manual_flag_does_not_invent_metrics_or_change_tracks(monkeypatch):
    from cyclescope.service import main
    s=state();s['meta']['frames']=100;s['analysis']={};before=copy.deepcopy(s['tracks'])
    monkeypatch.setattr(main,'load',lambda jid:s)
    monkeypatch.setattr(main,'refresh',lambda jid,value,**kw:value)
    main.flag_possible_near_miss('fixture',main.PossibleNearMiss(subject_id=1,other_id=2,frame=5,note='Close pass'))
    assert s['manual_encounters'][0]['metrics'] is None
    assert s['manual_encounters'][0]['source']=='manual_review'
    assert s['tracks']==before and len(s['manual_encounter_audit'])==1
    with pytest.raises(main.HTTPException):main.flag_possible_near_miss('fixture',main.PossibleNearMiss(subject_id=1,other_id=1,frame=5))


def test_review_bookmark_keeps_metric_anchor_and_annotations_unchanged(monkeypatch):
    from cyclescope.service import main
    s=state();s['meta']['frames']=100
    event=dict(key='1-2',frame=30,metrics={'ttc':{'value_s':.2}})
    original=copy.deepcopy(s)
    monkeypatch.setattr(main,'load',lambda jid:s)
    monkeypatch.setattr(main.repository,'analyze',lambda value:{'events':[event]})
    monkeypatch.setattr(main,'refresh',lambda jid,value,**kw:value)
    main.set_review_moment('fixture','1-2',main.ReviewMoment(frame=15))
    assert s['interaction_review_moments']['1-2']['frame']==15
    assert event['frame']==30 and event['metrics']['ttc']['value_s']==.2
    assert s['tracks']==original['tracks']
    assert len(s['interaction_moment_audit'])==1
