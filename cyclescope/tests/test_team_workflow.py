"""Separate app processes and profiles sharing a temporary library, without network access."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
CLIENT = """
import json,sys
from fastapi.testclient import TestClient
from cyclescope.service.main import app
with TestClient(app) as client:
    for line in sys.stdin:
        method, url, headers, body=json.loads(line)
        response=client.request(method,url,headers=headers,json=body)
        print(json.dumps([response.status_code, {k:v for k,v in response.headers.items() if k.startswith('x-cyclescope')},response.json()]),flush=True)
"""


def test_shared_team(tmp_path):
    folder = tmp_path/'jobs'/'a123456789'
    folder.mkdir(parents=True)
    marker = tmp_path/'READY'
    marker.write_text('cyclescope-orange-v1')
    shutil.copytree(ROOT/'cyclescope/config',tmp_path/'config')
    (folder/'state.json').write_text(json.dumps(dict(id=folder.name,status='ready',
        name='sample.mp4',tracks=[],analysis={},meta=dict(width=640,height=480,frames=300,fps=30))))
    url = '/api/jobs/'+folder.name
    processes = []

    def start(name):
        profile = tmp_path/(name+'.json')
        profile.write_text(json.dumps(dict(user=name)))
        env = dict(os.environ,CYCLESCOPE_ORANGE=str(tmp_path),CYCLESCOPE_HPG_CONFIG=str(profile))
        p = subprocess.Popen([sys.executable,'-c',CLIENT],env=env,cwd=ROOT,text=True,
                             stdin=subprocess.PIPE,stdout=subprocess.PIPE)
        processes.append(p)

        def call(method='GET',path='/camera-setup',headers=None,data=None,status=200):
            p.stdin.write(json.dumps([method,url+path,headers or {},data])+'\n')
            p.stdin.flush()
            code,h,body=json.loads(p.stdout.readline())
            assert code==status,(code,body)
            return h,body
        return call
    try:
        a,b=start('alice'),start('bob')
        ha,_=a()
        hb,_=b()
        region={'regions':[{'name':'Road','points':[[1,1],[10,1],[10,10]]}]}
        a('PUT','/camera-regions',ha,region)
        b('PUT','/camera-regions',hb,{'regions':[]},409)
        hb,read=b()
        assert read['regions']==region['regions']
        a('PUT','/review-completion',ha,{'complete':True})
        b('PUT','/review-completion',hb,{'complete':False},409)
        draft='/homography-draft?key=road'
        a('PUT',draft,{},dict(draft={'width':6},revision=0))
        processes[0].stdin.close()
        assert processes[0].wait(timeout=20)==0
        assert b('GET',draft)[1]['draft']['width']==6
        b('PUT',draft,{},dict(draft={},revision=0),409)
        assert json.loads((folder/'state.json').read_text())['review_completion']
        b('POST','/resume-result-import',{},None)
        marker.rename(tmp_path/'offline')
        b(status=503)
        (tmp_path/'offline').rename(marker)
        assert b()[1]['regions']==region['regions']
    finally:
        for p in processes:
            if not p.stdin.closed:p.stdin.close()
            p.wait(timeout=20)


def test_gpu_receipt_and_video_identity(tmp_path,monkeypatch):
    from cyclescope.service import hipergator as h
    import pytest
    import hashlib
    video=tmp_path/'video.mp4'
    video.write_bytes(b'input')
    cfg=h.settings()
    meta=dict(device='cuda',slurm_job_id='123',input_video_sha256=hashlib.sha256(b'input').hexdigest())
    state={'remote':dict(config=cfg,directory=cfg['remote_root']+'/example',prepared=True,job_id='123')}
    monkeypatch.setenv('CYCLESCOPE_ORANGE',str(tmp_path))
    monkeypatch.setattr(h,'scheduler_state',lambda *a:'COMPLETED')
    monkeypatch.setattr(h,'submit',lambda *a:pytest.fail('Existing receipt must not resubmit'))
    def download(cfg,src,dest,download):
        assert download
        Path(dest).write_text(json.dumps(dict(meta=meta,tracks=[dict(id=1)])))
    monkeypatch.setattr(h,'copy',download)
    assert h.run(str(video),None,state,lambda:None)[1]==[dict(id=1)]
    meta['slurm_job_id']='999'
    with pytest.raises(RuntimeError,match='receipt mismatch'):
        h.run(str(video),None,state,lambda:None)
    meta['slurm_job_id']='123'
    video.write_bytes(b'other input')
    with pytest.raises(RuntimeError,match='identity mismatch'):
        h.run(str(video),None,state,lambda:None)


def test_upload_with_simulated_cluster(tmp_path):
    """Exercise the upload, persistence and result import without logging into UF."""
    (tmp_path/'jobs').mkdir()
    (tmp_path/'READY').write_text('cyclescope-orange-v1')
    (tmp_path/'team-list').mkdir()
    (tmp_path/'team-list/seed.json').write_text('{}')
    shutil.copytree(ROOT/'cyclescope/config',tmp_path/'config')
    profile=tmp_path/'profile.json'
    profile.write_text(json.dumps(dict(user='alice',remote_root='/blue/xiangyan/alice/cyclescope_jobs')))
    env=dict(os.environ,CYCLESCOPE_ORANGE=str(tmp_path),CYCLESCOPE_HPG_CONFIG=str(profile))
    subprocess.run([sys.executable,'-c',"""
import hashlib,json,shutil,zipfile
from pathlib import Path
from fastapi.testclient import TestClient
from cyclescope.service import main as m,hipergator as h
m.media.probe=lambda path:dict(width=640,height=480,duration_s=10)
m.media.extract=lambda src,out,*args:shutil.copyfile(src,out)
m.repository.analyze=lambda *args,**kwargs:{}
h.check=lambda *args:{'connected':True}
h.ssh=lambda *args:''
h.bundle=lambda path:None
h.submit=lambda cfg,path:'812'
h.scheduler_state=lambda cfg,job:'COMPLETED'
def transfer(cfg,src,dst,download=False):
    assert cfg['user']=='alice'
    if not download:return
    if src.endswith('.zip'):
        with zipfile.ZipFile(dst,'w') as z:z.writestr('run/provenance.json','{}')
    else:
        meta=dict(width=640,height=480,frames=300,fps=30,device='cuda',slurm_job_id='812',input_video_sha256=hashlib.sha256(b'clip').hexdigest())
        Path(dst).write_text(json.dumps(dict(meta=meta,tracks=[])))
h.copy=transfer
m.enqueue=lambda jid:m.process(jid)
with TestClient(m.app) as c:
    r=c.post('/api/jobs',files={'file':('a.mp4',b'clip')},data={'processing_target':'hipergator'})
    assert r.status_code==200,r.text
    jid=r.json()['id']
    state=m.load(jid)
    assert state['status']=='ready',state.get('error')
    assert state['submitted_by']=='alice'
    assert state['remote']['job_id']=='812'
    assert c.get('/api/jobs').json()[0]['status']=='ready'
    assert (m.DATA/jid/state['raw_snapshot']).is_file()
"""],cwd=ROOT,env=env,check=True)


def test_indexed_results_respect_shared_edits(tmp_path,monkeypatch):
    from cyclescope.service import location_results as results
    from hashlib import sha256
    root=tmp_path/'orange'
    monkeypatch.setenv('CYCLESCOPE_ORANGE',str(root))
    index=root/'team-list'
    index.mkdir(parents=True)
    jid='a123456789'
    rows={key:dict(id=key,location=location,modified_at=1)
          for key,location in [(jid,'Baxter'),('b123456789','Other')]}
    (index/'seed.json').write_text(json.dumps(rows))
    path=root/'jobs'/jid/'state.json'
    path.parent.mkdir(parents=True)
    local=tmp_path/'cyclescope/data/jobs'/jid/'state.json'
    local.parent.mkdir(parents=True)
    local.write_text('{"version":1}')
    manifest={jid:{'state.json':sha256(local.read_bytes()).hexdigest()}}
    assert results._selection(tmp_path,root/'jobs','Baxter')==[(jid,rows[jid])]
    assert results._review_state(tmp_path,path,manifest)['version']==1
    path.write_text('{"version":2}')
    (index/(jid+'.pending')).touch()
    assert results._review_state(tmp_path,path,manifest)['version']==2
    (index/(jid+'.pending')).unlink()
    (index/(jid+'.json')).write_text(json.dumps(rows[jid]))
    assert results._review_state(tmp_path,path,manifest)['version']==2
