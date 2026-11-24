#!/usr/bin/env python3
"""Restore inspection-only entries and clean stills; never overwrite existing annotations."""
import argparse
import json
from pathlib import Path
import sys
import zipfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from cyclescope.service import independent,hipergator as h

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('run',type=Path);p.add_argument('--data',type=Path,default=Path('cyclescope/data/jobs'));a=p.parse_args()
 entries=json.loads((a.run/'timing_frame_index.json').read_text());success=json.loads((a.run/'_SUCCESS').read_text());remote=json.loads((a.run/'remote.json').read_text());archive=a.run/'frames.zip'
 if not archive.exists():h.copy(h.settings(),remote['directory']+'/frames.zip',str(archive),download=True)
 hashes={str(Path(k).relative_to(Path(k).parents[3])):v for k,v in success['image_hashes'].items()}
 with zipfile.ZipFile(archive) as z:
  for r in entries:
   folder=a.data/r['job_id'];folder.mkdir(parents=True,exist_ok=True);state=folder/'state.json'
   if not state.exists():independent.exclusive(state,r['state']);state.chmod(0o644)
   elif json.loads(state.read_text())!=r['state']:raise ValueError('Existing job differs; preserved')
   session=folder/'research/independent'/r['session_id'];session.mkdir(parents=True,exist_ok=True);design=session/'design.json'
   if not design.exists():independent.exclusive(design,r['design'])
   elif json.loads(design.read_text())!=r['design']:raise ValueError('Existing inspection design differs; preserved')
   dest=folder/'research/frames';dest.mkdir(exist_ok=True)
   for image in r['images']:
    name=str(image['frame'])+'.png';path=dest/name
    if not path.exists():
     with path.open('xb') as f:f.write(z.read('frames/'+r['key']+'/'+name))
    if independent.sha(path)!=hashes[r['job_id']+'/research/frames/'+name]:raise ValueError('Image hash mismatch')
    path.chmod(0o444)
 print('Restored/verified',len(entries),'inspection views across five locations.')
if __name__=='__main__':main()
