import copy,json
from cyclescope.service import current_speed_comparison as current,gate_speed


def test_current_speeds_use_active_cyclists_and_saved_corrections(monkeypatch,tmp_path):
    state=dict(id='test',name='Pleasant Hill · hour',meta={},tracks=[
        dict(id=1,cls='cyclist'),dict(id=2,cls='cyclist'),dict(id=3,cls='cyclist'),
        dict(id=4,cls='cyclist',deleted=True),dict(id=5,cls='person')],speed_overrides={'2':{'mph':12}})
    before=copy.deepcopy(state)
    def apply(root,s,out):
        assert [t['id'] for t in s['tracks']]==[1,2,3]
        out['speeds']={'1':{'median_mph':8,'source':'reviewed_gate_contacts'},'2':{'median_mph':6,'source':'automatic_gate'}}
        out['speed_diagnostics']={'3':{'code':'missing_line_crossing'}}
    monkeypatch.setattr(gate_speed,'apply',apply)
    result=current.summarize(tmp_path,state)
    assert result['mean_mph']==10 and result['speed_sample']==2 and result['active_cyclist_tracks']==3
    assert result['sources']=={'reviewed_gate_contacts':1,'reviewed_override':1}
    assert result['without_speed']==1 and state==before


def test_current_comparison_cache_invalidates_when_edits_are_saved(monkeypatch,tmp_path):
    data=tmp_path/'jobs';job=data/'test';job.mkdir(parents=True)
    path=job/'state.json';state=dict(id='test',name='Pleasant Hill · hour',status='ready',tracks=[],analysis={})
    path.write_text(json.dumps(state));calls=[]
    def summarize(root,state):
        calls.append(state)
        return dict(id='test',name=state['name'],speed_sample=state.get('sample',0),sources={})
    monkeypatch.setattr(current,'summarize',summarize)
    assert current.collect(tmp_path,data,'Pleasant Hill')['jobs'][0]['speed_sample']==0
    current.collect(tmp_path,data,'Pleasant Hill');assert len(calls)==1
    state['sample']=5;path.write_text(json.dumps(state))
    assert current.collect(tmp_path,data,'Pleasant Hill')['jobs'][0]['speed_sample']==5
    assert len(calls)==2
