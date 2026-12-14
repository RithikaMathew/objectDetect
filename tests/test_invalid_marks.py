from fastapi import HTTPException
import pytest

from cyclescope.service import gate_speed, invalid_marks, library, main


def test_removed_mark_stays_filtered_after_explicit_resolution(monkeypatch, tmp_path):
    jid = '0123456789'
    mark = {'frame': 100, 'point': [0, 4]}
    track = {'id': 1, 'cls': 'cyclist', 'speed_contacts': {'0_crossing':mark}}
    entry = {'id':'invalid-1', 'video_id':jid, 'track_id':1, 'slot':'0_crossing', **mark,
             'status':'unresolved'}
    monkeypatch.setattr(invalid_marks, 'entries_by_video', lambda: {jid:[entry]})
    monkeypatch.setattr(main, 'DATA', tmp_path)
    (tmp_path/jid).mkdir()
    state = {'id':jid, 'status':'ready', 'tracks':[track], 'meta':{},
             'review_completion':{'saved':'old'}}
    main.save(jid,state)

    assert not library.summary(state)['review_complete']
    assert invalid_marks.contacts(jid,track) == {}
    assert invalid_marks.contacts(jid,{**track,'speed_contacts':{'0_crossing':{'frame':100,'point':[1,4]}}})
    gate = {'lines': [[[0,0],[0,20]], [[50,0],[50,20]]], 'distance_feet':25}
    monkeypatch.setattr(gate_speed, 'config', lambda *a: gate)
    with pytest.raises(HTTPException) as exc:
        main.complete_review(jid,main.VideoReview(complete=True))
    assert exc.value.status_code == 409
    main.complete_review(jid,main.VideoReview(complete=True,resolve_invalid_marks=True))
    saved = main.load(jid)
    assert saved['tracks'][0]['speed_contacts']['0_crossing'] == mark
    assert invalid_marks.contacts(jid,saved['tracks'][0]) == {}
    assert library.summary(saved)['review_complete']

    pair = {'0_crossing': {'frame':101,'point':[0,4]}, '1_crossing': {'frame':110,'point':[50,4]}}
    assert invalid_marks.has_valid_replacement({**saved,'tracks':[{**track,'speed_contacts':pair}]},1,gate)
    pair['1_crossing']['point']=[0,6]
    assert not invalid_marks.has_valid_replacement({**saved,'tracks':[{**track,'speed_contacts':pair}]},1,gate)
