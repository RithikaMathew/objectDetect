"""Separate gate timing review. No physical speed or calibration is inferred."""
from datetime import datetime,timezone
import json
import math
from . import team_paths
from pathlib import Path
import uuid
from .independent import sha,exclusive


def root(repository_root):return Path(repository_root)/'reports/timing_lines/gate_reviews'

def collection(repository_root,run_id=None):
 base=root(repository_root)
 if run_id is not None:
  if not run_id.replace('_','').isalnum() or len(run_id)>40:raise ValueError('Unknown collection')
  paths=[base/run_id]
 else:paths=sorted(base.glob('*'),reverse=True)
 for path in paths:
  if (path/'_SUCCESS').exists() and (path/'collection.json').exists():
   expected=json.loads((path/'_SUCCESS').read_text())['collection_sha256']
   if sha(path/'collection.json')!=expected:raise ValueError('Gate collection hash mismatch')
   return path,json.loads((path/'collection.json').read_text())
 raise FileNotFoundError('No prepared gate review collection')

def clip(repository_root,run_id,clip_id):
 folder,data=collection(repository_root,run_id)
 for row in data['clips']:
  if row['clip_id']==clip_id:return folder,row
 raise ValueError('Unknown clip')

def elapsed(row,entry,exit):
 pts=row['pts_s']
 for pair in (entry,exit):
  if not isinstance(pair,list) or len(pair)!=2 or any(type(i) is not int or i<0 or i>=len(pts) for i in pair) or pair[0]>pair[1]:raise ValueError('Choose ordered valid frame brackets')
 if entry[1]>=exit[0]:raise ValueError('Entry bracket must finish before exit bracket starts')
 return dict(entry_time_bounds_s=[pts[i] for i in entry],exit_time_bounds_s=[pts[i] for i in exit],elapsed_bounds_s=[pts[exit[0]]-pts[entry[1]],pts[exit[1]]-pts[entry[0]]],speed_mph=None,distance_confirmed=False)

def validate(row,value):
 if value.get('encounter_id') not in {r['encounter_id'] for r in row['encounters']}:raise ValueError('Unknown encounter')
 if not isinstance(value.get('reviewer'),str) or not value['reviewer'].strip():raise ValueError('Reviewer name required')
 if value.get('status') not in ('candidate','reviewed','unavailable'):raise ValueError('Invalid review status')
 lines=value.get('gates')
 if not isinstance(lines,list) or len(lines)!=2:raise ValueError('Two gate segments required')
 for line in lines:
  if not isinstance(line,list) or len(line)!=2:raise ValueError('Each gate needs two endpoints')
  for p in line:
   if not isinstance(p,list) or len(p)!=2 or any(type(x) not in (int,float) or not math.isfinite(x) for x in p) or not 0<=p[0]<=row['width'] or not 0<=p[1]<=row['height']:raise ValueError('Gate endpoints must lie inside the image')
  if math.dist(line[0],line[1])<3:raise ValueError('Gate segment is too short')
 if set(map(tuple,lines[0]))==set(map(tuple,lines[1])):raise ValueError('The two gates must be distinct')
 result={k:value.get(k) for k in ('encounter_id','reviewer','status','entry_gate','entry_frames','exit_frames','reason')};result['gates']=lines
 if value['status']=='unavailable':
  if not value.get('reason','').strip():raise ValueError('Explain why crossing timing is unavailable')
  result.update(entry_frames=None,exit_frames=None,speed_mph=None,distance_confirmed=False)
 else:
  if value.get('entry_gate') not in ('left','right'):raise ValueError('Choose entry gate')
  if value['status']=='reviewed' and value.get('confirmed') is not True:raise ValueError('Confirm rider identity, gates and front-tire crossings before marking reviewed')
  result.update(elapsed(row,value.get('entry_frames'),value.get('exit_frames')))
  result['exit_gate']='right' if value['entry_gate']=='left' else 'left'
 result.update(confirmed=value['status']=='reviewed',reference_point='front_tire_ground_contact',video_sha256=row['video_sha256'],saved=datetime.now(timezone.utc).isoformat(),note='Timing review only; distance/workbook correspondence remains unconfirmed; no physical speed inferred')
 return result

def latest(folder,row):
 values={e['encounter_id']:dict(e,gates=row['gates']) for e in row['encounters']}
 for path in sorted((team_paths.sessions(folder/'reviews','gate_reviews/'+folder.name+'/reviews')/row['clip_id']).glob('[!.]*.json'),key=lambda p:p.stat().st_mtime_ns):
  value=json.loads(path.read_text());values[value['encounter_id']]=value
 for value in values.values():
  if value.get('entry_frames') is not None:value.update(elapsed(row,value['entry_frames'],value['exit_frames']))
 return list(values.values())

def save(folder,row,value):
 result=validate(row,value);dest=team_paths.sessions(folder/'reviews','gate_reviews/'+folder.name+'/reviews')/row['clip_id'];dest.mkdir(parents=True,exist_ok=True);exclusive(dest/(uuid.uuid4().hex+'.json'),result);return result
