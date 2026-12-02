import copy
from cyclescope.service import main


def test_completion_changes_marker_only_and_returns_small_patch(tmp_path,monkeypatch):
    monkeypatch.setattr(main,'DATA',tmp_path)
    monkeypatch.setattr(main.repository,'analyze',lambda *a,**k:(_ for _ in ()).throw(AssertionError('Completion must not recalculate metrics')))
    jid='fixture123';(tmp_path/jid).mkdir()
    original=dict(id=jid,status='ready',name='Test',tracks=[dict(id=11,cls='cyclist',keys={'1':[1,2,3,4]})],analysis={'events':[{'ttc':.5}]},speed_overrides={'11':{'mph':10}},decisions={'11:14':'confirmed'},review_audit=[{'saved':'original'}])
    main.save(jid,copy.deepcopy(original))
    result=main.complete_review(jid,main.VideoReview(complete=True),compact=True)
    assert result['compact_edit'] and result['review_completion'] and 'tracks' not in result and 'analysis' not in result
    current=main.load(jid)
    for key,value in original.items():assert current[key]==value
    reopened=main.complete_review(jid,main.VideoReview(complete=False),compact=True)
    assert reopened['review_completion'] is None and reopened['edit_version']>result['edit_version']
