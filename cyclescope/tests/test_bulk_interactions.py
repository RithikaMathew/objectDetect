import copy
import pytest
from cyclescope.service import review


def fixture():
    return {'decisions':{'1-2':'confirmed'},'tracks':[{'id':1,'cls':'person'}],
        'interaction_settings':{'pair_types':['person_vehicle']},
        'analysis':{'events':[{'key':k,'status':'confirmed' if k=='1-2' else 'auto','frame':10,'time_s':.3,'metrics':{'ttc':{'value_s':2}}} for k in ('1-2','1-3','4-5')]}}


def test_audited_batch_preserves_metrics_tracks_and_unselected_decisions():
    state=fixture();before=copy.deepcopy(state)
    review.bulk_decide_events(state,['1-2','1-3','1-2'],'rejected',state['analysis']['events'])
    assert state['decisions']=={'1-2':'rejected','1-3':'rejected'}
    assert [e['status'] for e in state['analysis']['events']]==['rejected','rejected','auto']
    assert state['tracks']==before['tracks']
    assert [e['metrics'] for e in state['analysis']['events']]==[e['metrics'] for e in before['analysis']['events']]
    audit=state['interaction_decision_audit'];assert len(audit)==2
    assert len({r['batch_id'] for r in audit})==1
    assert audit[0]['before']=='confirmed' and audit[0]['meaning']=='dismiss_unrelated'
    assert audit[0]['interaction_settings']==state['interaction_settings']
    state['interaction_settings']['pair_types'].append('cyclist_vehicle')
    assert audit[0]['interaction_settings']['pair_types']==['person_vehicle']


@pytest.mark.parametrize('status',['confirmed','auto'])
def test_can_keep_or_reopen_dismissed_interactions(status):
    state=fixture();review.bulk_decide_events(state,['1-2','1-3'],'rejected',state['analysis']['events'])
    review.bulk_decide_events(state,['1-2','1-3'],status,state['analysis']['events'])
    assert all(state['decisions'][k]==status for k in ('1-2','1-3'))


@pytest.mark.parametrize('keys,status',[(['1-2','missing'],'rejected'),([], 'confirmed'),(['1-2'],'invalid')])
def test_reject_entire_invalid_batch_without_partial_edits(keys,status):
    state=fixture();before=copy.deepcopy(state)
    with pytest.raises(ValueError):review.bulk_decide_events(state,keys,status,state['analysis']['events'])
    assert state==before


def test_identical_decision_does_not_duplicate_audit():
    state=fixture();review.bulk_decide_events(state,['1-2'],'confirmed',state['analysis']['events'])
    assert not state.get('interaction_decision_audit')


def test_endpoint_calculates_once_saves_once_and_invalidates_completion(monkeypatch):
    from cyclescope.service import main
    state=fixture();state['review_completion']={'saved':'old'};calls=[]
    monkeypatch.setattr(main,'load',lambda jid:state)
    monkeypatch.setattr(main.repository,'analyze',lambda s:calls.append('analyze') or copy.deepcopy(s['analysis']))
    monkeypatch.setattr(main,'save',lambda jid,s:calls.append('save'))
    monkeypatch.setattr(main.gate_speed,'config',lambda *args:None)
    out=main.bulk_event_decision('fixture',main.BulkEventDecision(event_keys=['1-2','1-3'],status='rejected'))
    assert calls==['analyze','save']
    assert 'review_completion' not in out
    assert [e['status'] for e in out['analysis']['events']]==['rejected','rejected','auto']
    before=copy.deepcopy(state);calls.clear()
    with pytest.raises(main.HTTPException) as error:
        main.bulk_event_decision('fixture',main.BulkEventDecision(event_keys=['1-2','missing'],status='confirmed'))
    assert error.value.status_code==422 and state==before and calls==['analyze']
