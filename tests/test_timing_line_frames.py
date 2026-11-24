import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from fastapi import HTTPException
from cyclescope.service import main,independent
from tools.prepare_timing_line_frames import requests

class TimingFramesTests(unittest.TestCase):
 def test_five_sites_and_silver_year_are_explicit(self):
  rows=requests();self.assertEqual(len({r['site'] for r in rows}),5);self.assertEqual(len(rows),6)
  silver=[r for r in rows if r['site']=='Silver Star'];self.assertEqual(len(silver),2)
  for r in silver:self.assertEqual(r['year'],2022);self.assertIn('NOT established',r['study_correspondence'])
  self.assertTrue(all(r['year']==2019 for r in rows if r['site']!='Silver Star'))
 def test_inspection_cannot_be_exported_as_detection_labels(self):
  with self.assertRaises(ValueError):independent.label('.',dict(purpose='timing_line_inspection'),0,[],True,'','no')
  with patch.object(main,'load',return_value=dict(research_purpose='timing_line_inspection')):
   with self.assertRaises(HTTPException):main.independent_plan('test',main.IndependentPlan(annotator='test'))
 def test_inspection_catalog_omits_internal_state(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);out=root/'vision3/best/test_colonial/exp_results/scale_validation/test';out.mkdir(parents=True)
   (out/'_SUCCESS').write_text('{}');(out/'timing_frame_index.json').write_text(json.dumps([dict(site='test',state={'tracks':['must not expose']},design={},video='private path',year=2019)]))
   with patch.object(main.repository,'ROOT',root):
    row=main.timing_line_frames()['entries'][0];self.assertEqual(row['site'],'test');self.assertNotIn('state',row);self.assertNotIn('video',row)
