#!/usr/bin/env python3
"""Spatial/class agreement of two independent annotators; not detector accuracy."""
import argparse
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from cyclescope.service import independent
from tools.detection_eval import iou

def compare(a,b,threshold=.5):
 if a['design']['annotator']==b['design']['annotator']:raise ValueError('Two different annotator identities required')
 if a['design']['frames']!=b['design']['frames']:raise ValueError('Sampling designs differ')
 pairs=[];total_a=0;total_b=0;frames=0
 for sample in a['design']['frames']:
  key=str(sample['frame']);x=a['labels'].get(key);y=b['labels'].get(key)
  if not x or not y or not x['complete'] or not y['complete']:continue
  frames+=1;total_a+=len(x['objects']);total_b+=len(y['objects']);used_a=set();used_b=set()
  candidates=sorted([(iou(u['box'],v['box']),i,j) for i,u in enumerate(x['objects']) for j,v in enumerate(y['objects'])],reverse=True)
  for overlap,i,j in candidates:
   if overlap<threshold:break
   if i in used_a or j in used_b:continue
   used_a.add(i);used_b.add(j);pairs.append(dict(iou=overlap,class_agrees=x['objects'][i]['cls']==y['objects'][j]['cls']))
 return dict(status='ok' if frames else 'unavailable',frames=frames,objects_a=total_a,objects_b=total_b,spatial_matches=len(pairs),
  unmatched_a=total_a-len(pairs),unmatched_b=total_b-len(pairs),mean_matched_iou=sum(p['iou'] for p in pairs)/len(pairs) if pairs else None,
  matched_class_agreement=sum(p['class_agrees'] for p in pairs)/len(pairs) if pairs else None,threshold=threshold,
  note='Greedy spatial pairing; matched-only IoU/class agreement. Neither annotator is ground truth; unmatched objects retained separately.')

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('folder',type=Path);p.add_argument('first');p.add_argument('second');p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 result=compare(independent.read_session(a.folder,a.first),independent.read_session(a.folder,a.second))
 with a.out.open('x') as f:json.dump(result,f,indent=2)
if __name__=='__main__':main()
