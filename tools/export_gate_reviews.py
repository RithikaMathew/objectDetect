#!/usr/bin/env python3
"""Export candidate/reviewed gate timing in seconds; never assign line distances."""
import csv
from datetime import datetime,timezone
import json
from pathlib import Path
import uuid
from cyclescope.service import gates
from cyclescope.service.independent import sha

def main():
 root=Path(__file__).resolve().parents[1];folder,data=gates.collection(root)
 stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'_'+uuid.uuid4().hex[:8];out=folder/'exports'/stamp;out.mkdir(parents=True);rows=[]
 for clip in data['clips']:
  for e in gates.latest(folder,clip):
   row=dict(site=clip['site'],clip_id=clip['clip_id'],encounter_id=e['encounter_id'],status=e['status'],reviewer=e['reviewer'],confirmed=e['confirmed'],reason=e['reason'],gates_native_pixels=e['gates'],entry_gate=e.get('entry_gate'),
    entry_frame_before=(e.get('entry_frames') or [None,None])[0],entry_frame_after=(e.get('entry_frames') or [None,None])[1],exit_frame_before=(e.get('exit_frames') or [None,None])[0],exit_frame_after=(e.get('exit_frames') or [None,None])[1],
    short_clip_entry_bounds_s=e.get('entry_time_bounds_s'),short_clip_exit_bounds_s=e.get('exit_time_bounds_s'),elapsed_bounds_s=e.get('elapsed_bounds_s'),
    original_review_entry_bounds_s=[v+clip['start_s'] for v in e['entry_time_bounds_s']] if e.get('entry_time_bounds_s') else None,
    original_review_exit_bounds_s=[v+clip['start_s'] for v in e['exit_time_bounds_s']] if e.get('exit_time_bounds_s') else None,
    time_basis='decoded presentation timestamps; camera clock unverified',distance_confirmed=False,speed_mph=None,reference_row_matching='none',video_sha256=clip['video_sha256'])
   rows.append(row)
 with (out/'gate_crossings.csv').open('x',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows({k:json.dumps(v) if isinstance(v,list) else v for k,v in row.items()} for row in rows)
 sources={'collection.json':sha(folder/'collection.json')}
 for p in (folder/'reviews').glob('*/*.json'):sources[str(p.relative_to(folder))]=sha(p)
 (out/'_SUCCESS').write_text(json.dumps(dict(rows=len(rows),candidate=sum(r['status']=='candidate' for r in rows),reviewed=sum(r['status']=='reviewed' for r in rows),unavailable=sum(r['status']=='unavailable' for r in rows),input_hashes=sources,output_sha256=sha(out/'gate_crossings.csv'),code_sha256=sha(__file__)),indent=2));print(out/'gate_crossings.csv')
if __name__=='__main__':main()
