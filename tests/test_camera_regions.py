import copy
from cyclescope.service import camera_regions


def state(id='one',source='/archive/camera/session/video.mp4',width=720):
    return dict(id=id,meta=dict(width=width,height=480),remote_source=dict(path=source),regions=[dict(name='original',points=[[0,0],[10,0],[0,10]])],review_completion={'classes':['cyclist']})


def test_shared_camera_regions_keep_originals_and_revisions(tmp_path):
    s=state();before=copy.deepcopy(s)
    regions=[dict(name='Sidewalk',color='red',points=[[1,1],[20,1],[20,20],[1,20]])]
    first=camera_regions.store(tmp_path,s,regions)
    assert camera_regions.apply(tmp_path,state('two',source='/archive/camera/session/other.mp4'))['regions']==regions
    assert s==before
    camera_regions.store(tmp_path,s,[])
    assert camera_regions.apply(tmp_path,s)['regions']==[]
    assert first['id'] in camera_regions.path(tmp_path).read_text()
    assert camera_regions.apply(tmp_path,s)['review_completion']==s['review_completion']


def test_never_share_different_camera_or_dimensions(tmp_path):
    s=state();camera_regions.store(tmp_path,s,[])
    assert camera_regions.current(tmp_path,state(source='/archive/different/video.mp4')) is None
    assert camera_regions.current(tmp_path,state(width=1280)) is None


def test_local_uploads_require_explicit_per_video_setup(tmp_path):
    camera_regions.store(tmp_path,state(source=''),[])
    assert camera_regions.current(tmp_path,state('two',source='')) is None


def test_api_saves_only_registry_and_rejects_outside_points(tmp_path,monkeypatch):
    import pytest
    from fastapi import HTTPException
    from cyclescope.service import main
    s=state();before=copy.deepcopy(s)
    monkeypatch.setattr(main,'load',lambda jid:s)
    monkeypatch.setattr(main.repository,'ROOT',tmp_path)
    response=main.set_camera_regions('one',main.Regions(regions=[dict(name='Path',points=[[1,1],[100,1],[100,100]],color='green')]))
    assert response['regions'][0]['name']=='Path' and s==before
    with pytest.raises(HTTPException) as exc:
        main.set_camera_regions('one',main.Regions(regions=[dict(name='Outside',points=[[1,1],[900,1],[100,100]])]))
    assert exc.value.status_code==422


def test_named_folder_shares_across_recording_dates_but_not_other_views(tmp_path):
    a=state(source='/archive/MioVision Video/Rinehart Path/session_2019-10-02/video.mp4')
    b=state('two',source='/archive/MioVision Video/Rinehart Path/session_2019-10-03/video.mp4')
    regions=[dict(name='Path',color='#123456',points=[[1,1],[20,1],[20,20]])]
    camera_regions.store(tmp_path,a,regions)
    assert camera_regions.apply(tmp_path,b)['regions']==regions
    other=state('three',source='/archive/MioVision Video/Pleasant Hill Path/session/video.mp4')
    assert camera_regions.current(tmp_path,other) is None
    b['meta']['width']=1280
    assert camera_regions.current(tmp_path,b) is None


def test_legacy_session_profile_still_loads(tmp_path):
    import json
    a=state(source='/archive/MioVision Video/Rinehart Path/session/video.mp4')
    p=camera_regions.path(tmp_path);p.parent.mkdir(parents=True)
    p.write_text(json.dumps([dict(id='legacy',camera=camera_regions.legacy_identity(a),regions=[])]))
    assert camera_regions.current(tmp_path,a)['id']=='legacy'
