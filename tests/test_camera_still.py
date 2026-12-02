import base64
from types import SimpleNamespace
import cv2
import numpy as np
import pytest
from cyclescope.service import camera_still


def fixture():
    image=np.full((48,72,3),150,np.uint8)
    return cv2.imencode('.jpg',image)[1].tobytes(),dict(id='example',meta=dict(width=72,height=48),remote=dict(directory='/remote/job',config={'user':'example'}))


def test_local_single_frame_and_cache(tmp_path,monkeypatch):
    content,state=fixture();(tmp_path/'video.mp4').touch();calls=[]
    def run(args,**kwargs):calls.append(args);return SimpleNamespace(returncode=0,stdout=content)
    monkeypatch.setattr(camera_still.subprocess,'run',run)
    path=camera_still.ensure(tmp_path,state)
    assert path.read_bytes()==content and '-ss' in calls[0] and calls[0][calls[0].index('-frames:v')+1]=='1'
    assert camera_still.ensure(tmp_path,state)==path and len(calls)==1


def test_remote_fetches_only_one_jpeg_never_copies_video(tmp_path,monkeypatch):
    content,state=fixture();calls=[]
    monkeypatch.setattr(camera_still.hipergator,'ssh',lambda cfg,command,timeout:(calls.append(command) or base64.b64encode(content).decode()))
    monkeypatch.setattr(camera_still.hipergator,'copy',lambda *a,**k:pytest.fail('Full video copy forbidden'))
    assert camera_still.ensure(tmp_path,state).read_bytes()==content
    assert len(calls)==1 and '-frames:v 1' in calls[0] and not (tmp_path/'video.mp4').exists()


def test_wrong_dimensions_never_cached(tmp_path,monkeypatch):
    content,state=fixture();state['meta']['width']=100
    monkeypatch.setattr(camera_still.hipergator,'ssh',lambda *a,**k:base64.b64encode(content).decode())
    with pytest.raises(RuntimeError,match='dimensions'):camera_still.ensure(tmp_path,state)
    assert not (tmp_path/'camera-still-v1.jpg').exists()


def test_light_setup_save_defers_analysis_and_preserves_corrections(tmp_path,monkeypatch):
    import copy
    from cyclescope.service import main
    state=dict(id='example',name='Camera',meta=dict(width=72,height=48,fps=30),regions=[],tracks=[{'id':11,'keys':{'1':[0,0,2,2]}}],speed_overrides={'11':{'mph':10}},review_audit=[{'action':'manual'}],review_completion={'classes':['cyclist','person']})
    stored=[]
    monkeypatch.setattr(main,'load',lambda jid:copy.deepcopy(state))
    monkeypatch.setattr(main,'save',lambda jid,s:stored.append(copy.deepcopy(s)))
    monkeypatch.setattr(main.repository,'ROOT',tmp_path)
    monkeypatch.setattr(main.repository,'analyze',lambda *a,**k:pytest.fail('Drawing setup must not run full analysis'))
    def timing_save(root,s,body):s['timing_gate']=dict(id='test',image_size=[72,48],lines=body.lines,distance_feet=25)
    monkeypatch.setattr(main.timing_setup,'save',timing_save)
    out=main.save_timing_setup('example',main.TimingSetup(lines=[[[1,1],[1,30]],[[40,1],[40,30]]],distance_feet=25),setup_only=True)
    assert 'tracks' not in out and 'analysis' not in out
    assert stored[0]['tracks']==state['tracks'] and stored[0]['speed_overrides']==state['speed_overrides'] and stored[0]['review_audit']==state['review_audit']
    assert stored[0]['analysis_pending_interactions'] is True
