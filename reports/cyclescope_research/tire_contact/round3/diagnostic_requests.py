"""Build a development-only diagnostic manifest from prior failed detections."""
import json
from dev_guard import HERE,load,check,log

allowed,marks=load()
failures={r['mark'] for r in json.loads((HERE/'detector_recovery.json').read_text())
          if r['status']=='no_detection_near_click'}
out=[]
for video in json.loads((HERE/'development_requests.json').read_text()):
    check(video['video'],allowed)
    items=[r for r in video['recover'] if r['mark'] in failures]
    if items:
        out.append({k:video[k] for k in ('video','fold','remote')}|{'items':items})
(HERE/'diagnostic_requests.json').write_text(json.dumps(out,indent=2)+'\n')
log('B0b_diagnostic_requests',dict(seed=20261204),[HERE/'detector_recovery.json',HERE/'development_requests.json'])
