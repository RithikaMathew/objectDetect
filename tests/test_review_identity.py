import copy
import pytest
from pathlib import Path
from cyclescope.service import review


def state():
    def track(i,frames):return dict(id=i,cls='cyclist',source='repository',deleted=False,suppressed=False,reviewed=False,
        boxes=[[f,i,0,i+1,2] for f in frames],observations=[dict(frame=f+1,foot_x=i,foot_y=2) for f in frames])
    return dict(tracks=[track(1,[1,2]),track(2,[2,4])],speed_overrides={})


def test_merge_preserves_kept_overlap_and_originals_without_filling_gap():
    s=state();before=copy.deepcopy(s['tracks']);review.merge(s,1,2)
    a,b=s['tracks'];assert a['deleted'] and a['merged_into']==2
    assert [r[0] for r in b['boxes']]==[1,2,4]
    assert b['boxes'][1][1]==2
    assert b['merged_member_ids']==[1,2]
    assert s['track_merge_history'][0]['before']==before
    review.undo(s,s['track_merge_history'][0]['id'])
    assert s['tracks']==before


def test_merge_rejects_different_classes_and_speed_loss_and_undo_later_edits():
    s=state();s['tracks'][0]['cls']='person';before=copy.deepcopy(s)
    with pytest.raises(ValueError):review.merge(s,1,2)
    assert s==before
    s=state();s['speed_overrides']['1']={'mph':8}
    with pytest.raises(ValueError):review.merge(s,1,2)
    s=state();review.merge(s,1,2);s['tracks'][1]['cls']='person'
    with pytest.raises(ValueError,match='later edits'):review.undo(s,s['track_merge_history'][0]['id'])


def test_saved_timings_are_source_scoped_and_not_automatically_assigned(tmp_path,monkeypatch):
    import json
    from cyclescope.service import study
    source='original-hour.mp4';folder=tmp_path/'manual/analysis';folder.mkdir(parents=True)
    (folder/'review_inputs.json').write_text(json.dumps({'entries':[{'key':'hour','source':{'video':source}}]}))
    protocol=tmp_path/'protocol';(protocol/'primary').mkdir(parents=True)
    monkeypatch.setattr(study,'clip_catalog',lambda root:(tmp_path/'run',[{'source_clip':'hour','clip_id':'excerpt'}]))
    monkeypatch.setattr(study,'protocol_folder',lambda *a:protocol)
    monkeypatch.setattr(study,'protocol_read',lambda *a:{'passages':{'rider':dict(passage_id='rider',segments=[{'workbook_assumed_speed_mph':8.4,'delta_s':2}],workbook_distance_assumption={'feet':25},reference_point='front',primary_eligible=False,source_video_sha256='sha',ts='saved')}})
    s=dict(remote_source={'path':source});before=copy.deepcopy(s)
    found=review.timing_measurements(tmp_path,s)
    assert len(found)==1 and s==before and found[0]['mph']==8.4
    assert review.timing_measurements(tmp_path,{'remote_source':{'path':'unrelated.mp4'}})==[]


def test_link_saved_timing_persists_for_one_id_and_rejects_duplicate_binding(tmp_path,monkeypatch):
    from cyclescope.service import main
    from fastapi import HTTPException
    monkeypatch.setattr(main,'DATA',tmp_path)
    monkeypatch.setattr(main.repository,'analyze',lambda s:{})
    monkeypatch.setattr(main.review,'timing_measurements',lambda *a:[{'id':'saved','mph':8.4}])
    jid='abcdef1234';(tmp_path/jid).mkdir();s=state();s.update(id=jid,status='ready');main.save(jid,s)
    main.link_timing(jid,1,main.TimingLink(measurement_id='saved'))
    result=main.load(jid)
    assert result['speed_overrides']['1']['mph']==8.4
    assert result['speed_audit'][0]['source']=='human_rider_timing_match'
    assert '2' not in result['speed_overrides']
    with pytest.raises(HTTPException):main.link_timing(jid,2,main.TimingLink(measurement_id='saved'))


def test_manual_car_97_into_76_keeps_active_car_and_both_box_sets():
    s=state();source,target=s['tracks']
    source.update(id=97,cls='car',source='manual',keys={'1':[97,0,98,2]},observations=[])
    target.update(id=76,cls='car')
    before=copy.deepcopy(s)
    review.merge(s,97,76)
    assert target['id']==76 and target['cls']=='car'
    assert target['deleted'] is False and target['suppressed'] is False
    assert not target.get('merged_into')
    assert target['merged_member_ids']==[76,97]
    assert source['deleted'] and source['merged_into']==76
    assert s['track_merge_history'][0]['before']==before['tracks']
    assert [b[0] for b in target['boxes']]==[1,2,4]


def test_merge_manual_corrections_win_and_can_continue_without_losing_detector_boxes():
    from cyclescope.service import manual_tracker,gate_speed
    s=state();source,target=s['tracks']
    source.update(source='manual',keys={'2':[20,10,30,40],'4':[40,10,50,40]},boxes=[[2,20,10,30,40],[4,40,10,50,40]],tracking_boxes=[])
    target['boxes'].insert(0,[0,2,0,3,2])
    before=copy.deepcopy(s['tracks'])
    review.merge(s,1,2)
    assert target['source']=='merged'
    boxes={b[0]:b[1:] for b in target['boxes']}
    assert boxes[0]==before[1]['boxes'][0][1:]
    assert boxes[2]==[20,10,30,40] and boxes[3]==[30,10,40,40]
    assert 3 in target['manual_display_frames']
    assert next(r for r in gate_speed.observed(target) if r['frame']==3)['point_source']=='manual_keyframe'
    assert not any(r['frame']==4 for r in gate_speed.observed(target))
    target['keys']['6']=[60,10,70,40]
    manual_tracker.update_display(target,30)
    assert target['boxes'][0]==before[1]['boxes'][0]
    assert target['boxes'][-1]==[6,60,10,70,40]


def test_manual_correction_does_not_resume_stale_coasted_boxes_afterward():
    from cyclescope.service import manual_tracker
    t=dict(id=11,source='merged',keys={'2':[20,20,30,40]},boxes=[[1,0,0,10,10],[2,0,0,10,10],[3,0,0,10,10],[4,0,0,10,10]],
        observations=[dict(frame=2,coasted=0),dict(frame=3,coasted=1),dict(frame=4,coasted=1),dict(frame=5,coasted=0)])
    before=copy.deepcopy(t)
    manual_tracker.update_display(t,30)
    assert [b[0] for b in t['boxes']]==[1,2,4]
    assert t['superseded_prediction_frames']==[2,3]
    assert t['correction_base_boxes']==before['boxes']
    assert t['boxes'][1]==[2,20,20,30,40]
    # Real detections are retained; old predicted observations remain auditable.
    assert t['boxes'][-1]==before['boxes'][-1]
    assert next(r for r in t['observations'] if r['frame']==4)['coasted']==1
