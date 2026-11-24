import unittest
from tools.prepare_cyclist_clips import windows

class CyclistClipTests(unittest.TestCase):
 def test_merge_and_saved_playback_offsets(self):
  observations=[dict(key='a',encounter_id='one',seconds=10),dict(key='a',encounter_id='one',seconds=12),dict(key='a',encounter_id='two',seconds=15),dict(key='a',encounter_id='three',seconds=100)]
  rows=windows(observations,{'a':dict(site='site',review_video_path='video')},20)
  self.assertEqual(len(rows),2);self.assertEqual(rows[0]['start_s'],0);self.assertEqual(rows[0]['end_s'],35);self.assertEqual(rows[0]['encounter_ids'],['one','two']);self.assertEqual(rows[1]['start_s'],80)
 def test_actual_pleasant_sightings(self):
  import json
  from pathlib import Path
  root=Path('vision3/best/test_colonial/exp_results/scale_validation/20261118T023121Z_167f869d')
  data=json.loads((root/'data.json').read_text());manifest={r['clip_key']:r for r in data['tables']['Manifest']}
  obs=json.loads(Path('manual/analysis/normalized_observations.json').read_text())['observations'];rows=windows(obs,manifest)
  self.assertEqual(sum(len(r['encounter_ids']) for r in rows),30);self.assertEqual(len(rows),28)
  pleasant=[r for r in rows if r['site']=='Pleasant Hill'];self.assertEqual(len(pleasant),1);self.assertEqual(len(pleasant[0]['encounter_ids']),2);self.assertAlmostEqual(pleasant[0]['start_s'],793.057223)

class CyclistClipRoutesTests(unittest.TestCase):
 def test_catalog_and_video_are_read_only_and_require_known_ids(self):
  import json,tempfile
  from pathlib import Path
  from unittest.mock import patch
  from fastapi import HTTPException
  from cyclescope.service import main
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);run=root/'vision3/best/test_colonial/exp_results/scale_validation/20261118T000000Z_fixture';(run/'clips').mkdir(parents=True)
   (run/'cyclist_clip_index.csv').write_text('fixture');(run/'_SUCCESS').write_text('{}')
   rows=[dict(clip_id='a',source_clip='colonial'),dict(clip_id='b',source_clip='pleasant')];(run/'requests.json').write_text(json.dumps(rows));(run/'clips/b.mp4').write_bytes(b'fixture')
   with patch.object(main.repository,'ROOT',root):
    result=main.cyclist_clips();self.assertEqual(result['clips'][0]['clip_id'],'b');response=main.cyclist_clip_video(run.name,'b');self.assertEqual(response.media_type,'video/mp4');self.assertEqual(Path(response.path),run/'clips/b.mp4')
    for r,c in [('../bad','b'),(run.name,'not_known')]:
     with self.assertRaises(HTTPException):main.cyclist_clip_video(r,c)
