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
