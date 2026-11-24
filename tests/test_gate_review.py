import copy
import json
from pathlib import Path
import tempfile
import unittest
from cyclescope.service import gates

class GateReviewTests(unittest.TestCase):
 def row(self):return dict(encounters=[dict(encounter_id='one',status='candidate',entry_frames=[1,2],exit_frames=[5,6])],pts_s=[0,.1,.21,.3,.4,.53,.61,.7],width=100,height=100,video_sha256='fixture',clip_id='fixture',gates=[[[10,0],[10,90]],[[90,0],[90,90]]])
 def value(self):return dict(encounter_id='one',reviewer='fixture',status='candidate',entry_frames=[1,2],exit_frames=[5,6],entry_gate='left',gates=self.row()['gates'],confirmed=False,reason='fixture')
 def test_actual_pts_and_bracket_arithmetic(self):
  r=gates.elapsed(self.row(),[1,2],[5,6]);self.assertAlmostEqual(r['elapsed_bounds_s'][0],.32);self.assertAlmostEqual(r['elapsed_bounds_s'][1],.51)
  self.assertIsNone(r['speed_mph']);self.assertFalse(r['distance_confirmed'])
 def test_invalid_overlap_and_frames(self):
  for entry,exit in [([1,5],[5,6]),([2,1],[5,6]),([-1,1],[5,6]),([1,2],[5,99]),([1.1,2],[5,6])]:
   with self.assertRaises(ValueError):gates.elapsed(self.row(),entry,exit)
 def test_confirmation_and_distance_remain_separate(self):
  v=self.value();v.update(status='reviewed',confirmed=False)
  with self.assertRaises(ValueError):gates.validate(self.row(),v)
  v.update(confirmed=True,distance_confirmed=True,speed_mph=100)
  r=gates.validate(self.row(),v);self.assertTrue(r['confirmed']);self.assertFalse(r['distance_confirmed']);self.assertIsNone(r['speed_mph']);self.assertEqual(r['exit_gate'],'right')
 def test_invalid_lines_and_unavailable(self):
  v=self.value();v['gates']=[v['gates'][0],v['gates'][0]]
  with self.assertRaises(ValueError):gates.validate(self.row(),v)
  v=self.value();v.update(status='unavailable',entry_frames=None,exit_frames=None,reason='Different ground region');r=gates.validate(self.row(),v);self.assertIsNone(r['entry_frames']);self.assertIsNone(r['speed_mph'])
 def test_reviews_append_without_mutating_seed(self):
  with tempfile.TemporaryDirectory() as tmp:
   row=self.row();before=copy.deepcopy(row);folder=Path(tmp);a=gates.save(folder,row,self.value());v=self.value();v['entry_frames']=[0,1];gates.save(folder,row,v)
   self.assertEqual(len(list((folder/'reviews'/row['clip_id']).glob('*.json'))),2);self.assertEqual(gates.latest(folder,row)[0]['entry_frames'],[0,1]);self.assertEqual(row,before)
 def test_real_candidates_have_no_claimed_speed_truth(self):
  _,data=gates.collection(Path('.'));rows=[e for c in data['clips'] for e in c['encounters']];self.assertEqual(len(rows),13);self.assertEqual(sum(r['status']=='candidate' for r in rows),9);self.assertEqual(sum(r['status']=='unavailable' for r in rows),4);self.assertTrue(all(not r['confirmed'] and r['speed_mph'] is None for r in rows))
