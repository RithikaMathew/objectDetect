import copy
import json
import pytest
from cyclescope.service import quality,independent


def t(i,c,**extra):return dict(id=i,cls=c,source='repository',deleted=False,suppressed=False,**extra)


def test_assisted_identity_scores_handle_deletions_classes_merges_and_missing_objects():
 original=[t(1,'cyclist'),t(2,'cyclist'),t(3,'person'),t(4,'car'),t(5,'person')]
 current=[t(1,'cyclist',merged_member_ids=[1,2]),{**t(2,'cyclist'),'deleted':True,'merged_into':1},
          {**t(3,'cyclist'),'orig_cls':'person'},t(4,'person'),{**t(5,'person'),'deleted':True},
          {**t(6,'cyclist'),'source':'manual'}]
 before=copy.deepcopy((original,current));r=quality.compare(original,current)
 assert r['per_class']['cyclist']['tp']==1 and r['per_class']['cyclist']['fp']==1 and r['per_class']['cyclist']['fn']==2
 assert r['per_class']['person']['tp']==0 and r['per_class']['person']['fp']==2 and r['per_class']['person']['fn']==1
 assert (original,current)==before


def test_scorecard_needs_explicit_two_class_completion_and_immutable_baseline(tmp_path):
 state=dict(id='fixture123',name='test',status='ready',meta={},tracks=[t(1,'cyclist')])
 state['raw_snapshot']=independent.snapshot(tmp_path,state)
 state['tracks'].append({**t(2,'person'),'source':'manual'})
 r=quality.scorecard(tmp_path,state);assert r['review_scores'] is None
 state['review_completion']={'saved':'now'}
 assert quality.scorecard(tmp_path,state)['review_scores'] is None
 state['review_completion']['classes']=['cyclist','person']
 r=quality.scorecard(tmp_path,state);assert r['review_scores']['per_class']['person']['fn']==1
 assert r['counts']['person']['manually_added_active']==1
 path=tmp_path/state['raw_snapshot'];path.chmod(0o644);path.write_text('{}')
 assert quality.scorecard(tmp_path,state)['baseline_status']=='unavailable'


def test_overlapping_original_identity_is_rejected():
 with pytest.raises(ValueError):quality.compare([t(1,'cyclist')],[t(1,'cyclist'),t(2,'cyclist',merged_member_ids=[1,2])])


def test_focus_evaluation_does_not_count_unlabeled_vehicle_classes():
 from tools.detection_eval import evaluate
 clip=dict(clip_id='test',raw=True,prediction_provenance={'sha':'fixture'},evaluation_classes=['cyclist','person'],used_for_training='no',
  frames=[dict(frame=0,complete=True,prior_exposure='no',objects=[{'cls':'person','box':[0,0,10,10]}],
   predictions=[{'cls':'person','box':[0,0,10,10],'score':.9},{'cls':'car','box':[20,0,30,10],'score':.9}])])
 r=evaluate([clip],iterations=1,classes=quality.FOCUS)['headline'][1]
 assert len(r['per_class'])==2 and r['micro']['tp']==1 and r['micro']['fp']==0
 with pytest.raises(ValueError):evaluate([clip],iterations=1)


def test_new_independent_plan_can_freeze_two_class_scope(tmp_path):
 d=independent.plan(tmp_path,dict(frames=90,width=100,height=100,fps=30),'test',classes=quality.FOCUS)
 assert list(d['classes'])==['cyclist','person']
 with pytest.raises(ValueError):independent.label(tmp_path,d,d['frames'][0]['frame'],[{'cls':'car','box':[0,0,5,5]}],True,'','no')


def test_class_correction_audit_and_completed_review_scope(tmp_path,monkeypatch):
 from cyclescope.service import main
 monkeypatch.setattr(main,'DATA',tmp_path);monkeypatch.setattr(main.repository,'analyze',lambda s:{})
 monkeypatch.setattr(main.gate_speed,'config',lambda *a:None)
 jid='fixture123';(tmp_path/jid).mkdir();main.save(jid,dict(id=jid,status='ready',tracks=[t(1,'person')]))
 main.patch_track(jid,1,main.TrackPatch(cls='cyclist'))
 s=main.load(jid);assert s['review_audit'][0]['before']['cls']=='person' and s['review_audit'][0]['after']['cls']=='cyclist'
 main.complete_review(jid,main.VideoReview(complete=True));assert main.load(jid)['review_completion']['classes']==['cyclist','person']


def test_aggregate_pools_counts_only_with_matching_model_settings_and_finished_scope(tmp_path):
 for number,(weights,complete,deleted) in enumerate([('same',True,False),('same',True,True),('other',True,False),('same',False,False)]):
  folder=tmp_path/f'job{number}';(folder/'inference/run').mkdir(parents=True)
  provenance=dict(weights_sha256=weights,pipeline_sha256='pipeline',arguments=['python','script','--video',f'video{number}.mp4','--sahi'])
  (folder/'inference/run/provenance.json').write_text(json.dumps(provenance))
  state=dict(id=f'job{number}',status='ready',name='test',meta={},tracks=[t(1,'cyclist')])
  state['raw_snapshot']=independent.snapshot(folder,state)
  state['tracks'][0]['deleted']=deleted
  if complete:state['review_completion']={'saved':'now','classes':['cyclist','person']}
  (folder/'state.json').write_text(json.dumps(state))
 report=quality.aggregate(tmp_path)
 assert len(report['groups'])==2 and len(report['excluded'])==1
 group=next(g for g in report['groups'].values()if g['model_profile']['weights_sha256']=='same')
 assert group['combined']['tp']==1 and group['combined']['fp']==1 and group['combined']['fn']==0
 assert group['combined']['f1']==pytest.approx(2/3)
