#!/usr/bin/env python3
"""Codex visual candidate gates and coarse crossing brackets, not validated speed truth."""
import bisect
from datetime import datetime,timezone
import json
from pathlib import Path
import shutil
import subprocess
import uuid
from cyclescope.service.independent import sha

SOURCE=Path('vision3/best/test_colonial/exp_results/scale_validation/20261118T032945Z_6fd7d394')
GATES={
'Aloma':[[[175,231],[103,364]],[[546,245],[603,404]]],
'Edgewater':[[[175,272],[162,339]],[[600,252],[621,319]]],
'Pleasant Hill':[[[149,257],[103,332]],[[575,268],[594,346]]],
'Rinehart/CST':[[[63,251],[14,338]],[[556,259],[601,406]]],
}
# Intervals were inspected in clean 0.2-second contact sheets with native stills.
# Broad brackets deliberately preserve wheel/contact ambiguity; none is user confirmed.
BRACKETS={
's00_aloma_path_2019-10-30_120000_crossing_01':[(20.0,20.6,21.4,21.8,'right','Single rider on foreground path')],
's00_aloma_path_2019-10-30_123000_crossing_01':[(20.0,20.4,21.0,21.4,'right','Single rider on foreground path')],
's00_aloma_path_2019-10-30_124500_crossing_01':[(20.0,20.4,21.0,21.6,'right','Single rider on foreground path')],
's06_edgewater_n_2019-09-18_120000_crossing_01':[(20.2,20.8,21.6,22.0,'left','White shirt, foreground bike lane')],
's06_edgewater_n_2019-09-18_121500_crossing_01':[(20.0,20.4,20.8,21.2,'left','Dark clothing, first foreground rider near 20 seconds; later rider is separate')],
's06_edgewater_n_2019-09-18_121500_crossing_02':[(20.0,20.4,21.4,21.8,'left','White shirt, foreground bike lane')],
's08_pleasant_hill_path_2019-11-12_124500_crossing_01':[(20.0,20.4,21.8,22.2,'right','Dark clothing, lower/foreground rider'),(20.4,20.8,22.0,22.6,'right','Red top, upper/farther rider on same path')],
's09_rinehart_path_2019-10-02_120000_crossing_01':[(19.4,19.8,21.2,21.8,'left','Low-profile cycle; wheel/contact visibility requires confirmation')],
}

def main():
 stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'_'+uuid.uuid4().hex[:8];out=Path('reports/timing_lines/gate_reviews')/stamp;out.mkdir(parents=True);clips=[]
 for r in json.loads((SOURCE/'requests.json').read_text()):
  if r['site'] not in GATES:continue
  path=SOURCE/'clips'/(r['clip_id']+'.mp4')
  probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_frames','-show_entries','stream=width,height:frame=best_effort_timestamp_time','-of','json',str(path)],text=True));pts=[float(f['best_effort_timestamp_time']) for f in probe['frames']];stream=probe['streams'][0]
  brackets=BRACKETS.get(r['clip_id']);encounters=[]
  for i,eid in enumerate(r['encounter_ids']):
   base=dict(encounter_id=eid,reviewer='Codex visual inspection',status='candidate' if brackets else 'unavailable',confirmed=False,reference_point='front_tire_ground_contact_candidate',distance_confirmed=False,speed_mph=None)
   if brackets:
    a,b,c,d,gate,note=brackets[i]
    before=lambda t:max(0,bisect.bisect_right(pts,t)-1)
    after=lambda t:min(len(pts)-1,bisect.bisect_left(pts,t))
    base.update(entry_frames=[before(a),after(b)],exit_frames=[before(c),after(d)],entry_gate=gate,reason=note+'; visually proposed broad brackets, not frame-precise ground truth')
   else:base.update(entry_frames=None,exit_frames=None,entry_gate=None,reason='Observed rider uses another scene region, not the annotated foreground line pair. Other timing markings require separate identification.')
   encounters.append(base)
  clip=dict(**r,video_path=str(path),video_sha256=sha(path),width=stream['width'],height=stream['height'],pts_s=pts,frames=len(pts),gates=GATES[r['site']],gate_status='Codex visual candidate centre-lines; approximate native pixels, unconfirmed',gate_pixel_uncertainty='approximately 3-5 pixels; qualitative, not a statistical interval',encounters=encounters)
  clips.append(clip)
  for suffix in ('.png','_refine.png'):
   contact=Path('/tmp/cyclescope-gate-review')/(r['clip_id']+suffix)
   if contact.exists():dest=out/'contact_sheets';dest.mkdir(exist_ok=True);shutil.copy2(contact,dest/contact.name)
 value=dict(run_id=stamp,created=datetime.now(timezone.utc).isoformat(),source_collection=str(SOURCE),source_index_sha256=sha(SOURCE/'requests.json'),code_sha256=sha(__file__),
  method='Visual candidate line endpoints and broad crossing brackets inspected on clean context/0.2-second sheets. Brackets mapped outward to decoded PTS frames; front tire/contact and rider identity remain for confirmation.',
  validation='No measured line distance or workbook gate correspondence confirmed; no mph, homography or near-miss change.',clips=clips)
 (out/'collection.json').write_text(json.dumps(value,indent=2));(out/'collection.json').chmod(0o444)
 (out/'_SUCCESS').write_text(json.dumps(dict(clips=len(clips),encounters=sum(len(r['encounters']) for r in clips),candidate_crossings=sum(e['status']=='candidate' for r in clips for e in r['encounters']),unavailable=sum(e['status']=='unavailable' for r in clips for e in r['encounters']),collection_sha256=sha(out/'collection.json')),indent=2))
 print(out)
if __name__=='__main__':main()
