import json
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from cyclescope.service import repository

class CaptureTests(unittest.TestCase):
 def test_capture_opt_in_preserves_inference_arguments(self):
  with tempfile.TemporaryDirectory() as tmp:
   folder=Path(tmp);weights=folder/'best.pt';weights.write_bytes(b'synthetic fixture, not a model');video=folder/'video.mp4';video.write_bytes(b'fixture')
   commands=[]
   def run(command,**kwargs):
    commands.append(command.copy());out=Path(command[command.index('--out-root')+1]);logs=out/'logs/cyclescope';logs.mkdir(parents=True);(logs/'fixture_run_log.json').write_text('{}')
    return SimpleNamespace(returncode=0)
   with patch.dict(os.environ,{'DETECTOR_WEIGHTS':str(weights)}),patch.object(repository.execution,'run',side_effect=run),patch.object(repository,'import_run',return_value=({'fixture':True},[])):
    a=repository.run(str(video),lambda p:None);b=repository.run(str(video),lambda p:None,raw_capture=True)
   self.assertEqual(a,b);self.assertNotIn('--raw-detections',commands[0]);self.assertIn('--raw-detections',commands[1])
   def normalize(command):
    c=command.copy()
    for key in ('--raw-detections','--out-root','--gt-truth-dir'):
     if key in c:i=c.index(key);del c[i:i+2]
    return c
   self.assertEqual(normalize(commands[0]),normalize(commands[1]))
   for command in commands:
    p=Path(command[command.index('--out-root')+1])/'provenance.json';provenance=json.loads(p.read_text());self.assertEqual(len(provenance['weights_sha256']),64);self.assertEqual(len(provenance['video_sha256']),64)
