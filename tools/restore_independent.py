#!/usr/bin/env python3
"""Restore a frozen clean-frame study from retained HiPerGator evidence; preserve existing labels."""
import argparse
import json
from pathlib import Path
import sys
import zipfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from cyclescope.service import independent,hipergator as h

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('study',type=Path);p.add_argument('--data',type=Path,default=Path('cyclescope/data/jobs'));a=p.parse_args()
 frozen=json.loads((a.study/'frozen_sessions.json').read_text());success=json.loads((a.study/'_SUCCESS').read_text());remote=json.loads((a.study/'remote.json').read_text());archive=a.study/'frames.zip'
 if not archive.exists():h.copy(h.settings(),remote['directory']+'/frames.zip',str(archive),download=True)
 expected={str(Path(k).relative_to(Path(k).parents[3])):v for k,v in success['frame_hashes'].items()}
 with zipfile.ZipFile(archive) as z:
  for record in frozen:
   jid=record['job_id'];design=record['design'];folder=a.data/jid;folder.mkdir(parents=True,exist_ok=True)
   state=folder/'state.json'
   if not state.exists():independent.exclusive(state,record['state']);state.chmod(0o644)
   elif json.loads(state.read_text()).get('research_study')!=record['state']['research_study']:raise ValueError('Job identity collision; existing job preserved')
   path=folder/'research/independent'/design['id'];path.mkdir(parents=True,exist_ok=True)
   if not (path/'design.json').exists():independent.exclusive(path/'design.json',design)
   elif json.loads((path/'design.json').read_text())!=design:raise ValueError('Frozen design differs; existing labels preserved')
   dest=folder/'research/frames';dest.mkdir(exist_ok=True)
   for r in design['frames']:
    frame=r['frame'];path=dest/(str(frame)+'.png');key=jid+'/research/frames/'+str(frame)+'.png'
    if not path.exists():
     with path.open('xb') as f:f.write(z.read('frames/'+jid+'/frame_'+str(frame)+'.png'))
    if independent.sha(path)!=expected[key]:raise ValueError('Image hash mismatch; no labels changed')
    path.chmod(0o444)
 print('Restored/verified',len(frozen),'research entries; existing labels preserved.')
if __name__=='__main__':main()
