#!/usr/bin/env python3
"""Join independent labels to verified immutable raw predictions; never substitute tracks."""
import argparse
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from cyclescope.service import independent

def export(folder,sid):
 folder=Path(folder);session=independent.read_session(folder,sid);design=session['design'];
 if design.get('evaluation_eligible') is False:raise ValueError('Purposeful geometry inspection images are not an independent evaluation sample')
 state=json.loads((folder/'state.json').read_text())
 if not state.get('raw_snapshot'):raise ValueError('No raw snapshot: clean-frame research imports do not contain detector predictions')
 snapshot_path=folder/state['raw_snapshot'];snapshot=json.loads(snapshot_path.read_text())
 expected=json.loads(snapshot_path.with_suffix('.sha256.json').read_text())['sha256']
 if independent.sha(snapshot_path)!=expected:raise ValueError('Snapshot hash mismatch')
 if any(design['meta'][k]!=snapshot['meta'].get(k) for k in ('frames','width','height','fps')):raise ValueError('Label design and raw snapshot media metadata differ')
 files=snapshot['raw_detector_files']
 if len(files)!=1:raise ValueError('Expected one original raw detector capture; none exists for historical tracked-only outputs')
 raw_path=folder/files[0]['path']
 if independent.sha(raw_path)!=files[0]['sha256']:raise ValueError('Raw capture hash mismatch')
 selected={r['frame'] for r in design['frames']};predictions={}
 with raw_path.open() as f:
  for line in f:
   row=json.loads(line)
   if row['frame'] in selected:
    if row['frame'] in predictions:raise ValueError('Duplicate raw frame')
    predictions[row['frame']]=row['detections']
 frames=[]
 for frame,label in sorted(session['labels'].items(),key=lambda x:int(x[0])):
  row={**label,'objects':[{**o,'cls':'other_vehicle' if o['cls']=='othervehicle' else o['cls']} for o in label['objects']]}
  if label['complete']:
   if int(frame) not in predictions:raise ValueError('Raw output does not include a labeled frame')
   row['predictions']=predictions[int(frame)]
  frames.append(row)
 return dict(evaluation_classes=design['classes'],clip_id=state.get('source_clip',{}).get('clip_key',state['id']),used_for_training=design['used_for_training'],raw=True,
  prediction_provenance=dict(snapshot_sha256=expected,raw_sha256=files[0]['sha256'],pipeline=snapshot.get('provenance')),
  label_provenance=dict(session_id=sid,design_sha256=independent.sha(folder/'research/independent'/sid/'design.json'),annotator=design['annotator']),frames=frames)

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--selection',type=Path,required=True,help='JSON list of {folder,session_id}; exactly one primary session per clip');p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 rows=json.loads(a.selection.read_text());clips=[export(r['folder'],r['session_id']) for r in rows]
 if len({c['clip_id'] for c in clips})!=len(clips):raise ValueError('Select one primary annotator session per clip')
 with a.out.open('x') as f:json.dump(dict(clips=clips),f,indent=2,allow_nan=False)
if __name__=='__main__':main()
