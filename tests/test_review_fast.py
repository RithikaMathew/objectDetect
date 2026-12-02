import copy,json
from cyclescope.service import review_fast as fast,repository
from tests.test_pixel_interactions import state


def test_review_flag_never_runs_analysis_and_has_no_track_arrays(monkeypatch):
    s=state();s['id']='fixture';s['analysis']={'events':[],'counts':{'cyclist':1,'car':1}}
    before=copy.deepcopy(s['tracks']);t=s['tracks'][0];t['reviewed']=True
    monkeypatch.setattr(repository,'analyze',lambda *a,**kw:(_ for _ in ()).throw(AssertionError('No analysis for review flags')))
    patch=fast.response(s,t,{'reviewed':True})
    assert patch['compact_edit'] and patch['edit_version']==1
    assert not patch['analysis_map_patch'] and len(json.dumps(patch))<2000
    assert 'boxes' not in patch['track_patch']['changes']
    assert s['tracks'][1]==before[1]


def test_class_edit_recomputes_only_changed_track_and_marks_pairs_pending(monkeypatch):
    s=state();s['id']='fixture';s['analysis']={'events':[{'key':'1-2'}],'speeds':{'2':{'median_mph':7}}};t=s['tracks'][0];t['cls']='person'
    calls=[]
    def analyze(value,include_interactions=True):
        calls.append((value['tracks'],include_interactions))
        return dict(speeds={},computed_speeds={},speed_status={'1':'Excluded pedestrian'})
    monkeypatch.setattr(repository,'analyze',analyze)
    result=fast.response(s,t,{'cls':'person'},recompute_speed=True,interactions_changed=True)
    assert calls==[([t],False)] and s['analysis_pending_interactions'] is True
    assert s['analysis']['events']==[] and s['analysis']['counts']['person']==1
    assert result['analysis_map_patch']['speeds']=={'1':None}
    assert s['analysis']['speeds']['2']['median_mph']==7


def test_contact_update_preserves_pair_values_and_other_track_speed(monkeypatch):
    s=state();s['id']='fixture';s['analysis']={'events':[{'key':'1-2','value':.2}],'speeds':{'2':{'median_mph':7}}};events=copy.deepcopy(s['analysis']['events']);t=s['tracks'][0]
    monkeypatch.setattr(repository,'analyze',lambda state,include_interactions:dict(speeds={'1':{'median_mph':9}},computed_speeds={'1':{'median_mph':9}}))
    result=fast.response(s,t,{'speed_contacts':{}},recompute_speed=True)
    assert s['analysis']['events']==events and not s.get('analysis_pending_interactions')
    assert s['analysis']['speeds']['1']['median_mph']==9 and s['analysis']['speeds']['2']['median_mph']==7
    assert result['analysis_map_patch']['computed_speeds']['1']['median_mph']==9


def test_speed_only_analysis_never_enters_interaction_kernels(tmp_path,monkeypatch):
    from cyclescope.service import pixel_interactions,estimated_interactions
    s=state();monkeypatch.setattr(repository,'ROOT',tmp_path)
    def forbidden(*a,**k):raise AssertionError('Interaction kernel called')
    monkeypatch.setattr(pixel_interactions,'analyze',forbidden)
    monkeypatch.setattr(estimated_interactions,'attach',forbidden)
    out=repository.analyze(s,include_interactions=False)
    assert out['events']==[] and isinstance(out['computed_speeds'],dict)


def test_compact_api_class_edit_preserves_audit_and_original_arrays(monkeypatch):
    from cyclescope.service import main
    s=state();s['id']='fixture';s['analysis']={'events':[],'speeds':{}}
    original=copy.deepcopy(s['tracks'][0]['boxes']);saved=[]
    monkeypatch.setattr(main,'load',lambda jid:s)
    monkeypatch.setattr(main,'save',lambda jid,value:saved.append(copy.deepcopy(value)))
    monkeypatch.setattr(repository,'analyze',lambda *a,**kw:dict(speeds={},computed_speeds={}))
    result=main.patch_track('fixture',s['tracks'][0]['id'],main.TrackPatch(cls='person'),compact=True)
    assert result['compact_edit'] and result['track_patch']['changes']['cls']=='person'
    assert saved[-1]['tracks'][0]['boxes']==original
    assert saved[-1]['review_audit'][-1]['before']['cls']=='cyclist'
    assert saved[-1]['analysis_pending_interactions'] is True


def test_interaction_snapshot_cannot_overwrite_newer_edits(monkeypatch):
    from cyclescope.service import main
    old={'id':'fixture','review_revision':'old'};latest={'id':'fixture','review_revision':'new'};loads=iter([old,latest]);saved=[]
    monkeypatch.setattr(main,'load',lambda jid:next(loads))
    monkeypatch.setattr(main,'save',lambda *args:saved.append(args))
    monkeypatch.setattr(repository,'analyze',lambda s:{'events':[]})
    result=main.fresh_interaction_analysis('fixture')
    assert result['review_revision']=='old' and saved==[]


def test_compact_merge_and_undo_keep_all_frames_and_audit(monkeypatch):
    from cyclescope.service import main
    s=dict(id='fixture',meta={'fps':30},tracks=[
        dict(id=1,cls='cyclist',source='repository',boxes=[[0,0,0,10,20]],observations=[{'frame':1,'foot_x':5,'foot_y':20}]),
        dict(id=2,cls='cyclist',source='repository',boxes=[[3,3,0,13,20]],observations=[{'frame':4,'foot_x':8,'foot_y':20}]),
        dict(id=3,cls='car',source='repository',boxes=[[4,4,0,14,20]])],
        analysis={'events':[{'key':'old'}],'assisted_paths':{'1':{'points':['old']},'2':{'points':['old']}},'speeds':{'3':{'median_mph':7}}})
    original=copy.deepcopy(s['tracks']);calls=[]
    monkeypatch.setattr(main,'load',lambda jid:s)
    monkeypatch.setattr(main,'save',lambda *a:None)
    def analyze(value,include_interactions=True):
        assert not include_interactions;calls.append([t['id'] for t in value['tracks']]);return dict(speeds={'1':{'median_mph':9}})
    monkeypatch.setattr(repository,'analyze',analyze)
    result=main.merge_track('fixture',2,main.MergeTrack(target_id=1),compact=True)
    assert calls==[[1,2]] and len(result['track_patches'])==2
    target=next(p for p in result['track_patches'] if p['id']==1)
    source=next(p for p in result['track_patches'] if p['id']==2)
    assert [b[0] for b in target['changes']['boxes']]==[0,3] and target['replace']
    assert source['changes']['merged_into']==1 and not source['replace'] and 'boxes' not in source['changes']
    assert s['tracks'][2]==original[2] and s['analysis']['speeds']['3']['median_mph']==7
    assert s['track_merge_history'][-1]['before']==[original[1],original[0]]
    assert 'before' not in result['merge_history_patch'][-1]
    assert s['analysis']['assisted_paths']=={} and result['analysis_patch']['interactions_pending']
    undo=main.undo_merge('fixture',s['track_merge_history'][-1]['id'],compact=True)
    assert s['tracks']==original and undo['merge_history_patch'][-1]['undone']
    assert all(p['replace'] for p in undo['track_patches'])
