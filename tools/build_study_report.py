#!/usr/bin/env python3
"""Build a new A/B/C evidence workbook; never mutate Phase A inputs or invent labels."""
import argparse
import copy
from datetime import datetime,timezone
import json
from pathlib import Path
import sys
import uuid
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from cyclescope.service import independent
from pipeline.scale_validation.phase_a import write_csv
from pipeline.scale_validation.workbook import build
from tools.scale_sensitivity import scenarios
from tools.geometry_check import check

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--phase-a-run',type=Path,required=True);p.add_argument('--study',type=Path,required=True);p.add_argument('--data',type=Path,default=Path('cyclescope/data/jobs'));p.add_argument('--evaluation',type=Path);p.add_argument('--geometry',type=Path);a=p.parse_args()
 data=copy.deepcopy(json.loads((a.phase_a_run/'data.json').read_text()));stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'_'+uuid.uuid4().hex[:8];out=a.phase_a_run.parent/stamp;out.mkdir()
 data.update(run_id=stamp,report_phase='phaseABC');data['source_hashes'][str(a.phase_a_run/'data.json')]=independent.sha(a.phase_a_run/'data.json')
 for path in (Path('tools').glob('*.py')):data['source_hashes'][str(path)]=independent.sha(path)
 for path in (Path('cyclescope/service/independent.py'),Path('cyclescope/frontend/src/Independent.jsx')):data['source_hashes'][str(path)]=independent.sha(path)
 statuses=[]
 for s in data['statuses']:
  s['evidence_run']=str(a.phase_a_run);statuses.append(s)
 def stage(name,status,reason,count):
  d=out/name;d.mkdir();marker=dict(stage=name,status=status,reason=reason,row_count=count,timestamp=datetime.now(timezone.utc).isoformat(),code_sha256=independent.sha(__file__))
  (d/('_SUCCESS' if status=='ok' else '_FAILED')).write_text(json.dumps(marker,indent=2));statuses.append(marker)
 sessions=json.loads((a.study/'sessions.json').read_text());audit=[]
 for row in sessions:
  folder=a.data/row['job_id'];s=independent.read_session(folder,row['session_id']);labels=s['labels'];annotators=[]
  for design_path in sorted((folder/'research/independent').glob('*/design.json')):
   candidate=independent.read_session(folder,design_path.parent.name)
   if candidate['design']['frames']!=s['design']['frames']:continue
   saved=candidate['labels'];annotators.append(dict(session_id=candidate['design']['id'],annotator=candidate['design']['annotator'],complete_frames=sum(bool(v['complete']) for v in saved.values()),saved_frames=len(saved),used_for_training=candidate['design']['used_for_training']))
   data['source_hashes'][str(design_path)]=independent.sha(design_path)
   for event in (design_path.parent/'labels').glob('*.json'):data['source_hashes'][str(event)]=independent.sha(event)
  audit.append(dict(clip_key=row['clip_key'],job_id=row['job_id'],session_id=row['session_id'],sampled_frames=len(row['frames']),saved_frames=len(labels),complete_frames=max((v['complete_frames'] for v in annotators),default=0),annotator_sessions=annotators,
   independent_raw_detector_capture='unavailable_historical_tracks_are_not_raw',used_for_training=s['design']['used_for_training'],seed=s['design']['seed'],source=str(folder/'research/independent'/row['session_id']/'design.json')))
  data['source_hashes'][audit[-1]['source']]=independent.sha(audit[-1]['source'])
 frame_marker=a.study/'_SUCCESS'
 if not frame_marker.exists():raise ValueError('Frame extraction upstream success marker missing')
 frame_evidence=json.loads(frame_marker.read_text())
 if frame_evidence['frames']!=sum(r['sampled_frames'] for r in audit):raise ValueError('Extracted frame count does not match study design')
 for path,expected in frame_evidence['frame_hashes'].items():
  if independent.sha(path)!=expected:raise ValueError('Sample frame hash mismatch: '+path)
 data['source_hashes'][str(frame_marker)]=independent.sha(frame_marker)
 stage('B_sample','ok','Frozen temporal-stratified clean frame sample extracted; image hashes verified',frame_evidence['frames'])
 stage('B_labels','ok' if all(r['complete_frames']==r['sampled_frames'] for r in audit) else 'failed','Complete independent labels are required before detector evaluation',sum(r['complete_frames'] for r in audit))
 data['tables']['Annotation_Status']=audit
 data['tables']['Detection_Eval']=[dict(status='not_run',reason='Independent labels and matching raw pre-tracker detector capture unavailable; saved tracks cannot substitute')]
 if a.evaluation:
  if not (a.evaluation.parent/'_SUCCESS').exists():raise ValueError('Evaluation success marker missing')
  ev=json.loads(a.evaluation.read_text())
  if ev.get('status')!='ok':raise ValueError('Evaluation has no eligible headline labels')
  data['tables']['Detection_Eval']=ev['headline'];data['source_hashes'][str(a.evaluation)]=independent.sha(a.evaluation)
 stage('B_evaluation','ok' if a.evaluation else 'failed','No detection or tracking accuracy asserted without independent labels/raw boxes',len(data['tables']['Detection_Eval']) if a.evaluation else 0)
 template=dict(camera='Colonial North',exact_camera_pin=None,segment_matches_2019=False,same_visible_endpoints=False,same_rider_plane=False,perspective_mapping_trusted=False,independent_measurement=False,source=None,plane=None,image_points=None,length_m=None,length_uncertainty_m=None,endpoint_uncertainty_note=None)
 (out/'geometry_evidence_template.json').write_text(json.dumps(template,indent=2))
 evidence=json.loads(a.geometry.read_text()) if a.geometry else template
 # Existing Colonial learned H is a comparison baseline, never independent evidence.
 calibration=json.loads((a.phase_a_run/'remote_inputs/calibrations/s03_colonial_north.json').read_text())
 geometry=check(evidence,calibration['H']);(out/'geometry.json').write_text(json.dumps(geometry,indent=2))
 data['tables']['Geometry_Readiness'].append(dict(geometry,camera='Colonial North',owner_update='Owner has no exact camera pin or measured visible distance; rough estimates requested',sidecar_evidence='data/reviews/speed_readiness_47393224/camera_metadata.json: no readable EXIF GPS',source_class='independent_geometry_unavailable',value=None,uncertainty=None))
 stage('C_geometry','ok' if geometry['status']!='unavailable' else 'failed','Exact camera/image-ground match missing; no measured scale inferred or borrowed from unmatched site means',0 if geometry['status']=='unavailable' else 1)
 sensitivity=scenarios(data['tables']['Speeds']);data['tables']['Scale_Sensitivity']=sensitivity;write_csv(out/'scale_sensitivity.csv',sensitivity)
 stage('C_sensitivity','ok','Hypothetical scale factors only; no measured confidence bounds, correction or validated mph',len(sensitivity))
 data['overview_extra']=[dict(item='Phases B/C',value='108 frozen clean frame samples ready; independent labels/raw predictions missing. Geometry investigation cannot establish metric scale.'),dict(item='Rough estimates',value='Scale_Sensitivity uses hypothetical multipliers 0.5, 0.75, 1, 1.25, 1.5. These are scenarios, not an uncertainty interval or inferred correction.')]
 data['statuses']=statuses
 (out/'data.json').write_text(json.dumps(data,indent=2,allow_nan=False));book=build(out)
 (out/'RUNLOG.md').write_text('# A/B/C evidence report\n\nSource Phase A: '+str(a.phase_a_run)+'\n\nStudy: '+str(a.study)+'\n\nNo independent labels fabricated, no new detector inference, no model/default changes.\n')
 print(book)
if __name__=='__main__':main()
