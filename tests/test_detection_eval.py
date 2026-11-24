import copy
import tempfile
from pathlib import Path
import unittest
from cyclescope.service import independent
from tools.detection_eval import evaluate,metrics,validate

class IndependentTests(unittest.TestCase):
 def fixture(self):
  return [dict(clip_id='toy',raw=True,prediction_provenance={'model_sha':'fixture'},used_for_training='no',frames=[dict(frame=0,complete=True,prior_exposure='no',objects=[dict(cls='cyclist',box=[0,0,10,10]),dict(cls='person',box=[20,0,30,10])],predictions=[dict(cls='cyclist',box=[0,0,10,10],score=.9),dict(cls='cyclist',box=[0,0,10,10],score=.8),dict(cls='car',box=[20,0,30,10],score=.7)])])]
 def test_duplicate_and_class_substitution(self):
  r=metrics(self.fixture());self.assertEqual(r['micro']['tp'],1);self.assertEqual(r['micro']['fp'],2);self.assertEqual(r['micro']['fn'],1)
  self.assertEqual(r['confusion']['person']['car'],1)
  self.assertEqual(next(x for x in r['per_class'] if x['cls']=='cyclist')['ap_all_points'],1)
  self.assertEqual(next(x for x in r['per_class'] if x['cls']=='person')['ap_all_points'],0)
 def test_iou_thresholds_and_absent_truth(self):
  c=self.fixture();c[0]['frames'][0]['objects']=[dict(cls='cyclist',box=[0,0,10,10])];c[0]['frames'][0]['predictions']=[dict(cls='cyclist',box=[4,0,14,10],score=.9)]
  self.assertEqual(metrics(c,.3)['micro']['tp'],1);self.assertEqual(metrics(c,.5)['micro']['tp'],0)
  self.assertIsNone(next(x for x in metrics(c)['per_class'] if x['cls']=='bus')['ap_all_points'])
 def test_leakage_and_raw_gate(self):
  c=self.fixture();c[0]['used_for_training']='unknown';self.assertEqual(evaluate(c,10)['status'],'unavailable')
  c[0]['raw']=False
  with self.assertRaises(ValueError):validate(c)
  c=self.fixture();del c[0]['frames'][0]['predictions']
  with self.assertRaises(ValueError):validate(c)
 def test_bootstrap_reproducible_and_single_clip_has_no_ci(self):
  c=self.fixture();r=evaluate(c,10);self.assertIsNone(r['headline'][0]['clip_bootstrap_intervals']['f1'])
  d=copy.deepcopy(c[0]);d['clip_id']='second';c.append(d)
  self.assertEqual(evaluate(c,10),evaluate(c,10))
 def test_sampling_and_labels_are_independent_append_only(self):
  with tempfile.TemporaryDirectory() as temp:
   meta=dict(frames=300,width=100,height=100,fps=30)
   a=independent.plan(temp,meta,'first',42);b=independent.plan(temp,meta,'second',42)
   self.assertEqual(a['frames'],b['frames']);self.assertEqual(len(a['frames']),6)
   frame=a['frames'][0]['frame'];obj=[dict(cls='cyclist',box=[1,2,10,20])]
   independent.label(temp,a,frame,obj,True,'','no');independent.label(temp,a,frame,[],True,'','no')
   self.assertEqual(len(list((Path(temp)/'research/independent'/a['id']/'labels').glob('*.json'))),2)
   self.assertEqual(independent.read_session(temp,a['id'])['labels'][str(frame)]['objects'],[])
   self.assertEqual(independent.read_session(temp,b['id'])['labels'],{})
   with self.assertRaises(ValueError):independent.label(temp,a,frame,[dict(cls='car',box=[0,0,110,2])],True,'','no')
 def test_snapshot_original_survives_edits(self):
  with tempfile.TemporaryDirectory() as temp:
   state=dict(id='toy',meta={},tracks=[dict(cls='cyclist')]);path=Path(temp)/independent.snapshot(temp,state);original=path.read_bytes();state['tracks'][0]['cls']='car'
   self.assertEqual(path.read_bytes(),original)
if __name__=='__main__':unittest.main()

class GeometryAndAgreementTests(unittest.TestCase):
 def test_geometry_gate_and_synthetic_distance(self):
  from tools.geometry_check import check
  import numpy as np
  self.assertEqual(check({},np.eye(3))['status'],'unavailable')
  e=dict(exact_camera_pin='synthetic fixture',segment_matches_2019=True,same_visible_endpoints=True,same_rider_plane=True,perspective_mapping_trusted=True,independent_measurement=True,source='synthetic measured length',plane='synthetic',image_points=[[0,0],[10,0]],length_m=5,length_uncertainty_m=.1,endpoint_uncertainty_note='synthetic')
  r=check(e,np.eye(3));self.assertEqual(r['ratio_learned_to_measured'],2);self.assertTrue(r['disagreement_flag']);self.assertIsNone(r['ratio_uncertainty'])
 def test_annotator_substitution_and_unmatched_boxes(self):
  from tools.annotator_agreement import compare
  design=dict(annotator='a',frames=[dict(frame=0,stratum=0)])
  a=dict(design=design,labels={'0':dict(complete=True,objects=[dict(cls='cyclist',box=[0,0,10,10])])})
  b=copy.deepcopy(a);b['design']['annotator']='b';b['labels']['0']['objects'][0]['cls']='person';b['labels']['0']['objects'].append(dict(cls='car',box=[30,0,40,10]))
  r=compare(a,b);self.assertEqual(r['matched_class_agreement'],0);self.assertEqual(r['unmatched_b'],1);self.assertEqual(r['mean_matched_iou'],1)
 def test_sensitivity_is_hypothetical_and_does_not_mutate(self):
  from tools.scale_sensitivity import scenarios
  rows=[dict(estimator='legacy_replay_exploratory_transfer',speed_mph=10,clip_key='toy',site='toy',encounter_id='toy')];original=copy.deepcopy(rows);r=scenarios(rows)
  self.assertEqual([x['scenario_mph'] for x in r],[5,7.5,10,12.5,15]);self.assertEqual(rows,original);self.assertTrue(all(not x['usable_as_calibration'] for x in r))
 def test_raw_capture_export_checks_hashes(self):
  from tools.export_independent import export
  import json
  with tempfile.TemporaryDirectory() as temp:
   folder=Path(temp);(folder/'inference/test').mkdir(parents=True)
   raw=folder/'inference/test/raw_detections.jsonl';raw.write_text('')
   meta=dict(frames=90,width=100,height=100,fps=30);design=independent.plan(folder,meta,'test',42,1,'no');frame=design['frames'][0]['frame']
   raw.write_text(json.dumps(dict(frame=frame,detections=[]))+'\n');state=dict(id='test',meta=meta,tracks=[])
   state['raw_snapshot']=independent.snapshot(folder,state);(folder/'state.json').write_text(json.dumps(state));independent.label(folder,design,frame,[],True,'','no')
   self.assertEqual(export(folder,design['id'])['frames'][0]['predictions'],[])
   raw.chmod(0o644);raw.write_text('corrupted')
   with self.assertRaises(ValueError):export(folder,design['id'])
