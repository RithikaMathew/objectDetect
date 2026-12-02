"""Bulk corrections preserve identities and reject invalid selections atomically."""
import copy
import pytest
from cyclescope.service import review


def fixture():
    return {'tracks':[{'id':i,'cls':'cyclist','orig_cls':'cyclist','source':'model',
        'boxes':[[i,1,2,3,4]],'observations':[{'frame':i,'time_s':i/30}],
        'speed_contacts':{'0_crossing':{'frame':i}},'reviewed':False} for i in (1,2,3)],
        'speed_overrides':{'1':{'mph':12}}}


def test_bulk_class_preserves_originals_and_audits_each_unique_id():
    state=fixture();before=copy.deepcopy(state)
    review.bulk_edit(state,[1,2,1],'set_class','person')
    assert [t['cls'] for t in state['tracks']]==['person','person','cyclist']
    for original,track in zip(before['tracks'][:2],state['tracks'][:2]):
        for key in ('id','orig_cls','source','boxes','observations','speed_contacts'):
            assert track[key]==original[key]
        assert track['reviewed'] and track['review_method']=='explicit_confirmation'
    assert state['speed_overrides']==before['speed_overrides']
    assert len(state['review_audit'])==2
    assert len({r['batch_id'] for r in state['review_audit']})==1
    assert state['review_audit'][0]['before']['cls']=='cyclist'


def test_bulk_delete_is_soft_and_audited():
    state=fixture();review.bulk_edit(state,[1,3],'delete')
    assert len(state['tracks'])==3
    assert [t.get('deleted',False) for t in state['tracks']]==[True,False,True]
    assert all(t['boxes'] for t in state['tracks'])
    assert len(state['review_audit'])==2


@pytest.mark.parametrize('ids,action,cls',[
    ([1,99],'delete',None),([], 'delete',None),([1],'set_class','invalid'),
    ([1],'delete','person'),([1],'merge',None)])
def test_invalid_batch_changes_nothing(ids,action,cls):
    state=fixture();before=copy.deepcopy(state)
    with pytest.raises(ValueError):review.bulk_edit(state,ids,action,cls)
    assert state==before


@pytest.mark.parametrize('flag',['deleted','suppressed','merged_into'])
def test_hidden_member_rejects_entire_batch(flag):
    state=fixture();state['tracks'][1][flag]=True;before=copy.deepcopy(state)
    with pytest.raises(ValueError):review.bulk_edit(state,[1,2],'delete')
    assert state==before


def test_endpoint_refreshes_once_and_rejects_without_refresh(monkeypatch):
    from cyclescope.service import main
    state=fixture();calls=[]
    monkeypatch.setattr(main,'load',lambda jid:state)
    monkeypatch.setattr(main,'refresh',lambda jid,s:calls.append((jid,s)) or s)
    result=main.bulk_tracks('fixture',main.BulkTracks(track_ids=[1,2],action='set_class',cls='car'))
    assert result is state and len(calls)==1
    before=copy.deepcopy(state)
    with pytest.raises(main.HTTPException) as error:
        main.bulk_tracks('fixture',main.BulkTracks(track_ids=[3,99],action='delete'))
    assert error.value.status_code==422
    assert state==before and len(calls)==1
