import copy
import pytest
from cyclescope.service import gap_preview as g,review,gate_speed,pixel_interactions as p
import numpy as np


def track(tid,frames,cls='cyclist'):
    return dict(id=tid,cls=cls,source='repository',deleted=False,suppressed=False,reviewed=False,
        boxes=[[f,f,10,f+10,30] for f in frames],observations=[dict(frame=f+1,foot_x=f+5,foot_y=30,box_w=10,box_h=20,coasted=0) for f in frames])


def test_timestamp_weighted_gap_preview_preserves_observations_and_bounds():
    t=track(1,[0,3]);before=copy.deepcopy(t);times=[0,.05,.2,.3]
    result=g.estimate(t,times,2)
    assert result['estimated_frames']==2
    assert result['boxes'][0][1]==pytest.approx(.5) # not uniform-frame 1.0
    assert result['measurement_eligible'] is False and t==before
    assert not g.estimate(t,times,.1)['boxes']
    assert g.estimate(t,times,.1)['skipped_gaps'][0]['first_frame']==0
    assert all(0<b[0]<3 for b in result['boxes'])


def test_merge_selected_atomic_and_preserves_review_speed_and_decisions():
    s=dict(tracks=[track(1,[0,1]),track(2,[4,5]),track(3,[8,9])],decisions={'1-8':'confirmed'},speed_overrides={'1':{'mph':8}})
    before=copy.deepcopy(s)
    g.merge_selected(s,[3,2,1],1,[i*.1 for i in range(10)],2)
    target=s['tracks'][0]
    assert target['deleted'] is False and target['merged_member_ids']==[1,2,3]
    assert target['display_gap_proposal']['estimated_frames']==4
    assert s['decisions']==before['decisions'] and s['speed_overrides']==before['speed_overrides']
    assert len(gate_speed.observed(target))==6 # estimates are not observations
    for record in reversed(s['track_merge_history']):review.undo(s,record['id'])
    assert s['tracks']==before['tracks']


@pytest.mark.parametrize('ids,keep', [([1],1),([1,99],1),([1,2],99)])
def test_invalid_selection_never_partially_merges(ids,keep):
    s={'tracks':[track(1,[0]),track(2,[5])]};before=copy.deepcopy(s)
    with pytest.raises(ValueError):g.merge_selected(s,ids,keep)
    assert s==before


def test_conflicting_class_or_speed_is_atomic():
    s={'tracks':[track(1,[0]),track(2,[5],'car')]};before=copy.deepcopy(s)
    with pytest.raises(ValueError):g.merge_selected(s,[1,2],1)
    assert s==before
    s={'tracks':[track(1,[0]),track(2,[5])],'speed_overrides':{'2':{'mph':8}}};before=copy.deepcopy(s)
    with pytest.raises(ValueError):g.merge_selected(s,[1,2],1)
    assert s==before


def test_display_assistance_can_clear_and_does_not_change_pixel_samples_or_merge_undo():
    s={'tracks':[track(1,[0]),track(2,[5])]};before=copy.deepcopy(s)
    review.merge(s,2,1);t=s['tracks'][0];original=copy.deepcopy(t['boxes']);times=[i*.1 for i in range(6)]
    zone=np.array([[0,0],[100,0],[100,100],[0,100]],np.float32)
    samples=p.samples(t,times,zone)
    g.apply(s,1,times)
    assert t['boxes']==original and len(p.samples(t,times,zone)[0])==len(samples[0])
    g.apply(s,1,times,clear=True)
    assert 'display_gap_proposal' not in t
    review.undo(s,s['track_merge_history'][0]['id'])
    assert s['tracks']==before['tracks']


def test_bad_timestamps_do_not_mutate_or_hide_tracks():
    s={'tracks':[track(1,[0]),track(2,[3])]};before=copy.deepcopy(s)
    with pytest.raises(ValueError):g.merge_selected(s,[1,2],1,[0,0,0,0])
    assert s==before


def test_selected_merge_endpoint_saves_once_and_preserves_originals_on_failure(monkeypatch):
    from cyclescope.service import main
    s=dict(tracks=[track(1,[0]),track(2,[3])]);calls=[]
    monkeypatch.setattr(main,'load',lambda jid:s)
    monkeypatch.setattr(p,'frame_times',lambda root,state:[0,.1,.2,.3])
    monkeypatch.setattr(main,'refresh',lambda jid,state:calls.append(jid) or state)
    main.merge_selected('fixture',main.SelectedMerge(track_ids=[1,2],keep_id=1))
    assert calls==['fixture'] and s['tracks'][0]['display_gap_proposal']['estimated_frames']==2
    before=copy.deepcopy(s)
    with pytest.raises(main.HTTPException):main.merge_selected('fixture',main.SelectedMerge(track_ids=[1,2],keep_id=1))
    assert s==before and calls==['fixture']


def test_manual_plus_model_merge_keeps_only_real_keyframe_in_measurements():
    a=track(1,[0]);b=track(2,[3]);b.update(source='manual',keys={'3':[3,10,13,30]},observations=[])
    s={'tracks':[a,b]};g.merge_selected(s,[1,2],1,[0,.1,.2,.3])
    assert s['tracks'][0]['display_gap_proposal']['estimated_frames']==2
    measured=gate_speed.observed(s['tracks'][0])
    assert len(measured)==2 and measured[1]['point_source']=='manual_keyframe'


def test_display_endpoint_preserves_video_review_completion(monkeypatch):
    from cyclescope.service import main
    s={'tracks':[track(1,[0,3])],'review_completion':{'saved':'original','classes':['cyclist']}}
    monkeypatch.setattr(main,'load',lambda jid:s)
    monkeypatch.setattr(p,'frame_times',lambda root,state:[0,.1,.2,.3])
    monkeypatch.setattr(main.repository,'analyze',lambda state:{'events':[],'speeds':{}})
    monkeypatch.setattr(main,'save',lambda jid,state:None)
    monkeypatch.setattr(main.gate_speed,'config',lambda root,state:None)
    out=main.display_gaps('fixture',1,main.DisplayGaps())
    assert out['review_completion']=={'saved':'original','classes':['cyclist']}
    assert out['tracks'][0]['display_gap_proposal']['estimated_frames']==2
