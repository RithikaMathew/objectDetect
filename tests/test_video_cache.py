import json
import time
from pathlib import Path
import pytest
from cyclescope.service import video_cache, hipergator
from cyclescope.service.independent import sha


def test_lazy_download_verified_and_pinned(tmp_path, monkeypatch):
    d=tmp_path/'1234567890';d.mkdir();source=tmp_path/'source';source.write_bytes(b'video')
    monkeypatch.setattr(hipergator,'copy',lambda cfg,src,dst,download:Path(dst).write_bytes(source.read_bytes()))
    state={'remote':{'directory':'/remote','config':{'host':'test'}},'meta':{'input_video_sha256':sha(source)}}
    assert video_cache.ensure(d,state,pinned=True).read_bytes()==b'video'
    assert video_cache.status(d)['pinned']
    video_cache.ensure(d,state,pinned=False)
    assert not video_cache.status(d)['pinned']


def test_hash_failure_does_not_install(tmp_path, monkeypatch):
    monkeypatch.setattr(hipergator,'copy',lambda cfg,src,dst,download:Path(dst).write_bytes(b'wrong'))
    with pytest.raises(RuntimeError,match='hash'):
        video_cache.ensure(tmp_path,{'remote':{'directory':'/x','config':{'host':'test'}},'meta':{'input_video_sha256':'bad'}})
    assert not (tmp_path/'video.mp4').exists()
    assert not list(tmp_path.glob('*.part'))


def test_only_old_unpinned_managed_copies_evicted(tmp_path, monkeypatch):
    monkeypatch.setenv('CYCLESCOPE_VIDEO_CACHE_GB','0')
    for name,info in [('old',{'accessed':0}),('pinned',{'accessed':0,'pinned':True}),('recent',{'accessed':time.time()}),('original',{'accessed':0,'original':True}),('legacy',None)]:
        d=tmp_path/name;d.mkdir();(d/'video.mp4').write_bytes(b'v')
        if info is not None:(d/'video-cache.json').write_text(json.dumps(info))
    video_cache.trim(tmp_path,tmp_path/'other')
    assert not (tmp_path/'old/video.mp4').exists()
    for name in ('pinned','recent','original','legacy'):assert (tmp_path/name/'video.mp4').exists()
