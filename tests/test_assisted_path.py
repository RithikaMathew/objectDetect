import copy
import pytest
from cyclescope.service import assisted_path as p,gate_speed

def test_timestamped_inference_and_continuation_preserve_source():
    t=dict(id=11,source='manual',keys={'0':[0,0,10,10],'2':[20,0,30,10]},boxes=[[0,0,0,10,10],[2,20,0,30,10]])
    s=dict(tracks=[t],meta=dict(width=100,height=100));before=copy.deepcopy(t);times=[0,.05,.2,.3,.8]
    p.apply(s,11,times,extrapolate_s=.2)
    result=t['assisted_path'];assert result['measurement_eligible'] is False
    assert result['points'][0]['box'][0]==5
    assert result['points'][1]['kind']=='predicted_continuation'
    assert result['points'][1]['box'][0]==pytest.approx(30)
    assert t['boxes']==before['boxes'] and gate_speed.observed(t)==gate_speed.observed(before)
    p.apply(s,11,[],clear=True);assert t==before and len(s['assisted_path_audit'])==2

def test_inference_does_not_bridge_long_gaps_or_continue_out_of_frame():
    t=dict(source='manual',keys={'0':[0,0,10,10],'2':[10,90,20,100]},boxes=[])
    r=p.infer(t,[0,1,3,3.1],100,100,max_gap_s=2)
    assert not r['points'] and r['skipped_gaps']==[[0,2]]


def test_continuation_translates_last_box_without_extrapolating_size():
    track=dict(source='manual',keys={'0':[10,10,20,20],'1':[20,20,40,50]})
    result=p.infer(track,[0,.1,.2],100,100)
    assert result['points']==[
        {'frame':2,'box':pytest.approx([35,40,55,70]),'kind':'predicted_continuation'}
    ]
