import json
import zipfile
import pytest
from fastapi import BackgroundTasks,HTTPException
from cyclescope.service import independent,main


def test_evidence_reimport_is_idempotent_and_conflicts_never_overwrite(tmp_path):
    archive=tmp_path/'remote-evidence.zip'
    def write(value):
        with zipfile.ZipFile(archive,'w') as z:z.writestr('inference/run/provenance.json',json.dumps(value))
    write({'pipeline':'original'})
    state={'id':'toy','meta':{},'tracks':[]}
    first=tmp_path/independent.snapshot(tmp_path,state)
    evidence=tmp_path/'research/remote_capture/inference/run/provenance.json'
    original=evidence.read_bytes();fingerprint=independent.sha(first)
    second=tmp_path/independent.snapshot(tmp_path,state)
    assert first!=second and independent.sha(first)==fingerprint
    assert evidence.read_bytes()==original
    write({'pipeline':'different'})
    with pytest.raises(ValueError,match='Conflicting original evidence'):independent.snapshot(tmp_path,state)
    assert evidence.read_bytes()==original
    assert not list(evidence.parent.glob('*.import'))


def test_result_recovery_preserves_receipt_and_analysis(monkeypatch,tmp_path):
    monkeypatch.setattr(main,'DATA',tmp_path)
    jid='1234567890';folder=tmp_path/jid;folder.mkdir()
    state={'id':jid,'status':'failed','error':'file exists','processing_target':'hipergator','tracks':[],
           'analysis':{'saved':'keep'},'remote':{'prepared':True,'job_id':'123','directory':'/remote','phase':'completed','config':{}},'decisions':{'pair':'keep'}}
    main.save(jid,state)
    monkeypatch.setattr(main.hipergator,'scheduler_state',lambda cfg,j:'COMPLETED')
    monkeypatch.setattr(main.hipergator,'settings',lambda:{})
    monkeypatch.setattr(main.hipergator,'submit',lambda *a:pytest.fail('Must never submit a GPU job'))
    bg=BackgroundTasks();result=main.resume_result_import(jid,bg)
    saved=main.load(jid)
    assert result['result_import_only']
    assert saved['remote']==state['remote'] and saved['analysis']==state['analysis'] and saved['decisions']==state['decisions']
    assert saved['status']=='queued' and len(bg.tasks)==1
    assert list(folder.glob('before_import_resume_*.json'))


def test_recovery_refuses_human_edits(monkeypatch,tmp_path):
    monkeypatch.setattr(main,'DATA',tmp_path)
    jid='1234567890';(tmp_path/jid).mkdir()
    main.save(jid,{'id':jid,'status':'failed','processing_target':'hipergator','tracks':[{'id':1,'reviewed':True}],
        'remote':{'prepared':True,'job_id':'123','directory':'/remote','phase':'completed'}})
    with pytest.raises(HTTPException) as error:main.resume_result_import(jid,BackgroundTasks())
    assert error.value.status_code==409
    assert main.load(jid)['tracks'][0]['reviewed']
